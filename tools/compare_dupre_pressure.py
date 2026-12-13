"""Offline, serial matched-work and five-second A/B. Run from project root."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_matches import fixture, key
from review_dupre_quality import engine
from summarize_dupre_quality import notation


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stage", choices=["targets", "controls", "holdout"], required=True)
    ap.add_argument("--timed-only", action="store_true", help="Additional serial time1/time2 replicates, no cap/full runs")
    ap.add_argument("--handoff", action="store_true", help="Include the bounded handoff challenger; rotate three arms")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        ap.error("Use a fresh results directory.")
    cases = json.loads(Path("tools/dupre_quality_cases.json").read_bytes())
    names = {"targets":["necro129","slime166"], "controls":["wraith14","rhet20","cannon34","quarterly100"],
             "holdout":[c["id"] for c in cases if c["use"] == "holdout"]}[args.stage]
    summaries = []
    for i, name in enumerate(names):
        c = next(c for c in cases if c["id"] == name)
        game = json.loads((Path("saved_matches") / (c["record"]+".crpggame")).read_bytes())
        fx = fixture(game, c["record"], c["frame"])
        turn = game["frames"][c["frame"]]
        commit = json.dumps([fx["position"], turn["action"]], sort_keys=True, separators=(",", ":"))
        assert hashlib.sha256(commit.encode()).hexdigest() == c["sha256"] and not turn["ai"]["performance"]["book_hit"]
        fx["review_context"]["settings"].update(unlimited_replies=True, unlimited_time=True)
        fp = out/(name+".fixture.json")
        fp.write_text(json.dumps(fx))
        seen = {}
        legal = None
        # Same *total resolutions*, including the evidence probe; replies/quiescence
        # can differ. The 700 cut is near the prior five-second target workload.
        conditions = [("work", "--resolution-cap=700"), ("time1", "--budget-ms=5000"),
                      ("time2", "--budget-ms=5000")]
        if args.stage == "targets":
            conditions += [("full", None)]
            if args.handoff:
                conditions[3:3] = [("time3","--budget-ms=5000")]
        if args.timed_only:
            conditions = [(label, opt) for label, opt in conditions if label.startswith("time")]
        for j, (condition, flag) in enumerate(conditions):
            arms = ["off","on"] if (i+j)%2 == 0 else ["on","off"]
            if args.handoff:
                arms = ["off", "on", "handoff"]
                offset = (i+j)%3
                arms = arms[offset:]+arms[:offset]
            for arm in arms:
                r = engine(args.godot, out, fp, "recorded", "--major-pressure="+arm, *([flag] if flag else []))
                (out/f"{name}.{condition}.{arm}.json").write_text(json.dumps(r))
                p, e = r["performance"], r["pressure"]
                assert not p["book_hit"] and not r["book_enabled"] and r["restored_rng"] and p["backend"] == "classic_core"
                assert not p["invalid_root_candidates"] and r["limits"][:2] == ([5000,-1] if condition.startswith("time") else [-1,-1])
                assert r["source"] == fx["source"] and (legal is None or r["legal"] == legal)
                legal = r["legal"]
                chosen, = [x for x in r["candidates"] if x["selected"]]
                assert key(chosen["action"]) == key(r["selected"]) and key(r["selected"]) in {key(a) for a in legal}
                if not p["unverified"]:
                    assert chosen["status"] == "complete" and chosen["replies_evaluated"] == chosen["replies_available"]
                if condition == "work":
                    assert p["core_resolution_count"] <= 700
                if condition == "full":
                    assert not p["unverified"] and not p["incomplete_root_candidates"]
                if e["bonus_replies"]:
                    assert arm != "off"
                    if arm == "on":
                        assert e["witness"]["net_gain"] > 0
                if arm == "handoff":
                    assert e["probes"] <= 3 and e["bonus_replies"] <= e["earned_slots"]
                    witnessed, rejected, owner = set(), set(), None
                    for event in e["events"]:
                        k = key(event["root"])
                        if event["event"] == "witness":
                            assert event["net_gain"] > 0 and k not in witnessed
                            witnessed.add(k)
                        if event["event"] == "counterplay":
                            rejected.add(k)
                        if event["event"] == "focus":
                            assert owner is None and k in witnessed and k not in rejected
                            owner = k
                        if event["event"] == "release":
                            assert owner == k
                            owner = None
                        if event["event"] == "first_bonus":
                            # The bonus reply itself can discover negative evidence.
                            assert owner == k and k in witnessed
                seen[key(r["selected"])] = r["selected"]
                row = dict(case=name, condition=condition, arm=arm, move=notation(r["selected"]),
                           status=p["selected_status"], replies=p["covered_reply_count"], resolves=p["core_resolution_count"],
                           exact=p["exact_root_candidates"], wall_s=round(r["elapsed_usec"]/1e6, 3),
                           slice_ms=round(p["maximum_uninterrupted_usec"]/1000, 2), bonus=e["bonus_replies"],
                           focus=notation(e["focus"]), witness=e["witness"], veto=e["veto"])
                summaries.append(row)
                print(name, condition, arm, row["move"], row["status"], row["resolves"], row["bonus"], flush=True)
        choices = out/(name+".chosen.json")
        choices.write_text(json.dumps(list(seen.values())))
        audit = engine(args.godot, out, fp, "audit", "--audit-choices="+str(choices), "--quality-witnesses=on")
        floors = {key(r):r for r in audit["audit"]}
        assert floors.keys() == seen.keys() and all(not r["unsettled"] for r in floors.values())
        (out/(name+".audit.json")).write_text(json.dumps(audit))
        for row in summaries:
            if row["case"] != name:
                continue
            decision = json.loads((out/f'{name}.{row["condition"]}.{row["arm"]}.json').read_bytes())
            a = floors[key(decision["selected"])]
            row.update(wins=a["win"], allows_loss=a["loss"], floor=a["floor"], material_reply=notation(a["material_reply"]),
                       material_answer=notation(a.get("material_answer")), enemy_hp=a["enemy_hp_ceiling"])
        (out/"summary.json").write_text(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    run()

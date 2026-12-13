"""Compare the offline reserve with/without alarm recovery; run serially."""
import argparse
import json
from pathlib import Path

from compare_dupre_quiet_checks import TARGET, CONTROLS, TRANSFER
from review_dupre_matches import fixture
from review_dupre_quality import engine
from review_dupre_fallback import identity, selected
from summarize_dupre_quality import notation


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()):
        ap.error("choose a fresh directory")

    for i, case in enumerate([*TRANSFER, CONTROLS[-1], TARGET, CONTROLS[0], CONTROLS[1]]):
        stem, frame = case.rsplit(".", 1)
        frame = int(frame)
        game = json.loads(Path("saved_matches", stem + ".crpggame").read_bytes())
        fx = fixture(game, stem, frame)
        turn, following = game["frames"][frame:frame+2]
        study = dict(root=turn["action"], setup=following["action"], after_root=turn["position"],
                     after_setup=following["position"])
        # Neither arm receives the replay's move, reply, expected choice or label.
        del fx["expected_selected"]
        fx["source"] = {"record": "blind", "frame": 0}
        trials = {}
        conditions = [("7a", None), ("work", 1100)]
        if i in (0, 2): conditions.insert(1, ("7b", None))
        if i == 0: conditions.extend([("tight", 595), ("partial", 1000)])
        for j, (label, cap) in enumerate(conditions):
            fp = out / (case + "." + label + ".fixture.json")
            settings = fx["review_context"]["settings"]
            settings.update(unlimited_time=cap is not None, unlimited_replies=cap is not None, think_seconds=7)
            fp.write_text(json.dumps(fx))
            arms = ["reserve", "recover"] if (i+j) % 2 == 0 else ["recover", "reserve"]
            for arm in arms:
                flag = "--budget-ms=7000" if cap is None else "--resolution-cap=" + str(cap)
                r = engine(args.godot, out, fp, "recorded", "--quiet-order="+arm, "--blind=on", flag)
                r["chosen_native"] = selected(r)
                (out / f"{case}.{label}.{arm}.json").write_text(json.dumps(r))
                k, p = r["king_net"], r["performance"]
                assert r["limits"][:2] == ([7000, 4096] if cap is None else [-1, -1])
                assert r["restored_rng"] and not r["book_enabled"] and not p["invalid_root_candidates"]
                assert p["backend"] == "classic_core" and k["probes"] <= 1 and not k["watched"]
                assert cap is None or p["core_resolution_count"] <= cap
                extra = k.get("recovery_resolutions", 0)
                rec = k.get("recovery", {})
                assert extra <= 320 and (not rec or len(k["losses"]) == 1 and k["forcing_screen_complete"])
                if cap is None and extra:
                    assert extra + p["evaluated_reply_count"] + r["cost"]["quiescence_node_count"] <= 4096
                if rec.get("result") == "replaced":
                    row, = [x for x in rec["tested_roots"] if x["status"] == "answers_alarm"]
                    assert identity(row["root"]) == identity(selected(r)) and row["immediate"]["status"] == "holds"
                    assert row["answer"]["status"] == "escape" and rec["incumbent_test"]["status"] == "loss"
                    assert p["unverified"] and p["selected_status"] == "alarm_specific_fallback"
                else:
                    assert not rec or identity(rec["incumbent"]) == identity(selected(r))
                trials[label,arm] = r
                print(case, label, arm, notation(selected(r)), rec.get("result","-"), p["selected_status"],
                      p["core_resolution_count"], extra, round(r["elapsed_usec"]/1e6,2), flush=True)
            a,b = (trials[label, arm] for arm in ("reserve","recover"))
            if cap is not None:
                assert a["king_net"]["visits"] == b["king_net"]["visits"]
                assert a["performance"]["core_resolution_count"] + b["king_net"]["recovery_resolutions"] == b["performance"]["core_resolution_count"]
                if i == 0 and label == "work":
                    assert notation(selected(b)) == "d3-a6" and b["king_net"]["recovery"]["result"] == "replaced"
                if i == 0 and label in ("partial", "tight"):
                    assert identity(selected(b)) == identity(selected(a)) and b["king_net"]["recovery"]["result"] != "replaced"
                if case == CONTROLS[-1]:
                    assert not b["king_net"]["recovery"] and identity(selected(a)) == identity(selected(b))
        # Independent, untimed action/path audits after decisions, not hints.
        fx["study"] = study
        fp = out / (case + ".audit.fixture.json")
        fp.write_text(json.dumps(fx))
        if i == 0:
            gate = engine(args.godot, out, fp, "alarm-controls")
            assert gate == {"checked":14, "immediate_losses":4}
            (out / (case+".gate.json")).write_text(json.dumps(gate))
        for label, _ in conditions:
            audit = engine(args.godot,out,fp,"alarm-audit","--trial="+str(out/f"{case}.{label}.recover.json"))
            assert "error" not in audit
        choices = {identity(selected(t)):selected(t) for t in trials.values()}
        for choice in choices.values():
            checked = engine(args.godot, out, fp, "previous-defense", "--challenge="+json.dumps(choice,separators=(",",":")))
            assert checked["status"] not in ("unknown", "error") and identity(checked["roots"][0]["action"]) == identity(choice)
            dest = out / (case + "." + choice["piece_id"] + "." + notation(choice) + ".audit.json")
            dest.write_text(json.dumps(checked))
            print(case,"audit",notation(choice),checked["status"],checked.get("tested"),checked.get("total"),flush=True)


if __name__ == "__main__":
    main()

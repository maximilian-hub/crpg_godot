"""Serial offline A/B on Necro 68. Input: fixtures from review_dupre_previous_defense.py."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_quality import engine
from review_dupre_fallback import identity, selected
from summarize_dupre_quality import notation

TARGET = "laptop_player_arakne_v_dupre_necro.68"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("fixtures", "out"):
        ap.add_argument("--" + key, type=Path, required=True)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--stage", choices=["trials", "controls", "oracle-order"], required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    fixtures = args.fixtures.resolve()
    fp = fixtures / (TARGET + ".fixture.json")
    classified = json.loads((fixtures / (TARGET + ".classify.json")).read_bytes())
    assert classified["fixture_sha256"] == hashlib.sha256(fp.read_bytes()).hexdigest()
    assert classified["status"] == "defense exists"
    if args.stage == "controls":
        controls = []
        for f in sorted(fixtures.glob("*.classify.json")):
            c = json.loads(f.read_bytes())
            path = f.with_name(f.name.replace(".classify.", ".fixture."))
            if c["status"] != "all refuted" and path != fp:
                continue
            assert c["fixture_sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
            opts = []
            if path == fp:
                witness = next(t for t in c["challenges"] if t["status"] == "holds all setups")
                opts.append("--alternate=" + json.dumps(witness["roots"][0]["action"], separators=(",", ":")))
                events = {}
                flags = ["clock1", "clock2", "work", "full"]
                flags += [tag for tag in ("oracle1", "oracle2") if (out / (tag+".on.json")).is_file()]
                for flag in flags:
                    run = json.loads((out / (flag + ".on.json")).read_bytes())
                    assert run["fixture_sha256"] == c["fixture_sha256"]
                    for event in run["king_net"]["losses"]:
                        events[json.dumps(event, sort_keys=True)] = event
                certs = out / "certificates.json"
                certs.write_text(json.dumps(list(events.values())))
                opts.append("--certificates=" + str(certs))
            r = engine(args.godot, out, path, "net-control", *opts)
            assert r["source"] == c["source"] and r["source"]["record"] in path.name
            assert r["positions"][0]["oracle"] == "loses"
            if path == fp:
                assert [x["oracle"] for x in r["positions"]] == ["loses", "holds"]
                assert r["positions"][0]["bounded"]["status"] == "loss"
            controls.append(r)
            print(path.stem, [(v["oracle"], v["bounded"]["status"]) for v in r["positions"]], flush=True)
        assert len(controls) == 6
        (out / "controls.json").write_text(json.dumps(controls))
        return
    legal = None
    pairs = [("clock1","--budget-ms=5000"), ("clock2","--budget-ms=5000"),
             ("work","--resolution-cap=595"), ("full",None)]
    if args.stage == "oracle-order":
        pairs = [("oracle1","--budget-ms=5000"), ("oracle2","--budget-ms=5000")]
    for i, (case, flag) in enumerate(pairs):
        for arm in (["off", "on"] if i % 2 == 0 else ["on", "off"]):
            dest = out / (case + "." + arm + ".json")
            if dest.exists():
                raise ValueError("Use a new output directory")
            opts = [flag] if flag else []
            if args.stage == "oracle-order":
                opts.append("--advance-recorded=on")
            r = engine(args.godot, out, fp, "recorded", "--king-net="+arm, *opts)
            r["fixture_sha256"] = hashlib.sha256(fp.read_bytes()).hexdigest()
            p, e = r["performance"], r["king_net"]
            assert r["restored_rng"] and r["source"] == json.loads(fp.read_bytes())["source"]
            assert p["backend"] == "classic_core" and not p["book_hit"] and not p["invalid_root_candidates"]
            ids = [identity(a) for a in r["legal"]]
            assert identity(selected(r)) in ids and (legal is None or ids == legal)
            legal = ids
            assert r["limits"][:2] == ([5000, -1] if flag == "--budget-ms=5000" else [-1, -1])
            assert bool(e["advanced_recorded_setup"]) == (args.stage == "oracle-order")
            assert p["core_resolution_count"] >= e["steps"] and e["probes"] == e["escapes"]+e["unknowns"]+len(e["losses"])
            assert arm == "on" or e["probes"] == 0
            if case == "work": assert p["core_resolution_count"] == 595
            if case == "full": assert not p["incomplete_root_candidates"]
            dest.write_text(json.dumps(r))
            print(case, arm, notation(selected(r)), p["selected_status"], p["evaluated_reply_count"],
                  p["core_resolution_count"], e["steps"], e["watched"], flush=True)


if __name__ == "__main__":
    main()

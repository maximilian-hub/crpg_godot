"""Paired ordinary-breadth fallback experiment; run from the game root, serially."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_fallback import identity, selected
from review_dupre_matches import fixture
from review_dupre_quality import engine
from summarize_dupre_quality import notation


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot", required=True)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--stage", required=True, choices=["target", "controls", "slime-edge", "holdouts"])
    args = p.parse_args()
    out = args.out.resolve() / args.stage
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        p.error("Use a new output directory per stage")
    panel = json.loads(Path("tools/dupre_fallback_cases.json").read_bytes())
    if args.stage == "holdouts":
        panel = [(c["id"],c["record"],c["frame"],c["sha256"]) for c in
                 json.loads(Path("tools/dupre_quality_cases.json").read_bytes()) if c["use"] == "holdout"]
    elif args.stage == "target":
        panel = [r for r in panel if r[0] == "wraith42"]
    elif args.stage == "slime-edge":
        panel = [r for r in panel if r[0] == "slime85"]
    else:
        panel = [r for r in panel if r[0] in ("rhet20","minotaur42","slime85","quarterly46")]
    for index, (name,stem,i,digest) in enumerate(panel):
        game = json.loads((Path("saved_matches")/(stem+".crpggame")).read_bytes())
        fx = fixture(game,stem,i)
        frame = game["frames"][i]
        commit = [fx["position"],frame["action"]]
        if args.stage != "holdouts": commit.append(game["frames"][i+1]["action"])
        assert hashlib.sha256(json.dumps(commit,sort_keys=True,separators=(",",":")).encode()).hexdigest() == digest
        fp = out / (name+".fixture.json")
        fp.write_text(json.dumps(fx))
        choices = {}
        trials = ["five1","five2","early","fixed"] if args.stage == "target" else ["five1"]
        if args.stage == "slime-edge": trials = ["71","78","five2"]
        for j, label in enumerate(trials):
            pair = {}
            timed = label.startswith("five")
            cap = label if label.isdigit() else "1" if label=="early" else "90"
            flags = ["--budget-ms=5000"] if timed else ["--schedule=breadth", "--reply-budget="+cap]
            for arm in (["off","on"] if (j+index)%2==0 else ["on","off"]):
                r = engine(args.godot,out,fp,"recorded" if timed else "schedule","--collateral-rescue="+arm,*flags)
                (out/f"{name}.{label}.{arm}.json").write_text(json.dumps(r))
                a = selected(r)
                k = identity(a)
                choices[k] = a
                c, = [c for c in r["candidates"] if c["selected"]]
                perf = r["performance"]
                witness = c.get("avoided_collateral", {})
                assert r["restored_rng"] and not perf["book_hit"] and not perf["invalid_root_candidates"]
                assert perf["backend"] == "classic_core" and (not witness or (arm == "on" and perf["unverified"]))
                print(name,label,arm,notation(a),perf["selected_status"],perf["covered_reply_count"],witness,flush=True)
                pair[arm] = (r, k)
            ref,exp = pair["off"][0],pair["on"][0]
            if not timed:
                for field in ("covered_reply_count","core_resolution_count","legal_action_generation_count"):
                    assert ref["performance"][field] == exp["performance"][field], (label,field)
            if args.stage == "target" and label != "early":
                assert pair["off"][1] != pair["on"][1] and any(c.get("avoided_collateral") and c["selected"] for c in exp["candidates"])
            elif name == "slime85" and timed and pair["off"][1] != pair["on"][1]:
                # This position has a one-HP opposing king. A time boundary can
                # change the policy fallback without this rule ever being armed.
                print("Slime timing mismatch: require same-work edge and exchange audit",flush=True)
                assert not any(c.get("avoided_collateral") for c in exp["candidates"])
            else:
                assert pair["off"][1] == pair["on"][1], (name, label, "review changed move before proceeding")
        cp = out/(name+".choices.json")
        cp.write_text(json.dumps(list(choices.values())))
        audit = engine(args.godot,out,fp,"audit","--audit-choices="+str(cp),"--quality-witnesses=on")
        (out/(name+".audit.json")).write_text(json.dumps(audit))
        assert set(choices) == {identity(a) for a in audit["audit"]} and not any(a["unsettled"] or a["loss"] for a in audit["audit"])
        if name == "wraith42":
            for a in audit["audit"]:
                assert (a["floor"][:2] == [1,1] if choices[identity(a)]["piece_type"]=="queen" else a["floor"][:2]==[1,0])
        if name == "slime85":
            assert all(a.get("material_answer", {}).get("balance", a["floor"][2]) >= -6
                       and a["floor"][0] == 7 for a in audit["audit"])
        print(name,"audited",sum(a["reply_count"] for a in audit["audit"]),flush=True)


if __name__ == "__main__":
    main()

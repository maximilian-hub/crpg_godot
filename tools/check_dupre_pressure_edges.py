"""Negative controls for the offline major-pressure scheduler. No recorded matches are edited."""
import argparse
import gzip
import json
from pathlib import Path

from review_dupre_matches import key
from review_dupre_quality import engine


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arm", choices=["on","handoff"], default="on")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        ap.error("Use a fresh output directory.")
    with gzip.open("tests/fixtures/dupre_completion/slime166.json.gz") as src:
        fx = json.load(src)
    fx["review_context"]["settings"].update(unlimited_replies=True, unlimited_time=True)

    if args.arm == "handoff":
        # Bracket the existing 700-resolution comparison; measure BOTH
        # the chosen fallback and the focused root's remaining replies.
        fp = out/"boundary.fixture.json"
        fp.write_text(json.dumps(fx))
        for cap in [650, 700, 725, 750]:
            r = engine(args.godot, out, fp, "recorded", "--major-pressure=handoff", f"--resolution-cap={cap}")
            (out/f"boundary.{cap}.json").write_text(json.dumps(r))
            p = r["performance"]
            rc4, = [c for c in r["candidates"] if c["action"]["from"] == [4,0] and c["action"]["target"] == [4,2]]
            assert p["core_resolution_count"] == cap and not p["invalid_root_candidates"]
            if not p["unverified"]:
                selected, = [c for c in r["candidates"] if c["selected"]]
                assert selected["status"] == "complete" and selected["replies_evaluated"] == selected["replies_available"]
            print("Slime boundary", cap, r["selected"]["target"], p["selected_status"],
                  rc4["replies_evaluated"], "/", rc4["replies_available"], flush=True)

    # No completed reply / no witness may never grant extra slots.
    # Then remove the defending queen: White can take Rc4 without Qa2xc4.
    # Deliberately a new synthetic position, not a reproduction of private history.
    for label, cap in [("interrupted", 1), ("without-defender", 700)]:
        if label == "without-defender":
            pieces = fx["position"]["pieces"]
            defender, = [p for p in pieces if p["type"] == "queen" and p["color"] == "black" and p["coordinate"] == [6, 0]]
            pieces.remove(defender)
            fx["review_context"].update(settled_history=[], own_actions=[], history_label="synthetic, history cleared")
        fp = out/(label+".fixture.json")
        fp.write_text(json.dumps(fx))
        r = engine(args.godot, out, fp, "recorded", "--major-pressure="+args.arm, f"--resolution-cap={cap}")
        (out/(label+".json")).write_text(json.dumps(r))
        p, e = r["performance"], r["pressure"]
        assert p["core_resolution_count"] <= cap and not p["invalid_root_candidates"]
        assert key(r["selected"]) in {key(a) for a in r["legal"]}
        if label == "interrupted":
            assert p["unverified"] and p["covered_reply_count"] == 0
            assert not e["witness"] and not e["bonus_replies"]
        else:
            wanted = next(a for a in r["legal"] if a["from"] == [4,0] and a["target"] == [4,2])
            # Independently audit the actual punishment even if a changed shortlist
            # does not nominate the poisoned move. Don't call that a tested veto.
            choices = out/"rc4.json"
            choices.write_text(json.dumps([wanted]))
            audit = engine(args.godot, out, fp, "audit", "--audit-choices="+str(choices), "--quality-witnesses=on")
            row, = audit["audit"]
            assert row["unsettled"] == 0 and row["floor"][3] == 0
            assert row["material_reply"]["from"] == [5,2] and row["material_reply"]["target"] == [4,2]
            assert (not e["focus"] or key(e["focus"]) != key(wanted)) and key(r["selected"]) != key(wanted)
            print("Poisoned Rc4 nominated:", any(key(a) == key(wanted) for a in e["nominated"]))
        print(label, "PASS", flush=True)


if __name__ == "__main__":
    main()

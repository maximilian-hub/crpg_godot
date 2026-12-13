"""Audit saved last-move losses; replay ordinary Dupre only where a defense exists.

Run serially from the project root: --godot /path/to/Godot --out /new/directory
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from review_dupre_fallback import identity, selected
from review_dupre_matches import fixture
from review_dupre_quality import engine
from summarize_dupre_quality import notation

DEFENSE = {"survives", "won", "draw", "extra_turn"}


def endings(folder):
    seen = set()
    for path in sorted(folder.glob("*.crpggame")):
        game = json.loads(path.read_bytes())
        for i,(prev, ours, opp) in enumerate(zip(game["frames"], game["frames"][1:], game["frames"][2:]), 1):
            ai = ours.get("ai") or {}
            if (ai.get("brain_id") != "dupre" or ai.get("performance", {}).get("book_hit")
                    or ours["kind"] != "gameplay" or opp["kind"] != "gameplay"
                    or ours["position"]["battle"]["over"] or not opp["position"]["battle"]["over"]
                    or opp["action"].get("color") not in ("black","white")
                    or opp["action"]["color"] == ai["color"] or opp["position"]["battle"]["result"] != opp["action"]["color"]):
                continue
            fx = fixture(game, path.stem, i)
            # Include reconstructed history and RNG: identical boards can mean
            # different decisions. The record filename itself isn't identity.
            commit = [prev["position"],ours["action"],opp["action"],fx["review_context"]]
            digest = hashlib.sha256(json.dumps(commit, sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if digest not in seen:
                seen.add(digest)
                yield fx,ours["action"],opp["action"],digest


def verdict(roots):
    statuses = {r["status"] for r in roots}
    if statuses & DEFENSE: return "defense exists"
    return "all refuted" if statuses == {"lost"} else "inconclusive"


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--godot",required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): ap.error("Use a fresh output directory")
    summary = []
    for fx, historical, reply, digest in endings(Path("saved_matches")):
        name = fx["source"]["record"]+"."+str(fx["source"]["frame"])
        prefix = out / name
        fp = Path(str(prefix)+".fixture.json")
        fx["review_context"]["settings"].update(unlimited_time=True,unlimited_replies=True)
        fp.write_text(json.dumps(fx))
        audit = engine(args.godot,out,fp,"last-defense")
        assert audit["source"] == fx["source"]
        roots = audit["roots"]
        by = {}
        for r in roots:
            k = identity(r["action"])
            if k in by and by[k] != r: raise ValueError("Identical native path with different outcome")
            by[k] = r
        saved = by.get(identity(historical))
        row = dict(source=fx["source"], digest=digest, verdict=verdict(roots),
                   counts=dict(Counter(r["status"] for r in by.values())), slots=len(roots), paths=len(by),
                   replies=sum(r["settled"] for r in roots), failed=sum(r["failed"] for r in roots),
                   recorded=notation(historical), recorded_status=saved["status"] if saved else "not legal today",
                   played_reply=notation(reply), trials={})
        Path(str(prefix)+".audit.json").write_text(json.dumps(audit))
        print(name,row["counts"],"recorded:",row["recorded_status"],flush=True)
        if row["verdict"]=="defense exists":
            for tag,opts in [("five", ["--budget-ms=5000"]),("full",[])]:
                r = engine(args.godot,out,fp,"recorded",*opts)
                Path(str(prefix)+"."+tag+".json").write_text(json.dumps(r))
                p = r["performance"]
                assert r["source"]==audit["source"] and r["restored_rng"] and not p["book_hit"] and p["backend"]=="classic_core"
                assert r["limits"][:2] == ([5000,-1] if opts else [-1,-1]) and not p["invalid_root_candidates"]
                if tag=="full" and p["incomplete_root_candidates"]: raise ValueError("Unfinished reference")
                a = selected(r)
                c = by[identity(a)]
                assert {identity(b) for b in r["legal"]} == set(by)
                row["trials"][tag] = dict(move=notation(a),board=c["status"],search=p["selected_status"],
                                           seconds=round(r["elapsed_usec"]/1e6,3),witness=notation(c["witness"]))
                print(tag,row["trials"][tag],flush=True)
        summary.append(row)
        (out/"summary.json").write_text(json.dumps(summary,indent=2))


if __name__=="__main__":
    run()

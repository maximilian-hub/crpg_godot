"""Offline deadline evidence study. Run each stage serially from the project root."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_matches import fixture
from review_dupre_quality import engine


def identity(a):
    return (a["piece_id"], a["kind"], tuple(a["from"]), tuple(a["target"]), tuple(map(tuple, a["path"])))


def selected(r):
    a, = [a for a in r["legal"] if all(a[k] == r["selected"][k] for k in ("kind", "from", "target", "path", "piece_type"))]
    return a


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--stage", required=True, choices=["plain", "trace", "repeat", "audit", "full"])
    ap.add_argument("--cases", nargs="+")
    ap.add_argument("--ms", type=int, default=5000)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    cases = json.loads(Path("tools/dupre_fallback_cases.json").read_bytes())
    holdouts = {c["record"] for c in json.loads(Path("tools/dupre_quality_cases.json").read_bytes()) if c["use"] == "holdout"}
    if args.ms < 1 or args.cases and set(args.cases) - {c[0] for c in cases}:
        ap.error("Unknown case or invalid clock")
    for name, stem, i, digest in cases:
        if args.cases and name not in args.cases:
            continue
        assert stem not in holdouts
        game = json.loads((Path("saved_matches") / (stem + ".crpggame")).read_bytes())
        fx = fixture(game, stem, i)
        frame, following = game["frames"][i:i+2]
        commit = [fx["position"], frame["action"], following["action"]]
        assert hashlib.sha256(json.dumps(commit, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == digest
        assert frame["ai"]["performance"]["fallback_used"] and not frame["ai"]["performance"]["book_hit"]
        fp = out / f"{name}.fixture.json"
        encoded = json.dumps(fx)
        if fp.exists() and fp.read_text() != encoded:
            raise ValueError("Fixture changed: " + name)
        fp.write_text(encoded)
        dest = out / f"{name}.{args.ms}.{args.stage}.json"
        if dest.exists():
            raise ValueError("Use a fresh output directory: " + str(dest))
        if args.stage == "audit":
            trace = json.loads((out / f"{name}.{args.ms}.trace.json").read_bytes())
            roots = {identity(r["action"]):r["action"] for r in trace["deadline_roots"]}
            for act in [frame["action"], selected(trace)]:
                if identity(act) in {identity(a) for a in trace["legal"]}:
                    roots[identity(act)] = act
            acts = out / f"{name}.{args.ms}.choices.json"
            acts.write_text(json.dumps(list(roots.values())))
            r = engine(args.godot, out, fp, "audit", "--audit-choices="+str(acts), "--quality-witnesses=on", "--reply-facts=on")
            assert {identity(a) for a in r["audit"]} == roots.keys() and not any(a["unsettled"] for a in r["audit"])
        elif args.stage == "full":
            fx["review_context"]["settings"].update(unlimited_time=True, unlimited_replies=True)
            unlimited = out / f"{name}.uncapped.fixture.json"
            unlimited.write_text(json.dumps(fx))
            r = engine(args.godot, out, unlimited, "recorded")
            assert (r["limits"][:2] == [-1,-1] and not r["performance"]["unverified"]
                    and not r["performance"]["incomplete_root_candidates"] and not r["performance"]["invalid_root_candidates"])
        else:
            r = engine(args.godot, out, fp, "recorded", "--budget-ms="+str(args.ms),
                       *(["--deadline-evidence=on"] if args.stage == "trace" else []))
            assert r["restored_rng"] and r["performance"]["backend"] == "classic_core" and not r["performance"]["book_hit"]
            assert selected(r) and not r["performance"]["invalid_root_candidates"]
            assert r["limits"][0] == args.ms
        dest.write_text(json.dumps(r))
        print(dest.name, r.get("selected", {}).get("target"), flush=True)


if __name__ == "__main__":
    run()

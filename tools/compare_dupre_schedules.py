"""Paired replay experiment. Run from the game root; each trial gets a new process."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from review_dupre_matches import fixture, key


# Recorded-settings reply counts from the signed-off review, with a complete
# queen rescue at 200 and explicit caps on both sides of the Necromancer edge.
CAPS = {"summon": [140, 141, 142, 157], "charge": [103], "queen": [200],
        "wraith_defense": [126], "mortar": [363], "slime": [261],
        "qi_mobile": [39], "quiet": [137], "win": [1], "endgame": [184]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cases", nargs="+", choices=list(CAPS), default=list(CAPS))
    budgets = parser.add_mutually_exclusive_group()
    budgets.add_argument("--reply-budgets", type=int, nargs="+", help="override each selected case's reply caps")
    budgets.add_argument("--resolution-budgets", type=int, nargs="+",
                        help="instead of reply caps, stop at these authoritative core resolution counts")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        parser.error("use a fresh output directory")
    limits = args.resolution_budgets or args.reply_budgets
    if limits and min(limits) < 1:
        parser.error("budgets must be positive")
    manifest = {row[0]: row for row in json.loads(Path("tools/dupre_review_cases.json").read_text())}
    for name in args.cases:
        _, _, stem, index, _, digest = manifest[name]
        record = json.loads((Path("saved_matches") / (stem + ".crpggame")).read_text())
        fx = fixture(record, stem, index)
        commitment = [fx["position"], record["frames"][index]["action"]]
        if hashlib.sha256(json.dumps(commitment, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != digest:
            raise ValueError("Record no longer matches manifest: " + name)
        path = out / (name + ".fixture.json")
        path.write_text(json.dumps(fx))
        for cap in limits or CAPS[name]:
            pair = []
            breadth_trace = []
            for arm in ["breadth", "finish"]:
                reply_cap = 1000000 if args.resolution_budgets else cap
                cmd = [args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
                       "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(path),
                       "--mode=schedule", "--schedule="+arm, "--reply-budget="+str(reply_cap),
                       "--trace="+("1" if name == "summon" else "0")]
                if args.resolution_budgets:
                    cmd.append("--resolution-budget="+str(cap))
                run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=240)
                rows = [json.loads(s[7:]) for s in run.stdout.splitlines() if s.startswith("REVIEW ")]
                if run.returncode or len(rows) != 1 or "SCRIPT ERROR" in run.stdout:
                    raise RuntimeError(run.stdout[-6000:])
                r, = rows
                if key(r["selected"]) not in {key(a) for a in r["legal"]}:
                    raise ValueError("Illegal selection")
                perf = r["performance"]
                metric = "core_resolution_count" if args.resolution_budgets else "evaluated_reply_count"
                if perf[metric] > cap or perf["invalid_root_candidates"]:
                    raise ValueError("Invalid search or reply limit overrun")
                if r["trace"]:
                    trace = r["trace"]
                    if len(trace) != perf["evaluated_reply_count"] or not all(e["valid"] for e in trace):
                        raise ValueError("Invalid or missing reply trace")
                    if arm == "breadth":
                        breadth_trace = trace
                    else:
                        n = r["promotion"].get("after_reply", min(len(trace), len(breadth_trace)))
                        if breadth_trace[:n] != trace[:n]:
                            raise ValueError("Changed evidence before promotion")
                        if r["promotion"]:
                            bonus = trace[n]
                            root_key = key(r["promotion"]["root"])
                            if key(bonus["root"]) != root_key or not bonus["forcing"]:
                                raise ValueError("Did not spend the extra slot on the nominated forcing reply")
                            for row in r["candidates"]:
                                if key(row["action"]) == root_key and row["forcing_coverage_complete"] != bonus["complete"]:
                                    raise ValueError("Interrupted forcing reply incorrectly counted as completed")
                (out / f"{name}.{cap}.{arm}.json").write_text(json.dumps(r))
                pair.append(perf[metric])
                print(name, cap, arm, r["selected"]["target"], perf["evaluated_reply_count"],
                      perf["core_resolution_count"], r["promotion"], flush=True)
            if pair[0] != pair[1]:
                print("Work counts differ (early termination); do not treat as an equal-work pair", flush=True)


if __name__ == "__main__":
    main()

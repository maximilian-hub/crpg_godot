"""Measure the real work from forcing screen to first exact incumbent; run from game root."""
import argparse
from collections import Counter
import json
from pathlib import Path

from compare_dupre_completion import CASES, load_case, read_trial
from review_dupre_matches import key

TARGETS = [case for case in CASES if case[0] in ("necro42", "slime43", "slime166")]


def totals(rows):
    costs = [r["cost"] for r in rows]
    reasons = Counter()
    for c in costs:
        reasons.update(c["reasons"])
    return dict(replies=len(rows), nodes=sum(c["nodes"] for c in costs),
                active=sum(c["end"]["active"] - c["start"]["active"] for c in costs),
                extensions=sum(c["extension_active"] for c in costs),
                static=sum(c["static"] for c in costs), resolve=sum(c["resolve"] for c in costs),
                reasons=dict(reasons))


def analyze(timed, trace):
    rows, exact = trace["trace"], trace["first_exact"]
    if (not rows or not exact or not trace["screen_end"] or not trace["restored_rng"]
            or trace["source"] != timed["source"] or trace["legal"] != timed["legal"]
            or key(exact["action"]) != key(trace["selected"])
            or not trace["cost"]["incumbent_completion_succeeded"]
            or trace["performance"]["unverified"] or trace["performance"]["invalid_root_candidates"]
            or timed["performance"]["invalid_root_candidates"]):
        raise ValueError("No clean, comparable first exact incumbent")
    screen = [r for r in rows if r["cost"]["phase"] == "screen"]
    focus = [r for r in rows if r["cost"]["phase"] == "incumbent"]
    if (not focus or rows != screen + focus or not all(r["forcing"] for r in screen)
            or any(r["forcing"] or key(r["root"]) != key(exact["action"]) for r in focus)):
        raise ValueError("Expected a forcing screen followed by one quiet-reply tail")
    for r in rows:
        c = r["cost"]
        if (not r["valid"] or not r["complete"] or c["resolutions"] != 1 + c["nodes"]
                or sum(c["reasons"].values()) != c["nodes"]
                or not 0 <= c["extension_active"] <= c["end"]["active"] - c["start"]["active"]):
            raise ValueError("Incomplete reply or inconsistent extension accounting")
    mine = [r for r in rows if key(r["root"]) == key(exact["action"])]
    identities = {(r["piece"], key(r)) for r in mine}
    if (len(identities) != len(mine) or len(mine) != exact["covered"] or len(mine) != exact["available"]
            or min(r["score"] for r in mine) != exact["score"]):
        raise ValueError("Exact coverage or score disagrees with traced replies")
    n = timed["cost"]["completed_replies"]
    # Compare each root's completed slots, not attempts (deadline can cut an
    # extension in two). These small fixtures fit all roots in CPU diagnostics.
    if n < len(rows):
        seen = Counter(key(r["root"]) for r in rows[:n])
        counted = {key(c["action"]): c["replies_evaluated"] for c in timed["candidates"]}
        if sum(counted.values()) != n or any(counted.get(k) != v for k, v in seen.items()):
            raise ValueError("Timed coverage does not match deterministic reply prefix")
    missing = [r for r in rows[n:] if r["cost"]["phase"] == "incumbent"]
    worst, lowers_floor = float("inf"), 0
    for r in mine:
        if not r["forcing"] and r["score"] < worst:
            lowers_floor += 1
        worst = min(worst, r["score"])
    return dict(exact=exact, screen_end=trace["screen_end"], screen=totals(screen),
                focus=totals(focus), beyond_deadline=totals(missing),
                missing_screen=max(0, len(screen)-n), timed_replies=n, quiet_lowers_floor=lowers_floor,
                timed_verified=not timed["performance"]["unverified"])


def run(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) or args.repeats < 1:
        raise ValueError("Use a fresh output directory and positive repeat count")
    result = []
    for i in range(args.repeats):
        for case in TARGETS[i % len(TARGETS):] + TARGETS[:i % len(TARGETS)]:
            name = case[0]
            fixture = out/f"{name}.fixture.json"
            if i == 0:
                fixture.write_text(json.dumps(load_case(*case)))
            def trial(mode, *options):
                cmd = [args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
                       "--script", "res://tools/benchmark_dupre_fixture.gd", "--",
                       "--fixture="+str(fixture), "--mode="+mode, *options]
                row = read_trial(cmd)
                (out/f"{name}.{mode}.{i}.json").write_text(json.dumps(row))
                return row
            pair = {}
            for mode in (("recorded","tail") if i % 2 == 0 else ("tail","recorded")):
                options = ["--completion=incumbent","--budget-ms=5000"] if mode == "recorded" else []
                pair[mode] = trial(mode, *options)
            sample = analyze(pair["recorded"], pair["tail"])
            if i == 0:
                # Same number of replies, no per-reply cost callbacks or detailed
                # profiling. Existing probe records identities and scores only.
                rows = pair["tail"]["trace"]
                reference = trial("schedule", "--completion=incumbent", "--schedule=breadth",
                                  "--trace=1", f"--reply-budget={len(rows)}")
                if (reference["trace"] != [{k:v for k,v in r.items() if k != "cost"} for r in rows]
                        or reference["candidates"] != pair["tail"]["candidates"]
                        or reference["selected"] != pair["tail"]["selected"]):
                    raise ValueError("Instrumentation changed search evidence: " + name)
            result.append(dict(case=name, repeat=i, **sample))
            print(name, i, "exact at %.2fs" % (sample["exact"]["wall"]/1e6),
                  "missing quiet replies:", sample["beyond_deadline"]["replies"], flush=True)
    (out/"summary.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot", required=True)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--repeats", type=int, default=3)
    run(p.parse_args())

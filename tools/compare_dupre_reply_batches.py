"""Matched fixed-work ordering checks and a separate five-second completion experiment."""
import argparse
import json
from pathlib import Path

from compare_dupre_completion import BOUND_CASES, CASES, load_case, read_trial
from compare_dupre_quiescence_bounds import reject_partial_as_exact
from review_dupre_matches import key


def compare_order(a, b):
    if a["reply_batch"] != 0 or b["reply_batch"] != 4 or a["performance"]["quiescence_bounds_enabled"] != b["performance"]["quiescence_bounds_enabled"]:
        raise ValueError("Mismatched fixed-work arms")
    for field in ("legal", "trace", "selected", "candidates", "quiescence_nodes"):
        if a[field] != b[field]:
            raise ValueError("Batching changed " + field)
    for field in ("covered_reply_count", "exact_root_candidates", "bounded_reply_count",
                  "core_resolution_count", "legal_action_generation_count", "unverified"):
        if a["performance"][field] != b["performance"][field]:
            raise ValueError("Batching changed " + field)
    if b["performance"]["invalid_root_candidates"]:
        raise ValueError("Invalid fixed-work root")


def run(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) or args.repeats < 1:
        raise ValueError("Use a fresh directory and positive repeat count")
    samples = []
    for name,stem,frame in CASES + BOUND_CASES:
        if name not in args.cases: continue
        fixture = out/f"{name}.fixture.json"
        fixture.write_text(json.dumps(load_case(name,stem,frame)))
        def trial(label, mode, *extra):
            r = read_trial([args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
                            "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(fixture),
                            "--mode="+mode, *extra])
            (out/f"{name}.{label}.json").write_text(json.dumps(r))
            return r
        for flag in ("off", "on"):
            opts = ["--schedule=breadth","--completion=breadth","--trace=1","--bound-evidence=1",
                    "--quiescence-bounds="+flag, "--reply-budget="+("113" if name=="quarterly" else "60")]
            a,b = [trial(f"fixed.{flag}.{batch}", "schedule", "--reply-batch="+batch, *opts) for batch in ("0","4")]
            compare_order(a,b)
            print(name,flag,"fixed coverage",len(b["trace"]),flush=True)
        if name not in ("necro42","slime43","slime166"): continue
        # Isolate the scheduler: ALL timed arms use the same batching and experimental cutoff.
        common = ["--reply-batch=4","--quiescence-bounds=on"]
        full = trial("reference","schedule",*common,"--schedule=breadth","--completion=breadth",
                     "--root-pruning=off","--reply-budget=1000000")
        roots = {key(c["action"]):c for c in full["candidates"]}
        if (full["performance"]["invalid_root_candidates"] or len(roots) != full["performance"]["prepared_root_candidates"]
                or any(c["status"] not in ("complete","refuted") for c in roots.values())):
            raise ValueError("Incomplete full-shortlist comparator")
        audit = {key(a):a for a in trial("audit","audit")["audit"] if "path" in a}
        arms = ["breadth","incumbent","half"]
        for i in range(args.repeats):
            for arm in arms[i%3:] + arms[:i%3]:
                t = trial(f"{arm}.{i}","recorded",*common,"--completion="+arm,"--budget-ms=5000")
                p = t["performance"]
                if t["reply_batch"] != 4 or not p["quiescence_bounds_enabled"] or p["budget_usec"] != 5000000:
                    raise ValueError("Mismatched timed settings")
                reject_partial_as_exact(t)
                k = key(t["selected"])
                facts = audit[k]
                if (t["legal"] != full["legal"] or k not in {key(a) for a in t["legal"]}
                        or facts["loss"] or facts["unsettled"] or p["invalid_root_candidates"]):
                    raise ValueError(f"{name}/{arm}: illegal, unsettled or immediate loss")
                if not p["unverified"]:
                    chosen, = [c for c in t["candidates"] if c["selected"]]
                    if chosen["search_score"] != roots[k]["search_score"]:
                        raise ValueError("Verified decision disagrees with exhaustive value")
                sample = dict(case=name, arm=arm, repeat=i, covered=p["covered_reply_count"],
                              verified=not p["unverified"], selected=t["selected"], floor=facts["floor"],
                              matches_full=k==key(full["selected"]), focused=t["cost"]["incumbent_completion_attempted"])
                samples.append(sample)
                print(name,arm,i,sample["covered"],sample["verified"],sample["matches_full"],flush=True)
    (out/"summary.json").write_text(json.dumps(samples, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--cases", nargs="+", choices=[c[0] for c in CASES+BOUND_CASES],
                        default=["cannon","quarterly","charge","necro42","slime43","slime166"])
    run(parser.parse_args())

"""Compare summon-reply classification with/without child-local facts, in the same build."""
import argparse
import json
from pathlib import Path

from compare_dupre_completion import CASES, BOUND_CASES, load_case, read_trial
from compare_dupre_quiescence_bounds import reject_partial_as_exact
from compare_dupre_reply_cost import signature
from review_dupre_matches import key


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot", required=True)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--repeats", type=int, default=3)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) or args.repeats < 1:
        p.error("Use a fresh directory and positive repeat count")
    for name, stem, frame in BOUND_CASES + CASES:
        if name not in ("cannon", "charge"): continue  # Necromancer opponent; non-summoning control.
        fixture = out/f"{name}.fixture.json"
        fixture.write_text(json.dumps(load_case(name, stem, frame)))
        def trial(tag, mode, *opts):
            r = read_trial([args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
                            "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(fixture),
                            "--mode="+mode, "--quiescence-bounds=off", "--reply-batch=4", "--completion=breadth", *opts])
            (out/f"{name}.{tag}.json").write_text(json.dumps(r))
            return r
        audit = {key(a): a for a in trial("audit", "audit")["audit"] if "path" in a}
        for i in range(args.repeats if name == "cannon" else 1):
            for mode in ("reply-cost", "schedule", "recorded"):
                pair = []
                for arm in (("off","on") if i % 2 == 0 else ("on","off")):
                    opts = ["--summon-facts="+arm]
                    if mode == "schedule":
                        opts += ["--schedule=breadth", "--reply-budget=60", "--trace=1", "--bound-evidence=1"]
                    elif mode == "recorded":
                        opts += ["--budget-ms=5000"]
                    r = trial(f"{mode}.{i}.{arm}", mode, *opts)
                    if r["summon_facts"] != arm:
                        raise ValueError("Wrong classification arm")
                    if mode == "reply-cost":
                        # The Godot harness also compares the complete sorted descriptors per child.
                        buckets = r["classification"]
                        if bool(buckets.get("bone_summon")) != (name == "cannon"):
                            raise ValueError("Unexpected fixture coverage")
                        pair.append((r["children"], {k: v["count"] for k, v in buckets.items()}))
                        print(name, mode, arm, buckets, flush=True)
                    else:
                        reject_partial_as_exact(r)
                        facts = audit[key(r["selected"])]
                        perf, cost = r["performance"], r["cost"]
                        if (r["reply_batch"] != 4 or perf["quiescence_bounds_enabled"]
                                or (mode == "schedule" and len(r["trace"]) != 60)
                                or (mode == "recorded" and perf["budget_usec"] != 5_000_000)):
                            raise ValueError("Mismatched search settings or reply coverage")
                        if (key(r["selected"]) not in {key(a) for a in r["legal"]}
                                or facts["loss"] or facts["unsettled"] or perf["invalid_root_candidates"]):
                            raise ValueError("Illegal, losing, unsettled or invalid decision")
                        pair.append(signature(r) if mode == "schedule" else r["legal"])
                        print(name, mode, arm, "covered", perf["covered_reply_count"], "active_ms",
                              round((cost["thinking_usec"]-cost["cooperative_wait_usec"])/1000),
                              perf["selected_status"], flush=True)
                if pair[0] != pair[1]:
                    raise ValueError(f"{name}/{mode}: fixed work, ordering or legality changed")


if __name__ == "__main__":
    main()

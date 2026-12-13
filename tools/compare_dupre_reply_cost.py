"""Run paired, sequential before/after Godot processes on the same saved decision.

See REPLAY_PERFORMANCE_TELEMETRY.md for the baseline and fixture requirements.
Raw trial JSON is kept for independent inspection; no timing pass/fail threshold.
"""
import argparse
import json
from pathlib import Path
import subprocess

CAPS = {"charge": 103, "endgame": 184, "summon": 157,
        "necro20": 32, "necro42": 32, "slime43": 32, "slime166": 32}


def signature(r):
    p = r["performance"]
    return (r["selected"], r["candidates"], r.get("trace"), r["legal"],
            [p[k] for k in ("evaluated_reply_count", "core_resolution_count", "state_copy_count",
                            "legal_action_generation_count", "exact_root_candidates",
                            "incomplete_root_candidates", "pruned_root_candidates", "invalid_root_candidates",
                            "refuted_root_candidates", "policy_reactions_resolved", "selected_status")],
            r["cost"]["quiescence_node_count"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot", "before", "after", "fixtures", "out"):
        ap.add_argument("--"+arg, required=True, type=Path)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--cases", nargs="+", choices=list(CAPS), default=["summon","charge","endgame"])
    ap.add_argument("--modes", nargs="+", choices=["profile","work","time"], default=["profile","work","time"])
    ap.add_argument("--completion", choices=["breadth", "incumbent"], default="breadth")
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) or args.repeats < 1:
        ap.error("use an empty output directory and positive repeat count")
    for n in range(args.repeats):
        for case in args.cases:
            for mode in args.modes:
                if mode == "profile" and n > 0: continue
                pair = {}
                for label in (["before","after"] if n % 2 == 0 else ["after","before"]):
                    tag = f"{case}.{mode}.{n}.{label}"
                    cmd = [str(args.godot.resolve()), "--headless", "--path", str(getattr(args, label).resolve()),
                           "--log-file", str(out/(tag+".log")), "--script", "res://tools/benchmark_dupre_fixture.gd",
                           "--", "--fixture="+str((args.fixtures/(case+".fixture.json")).resolve()),
                           "--completion="+args.completion]
                    if mode == "time":
                        cmd += ["--mode=recorded", "--budget-ms=5000"]
                    else:
                        cmd += ["--mode=schedule", "--schedule=breadth",
                                "--reply-budget="+str(CAPS[case])]
                        if mode == "profile":
                            cmd += ["--profile=1", "--trace=1"]
                    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                    rows = [json.loads(s[7:]) for s in proc.stdout.splitlines() if s.startswith("REVIEW ")]
                    if proc.returncode or len(rows) != 1 or "SCRIPT ERROR" in proc.stderr + proc.stdout:
                        raise RuntimeError((proc.stderr+proc.stdout)[-4000:])
                    r, = rows
                    (out/(tag+".json")).write_text(json.dumps(r, separators=(",",":")))
                    c, p = r["cost"], r["performance"]
                    active = c["thinking_usec"] - c["cooperative_wait_usec"]
                    if not (0 < p["evaluation_usec"] <= active <= c["thinking_usec"]):
                        raise ValueError("invalid aggregate timer: "+tag)
                    if p["invalid_root_candidates"]:
                        raise ValueError("unexpected invalid candidate: "+tag)
                    print(tag, "active_ms",round(active/1000),"replies",p["evaluated_reply_count"],
                          "exact",p["exact_root_candidates"], "slice_ms",round(p["maximum_uninterrupted_usec"]/1000,1),flush=True)
                    pair[label] = r
                if mode != "time" and signature(pair["before"]) != signature(pair["after"]):
                    raise ValueError("fixed-work search changed: "+tag)


if __name__ == "__main__":
    main()

"""Compare the live work limit with an independent stop on core resolutions."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from run_dupre_audit import SHARED
from run_dupre_planning_exam import engine, freeze, key, notation, read, runtime_files, save, sha, unresolved_stop


def check(out, godot, timed, model):
    _, inputs = freeze(out, godot)
    print("Runtime", sha(runtime_files(read(out / "build.json")["files"])), flush=True)
    for tag, cap in (("cannon158", 48), ("cannon34", 48), ("wraith42", 48),
                     ("quarterly100", 48), ("quarterly100", 116)):
        fixture = inputs[tag]
        fixture["review_context"]["settings"].update(think_seconds=7, unlimited_time=False, unlimited_replies=False)
        fixture["fixed_work"]["max_reply_leaves"] = cap
        path = out / f"{tag}.{cap}.fixture.json"
        save(path, fixture)
        live = engine(godot, out, path, "fixed", *SHARED)
        p = live["performance"]
        assert live["limits"] == [-1, cap, 6] and p["backend"] == "classic_core"
        assert not p["invalid_root_candidates"] and p["work_units_started"] == cap
        if p["incomplete_root_candidates"]:
            assert unresolved_stop(live) == "work"
        # All roots on these fixtures settle before reply search. Limit the
        # second run by physical resolutions with the production cap disabled.
        steps = p["prepared_root_candidates"] + cap
        ref = engine(godot, out, path, "schedule", *SHARED, "--schedule=breadth",
                     "--reply-budget=4096", f"--resolution-budget={steps}", "--trace=1", "--bound-evidence=1")
        assert ref["limits"] == [-1, -1, 6] and ref["performance"]["core_resolution_count"] == steps
        assert p["core_resolution_count"] == steps and live["selected"] == ref["selected"]
        assert live["candidates"] == ref["candidates"], (tag, cap)
        trace = ref["trace"]
        assert all(r["valid"] for r in trace)
        assert p["evaluated_reply_count"] == len(trace)
        assert live["cost"]["quiescence_node_count"] == sum(r["nodes"] for r in trace) == cap - len(trace)
        assert p["covered_reply_count"] == sum(r["complete"] for r in trace)
        print(tag, cap, notation(live["selected"]), p["selected_status"], len(trace), "replies,",
              cap - len(trace), "extensions,", p["covered_reply_count"], "covered", flush=True)
        if model:
            # Reply priorities and collateral evidence can differ on this backend.
            other = engine(godot, out, path, "fixed", *SHARED, "--backend=model")
            m = other["performance"]
            assert m["backend"] == "model" and not m["invalid_root_candidates"]
            assert m["work_units_started"] == cap == m["evaluated_reply_count"] + other["cost"]["quiescence_node_count"]
            assert key(other["selected"]) in {key(a) for a in other["legal"]}
            print(tag, cap, "model", notation(other["selected"]), m["selected_status"],
                  m["covered_reply_count"], "covered", flush=True)
        if timed and cap == 48:
            clock = engine(godot, out, path, "recorded", *SHARED)
            q = clock["performance"]
            assert clock["limits"] == [7000, 4096, 6] and q["work_units_started"] <= 4096
            assert not q["invalid_root_candidates"] and key(clock["selected"]) in {key(a) for a in clock["legal"]}
            print(tag, "7s", notation(clock["selected"]), q["selected_status"], q["work_units_started"],
                  "units,", q["covered_reply_count"], "covered", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--timed", action="store_true", help="Also check the normal clock on each position")
    parser.add_argument("--model", action="store_true", help="Also force the model simulation path at fixed work")
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        check(Path(folder).resolve(), args.godot, args.timed, args.model)

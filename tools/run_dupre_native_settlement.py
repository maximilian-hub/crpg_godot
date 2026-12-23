"""Run the C++ resolver on the frozen transcripts, synthetic controls and actual search samples."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import subprocess

from check_dupre_native import LOCK, REFERENCE, ROOT, compare, frozen, requests
from dupre_native_controls import synthetic
from dupre_settlement_controls import cases, confirm
from dupre_supplement import digest, invoke, read, require, runtime, save, sha
from run_dupre_native_generator import compile_driver, output

ORACLE = "res://tools/dupre_native/settlement_oracle.gd"
SOURCES = [ROOT/p for p in ("moves.cpp", "codec.cpp", "resolve.cpp", "replay.cpp")]
FILES = SOURCES + [ROOT/p for p in ("board.hpp", "codec.hpp", "resolve.hpp", "rules.gd")] + [
    Path(ORACLE[6:]), LOCK, REFERENCE, *[Path("tools")/p for p in (
        "dupre_native_controls.py", "dupre_settlement_controls.py", "run_dupre_native_generator.py",
        "run_dupre_native_settlement.py", "check_dupre_native.py", "dupre_danger_window.gd",
        "dupre_depth_ladder.gd", "dupre_danger_probe.gd", "dupre_promotion_probe.gd",
        "dupre_combined_probe.gd", "dupre_win_probe.gd", "dupre_repeat_census.gd")]]


def panels(data):
    roots = [dict(id=r["id"], position=r["initial"]["position"]) for r in data["rules"] if r["id"] in data["search"]]
    return dict(targeted=cases(), interior=roots,
                synthetic=[dict(r, sample_index=i) for i,r in enumerate(synthetic())])


def protocol(godot, tasks):
    return dict(host=platform.platform(), godot=output(godot, "--version"), runtime=runtime(),
                probes={name:sha(group) for name, group in tasks.items()},
                sources={str(p):digest(p) for p in FILES})


def native(exe, mode, tasks):
    proc = subprocess.run([exe, mode], input=json.dumps(tasks), capture_output=True, text=True, timeout=180)
    require(not proc.returncode and not proc.stderr.strip(), proc.stderr[-3500:])
    rows = json.loads(proc.stdout)
    require(len(rows)==len(tasks), "Incomplete response")
    return rows


def compare_pack(exe, data, folder):
    tasks = requests(data["rules"])
    actual = native(exe, "replay", tasks)
    save(folder/"candidate.json", actual)
    compare(data["rules"], actual, "replay")
    lock = read(LOCK)
    require(sha(tasks)==lock["requests"] and sha(actual)==lock["rules"], "Changed pack")
    counts = {k:sum(v[k] for v in lock["counts"].values()) for k in lock["counts"]["italian"]}
    return dict(counts=counts, inputs=sha(tasks), outputs=sha(actual))


def samples(rows):
    return [s for r in rows for s in r["samples"]]


def validate_reference(rows, ref):
    for r in rows:
        expected = ref["search"][r["id"]]["search"]
        compare({k:expected[k] for k in ("depth","value")}, {k:r[k] for k in ("depth","value")})
        require(expected["resolutions"]==r["work"], "Different search work")
        fields = ("piece_id", "from", "target", "kind", "path")
        compare([{k:a[k] for k in fields} for a in expected["line"]], r["line"], r["id"])
    selected = samples(rows)
    require(len({sha(s["state"]) for s in selected})==len(selected), "Duplicate sampled state")
    require({s["ply"] for s in selected}=={-1,1,2,3}, "Missing ply or choice")


def descendants(step):
    yield step
    for child in step.get("answers", []):
        yield from descendants(child)


def compare_samples(exe, name, rows):
    parents = samples(rows)
    tasks = [dict(state=s["state"], commands=[r["command"] for r in s["steps"]]) for s in parents]
    expected = [s["steps"] for s in parents]
    actual = native(exe, "samples", tasks)
    compare(expected, actual, name)
    commands = [step for group in actual for step in group]
    steps = [child for step in commands for child in descendants(step)]
    require(all(step["status"] in ("completed","pending") for step in steps), "Unexpected fallback")
    return dict(positions=len(rows), sampled=len(parents), empty=sum(not r["samples"] for r in rows),
                by_ply=dict(Counter(str(s["ply"]) for s in parents)),
                commands=len(commands), transitions=len(steps), events=sum(len(s["events"]) for s in steps),
                choices=sum("option" in s["command"] for s in steps),
                dual_prompts=sum(bool(s["state"]["queue"]) for s in steps),
                rejections=sum("rejected" in s for s in steps), inputs=sha(tasks), outputs=sha(actual))


def compare_queued_inputs(exe, rows):
    # Also resume from a serialized two-king prompt, outside the original call.
    tasks, expected = [], []
    for parent in samples(rows):
        for step in parent["steps"]:
            if not step["state"]["queue"]:
                continue
            state = dict(step["state"])
            del state["legal"]
            tasks.append(dict(state=state, commands=[a["command"] for a in step["answers"]]))
            expected.append(step["answers"])
    require(len(tasks)==4, "Missing paired Necromancer controls")
    compare(expected, native(exe, "samples", tasks), "resume")
    return dict(states=len(tasks), commands=sum(map(len, expected)), inputs=sha(tasks), outputs=sha(expected))


def measure(godot, out, sanitize):
    require(Path.cwd() not in out.parents, "Keep the binaries outside the game")
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), "Use an empty directory")
    data = frozen()
    tasks = panels(data)
    spec = protocol(godot, tasks)
    require(spec["godot"]==read(REFERENCE)["protocol"]["reference"]["build"]["godot"], "Use the pinned Godot")
    save(out/"protocol.json", spec)
    for name, batch in tasks.items():
        folder = out/name
        folder.mkdir()
        rows = invoke(godot, folder, "grade", batch, script=ORACLE)
        if name=="targeted":
            confirm(rows)
        if name=="interior":
            validate_reference(rows, data)
        print(name, len(samples(rows)), "sampled states", flush=True)
    builds, checks = {}, None
    for build in (["release", "sanitized"] if sanitize else ["release"]):
        folder = out/build
        folder.mkdir()
        exe, builds[build] = compile_driver(folder, build=="sanitized", sources=SOURCES, name="replay")
        current = dict(frozen=compare_pack(exe, data, folder))
        for name in tasks:
            rows = read(out/name/"grade.out")
            current[name] = compare_samples(exe, name, rows)
            if name=="targeted":
                current["resume"] = compare_queued_inputs(exe, rows)
            print(build, name, current[name]["transitions"], "matching transitions", flush=True)
        if checks is not None:
            compare(checks, current, build)
        checks = current
    compare(spec, protocol(godot, tasks), "changed build")
    (out/"settlement.json").write_text(json.dumps(dict(protocol=spec, builds=builds, checks=checks), indent=2)+"\n")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sanitize", action="store_true", help="also require address and undefined behavior checks")
    args = ap.parse_args()
    measure(args.godot, args.out.resolve(), args.sanitize)

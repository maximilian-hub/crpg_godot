"""Compile and check the offline C++ board against frozen and freshly generated Godot states."""
import argparse
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess

from check_dupre_native import LOCK, REFERENCE, ROOT, compare, frozen, legal_panel
from dupre_native_controls import (SEED, confirm_probes, invalid_inputs, submissions, synthetic, targeted)
from dupre_supplement import digest, invoke, read, require, runtime, save, sha

ORACLE = "res://tools/dupre_native/generator_oracle.gd"
SOURCES = [ROOT/name for name in ("moves.cpp", "codec.cpp", "generator.cpp")]
FILES = SOURCES + [ROOT/"board.hpp", ROOT/"codec.hpp", ROOT/"resolve.hpp", Path(ORACLE[6:]), ROOT/"rules.gd",
                   Path("tools/dupre_native_controls.py"), Path("tools/check_dupre_native.py"),
                   Path("tools/run_dupre_native_generator.py"), LOCK]
FLAGS = ["-std=c++17", "-Wall", "-Wextra", "-Werror"]
SANITIZE = ["-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-fno-omit-frame-pointer"]


def output(*cmd):
    return subprocess.check_output(cmd, text=True, timeout=60).strip()


def compile_driver(folder, sanitize, *, sources=SOURCES, name="generator"):
    cxx = os.environ.get("CXX", "clang++")
    flags = FLAGS + (SANITIZE if sanitize else ["-O3"])
    pkg = shlex.split(output("pkg-config", "--cflags", "--libs", "libcjson"))
    exe = folder/name
    subprocess.run([cxx, *flags, *sources, *pkg, "-o", exe], check=True, timeout=180)
    return exe, dict(compiler=output(cxx, "--version").splitlines()[0], flags=flags,
                     cjson=output("pkg-config", "--modversion", "libcjson"), binary=digest(exe))


def run(exe, mode, data):
    proc = subprocess.run([exe, mode], input=json.dumps(data), capture_output=True, text=True, timeout=120)
    require(not proc.returncode, proc.stderr[-3000:])
    sizes = dict(item.split("=") for item in proc.stderr.split())
    require(set(sizes)=={"board_bytes", "action_bytes"}, proc.stderr)
    rows = json.loads(proc.stdout)
    require(len(rows)==len(data), "Incomplete output")
    return rows, {k:int(v) for k,v in sizes.items()}


def inspect(exe, states, expected, mode="states"):
    rows, sizes = run(exe, mode, states)
    actual = [row["legal"] for row in rows]
    compare(expected, actual, mode+".actions")
    compare(states, [row["state"] for row in rows], mode+".round_trip")
    return actual, sizes


def counts(states, lists):
    return dict(states=len(states), actions=sum(map(len, lists)),
                abilities=sum(a["kind"] for actions in lists for a in actions),
                inputs=sha(states), ordered_actions=sha(lists))


def verify(exe, data, fresh, folder):
    states, expected = legal_panel(data["rules"])
    actual, sizes = inspect(exe, states, expected)
    save(folder/"legal.json", actual)
    compare(actual, run(exe, "legal", states)[0], "repeat")
    result = dict(sizes=sizes, frozen=counts(states, actual))
    # Public snapshots have no pending prompts or ephemeral history IDs.
    roots = [row["initial"]["position"] for row in data["rules"]]
    lists = [row["initial"]["legal"] for row in data["rules"]]
    inspect(exe, roots, lists, "public")
    result["public_roots"] = counts(roots, lists)
    for label, generated in (("targeted", False), ("synthetic", True)):
        subset = [r for r in fresh if r["id"].startswith("generated_") == generated]
        extra = [r["state"] for r in subset]
        extra_actions = [r["actions"] for r in subset]
        inspect(exe, extra, extra_actions)
        result[label] = counts(extra, extra_actions)
        # Only the two stale-ID controls rely on the extra history field.
        plain = [r for r in subset if not r["id"].endswith("_stale")]
        inspect(exe, [r["state"]["position"] for r in plain], [r["actions"] for r in plain], "public")

    invalid = invalid_inputs(states)
    failed, _ = run(exe, "controls", list(invalid.values()))
    for key, row in zip(invalid, failed):
        require(set(row)=={"error"} and row["error"], "Accepted invalid input "+key)
    result["rejected_states"] = {k:v["error"] for k,v in zip(invalid, failed)}
    tests, answers = submissions(states, actual)
    checked, _ = run(exe, "controls", tests)
    compare(answers, [row["accepted"] for row in checked], "submitted")
    compare(states, [row["state"] for row in checked], "submitted.round_trip")
    compare(actual, [row["legal"] for row in checked], "submitted.actions")
    passed = sum(map(sum, answers))
    result["submitted"] = dict(accepted=passed, rejected=sum(map(len, answers))-passed,
                               inputs=sha(tests), answers=sha(answers))
    return result


def measure(godot, out, sanitize):
    require(Path.cwd() not in out.parents, "Use an output directory outside the game")
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), "Use a fresh directory")
    data = frozen()
    tasks = targeted()+synthetic()
    engine = output(godot, "--version")
    require(engine == read(REFERENCE)["protocol"]["reference"]["build"]["godot"], "Wrong engine")
    protocol = dict(godot=engine, host=platform.platform(), runtime=runtime(), seed=SEED, probes=sha(tasks),
                    sources={str(p):digest(p) for p in FILES})
    save(out/"protocol.json", protocol)
    fresh = invoke(godot, out, "grade", tasks, script=ORACLE)
    confirm_probes(fresh)
    builds, checks = {}, None
    for name in (["release", "sanitized"] if sanitize else ["release"]):
        folder = out/name
        folder.mkdir()
        exe, builds[name] = compile_driver(folder, name=="sanitized")
        current = verify(exe, data, fresh, folder)
        if checks is not None:
            compare(checks, current, name)
        checks = current
        print(name, checks["sizes"], checks["frozen"]["actions"], "frozen actions and",
              checks["targeted"]["actions"]+checks["synthetic"]["actions"], "additional actions matched", flush=True)
    require(protocol["runtime"]==runtime() and protocol["sources"]=={str(p):digest(p) for p in FILES},
            "Build changed during comparison")
    report = dict(protocol=protocol, builds=builds, checks=checks)
    (out/"generator.json").write_text(json.dumps(report, indent=2)+"\n")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sanitize", action="store_true", help="also run with address and undefined behavior sanitizers")
    args = ap.parse_args()
    measure(args.godot, args.out.resolve(), args.sanitize)

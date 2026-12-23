"""Rebuild the opt-in Intel worker with only the promotion and Raise Dead repair."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess

from check_dupre_native import compare
from dupre_native_controls import unit, position
from dupre_native_coverage import check_play, complete, request
from dupre_native_depth import compile_checks, play_request, run_search
from dupre_native_extension import CORE
from dupre_native_quarterly import Q, reference_inputs
from dupre_native_worker import W, WORKER, build, controls, stress
from dupre_supplement import digest, read, require, save, sha
from install_dupre_preview import LIB, install
from probe_dupre_opening import ROOT
from run_dupre_challenger import stable
from run_dupre_native_generator import compile_driver, output
from run_dupre_native_search import group
from run_dupre_native_settlement import ORACLE, SOURCES as STEPS, compare_samples
from run_dupre_native_worker import (ARCHIVE, CLASSIC, KING, LIMIT, ORDER, PLIES, batch,
                                     check_mirrors, freeze, run, sources, verify)

PATCH = ROOT/"promotion.patch"


def build_repair(verified, control, out):
    # Stage the frozen bridge, compiler settings and private cJSON first.
    info = build(verified, control, out)
    src = out/"src"/Q.parent
    subprocess.run(["patch", "-f", "-F", "0", "-p1", "-i", PATCH.resolve()],
                   cwd=src, check=True, timeout=20)
    archive = Path(output("pkg-config", "--variable=libdir", "libcjson"))/"libcjson.a"
    compare(info["archive"], digest(archive))
    cflags = shlex.split(output("pkg-config", "--cflags", "libcjson"))
    subprocess.run([os.environ.get("CXX", "clang++"), *info["flags"], "-I", verified/"ext/abi",
                    "-I", src, "-I", W, *cflags, src/"bridge.cpp", W/"worker.cpp",
                    *(src/f.name for f in CORE), archive, "-o", out/LIB], check=True, timeout=180)
    compare(info["deps"], [s.strip() for s in output("otool", "-L", out/LIB).splitlines()[2:]])
    compare(info["archs"], output("lipo", "-archs", out/LIB).split())
    info["library"] = digest(out/LIB)
    # Only the standalone driver needs to supply the worker's queue time
    # and optional cancellation handles. It is never linked into the scene.
    driver = src/"search_checks.cpp"
    text = driver.read_text()
    signature = "think(print(request),true)"
    require(text.count(signature) == 1, "Changed check driver")
    driver.write_text(text.replace(signature, "think(print(request),true,Clock::now(),nullptr,nullptr)"))
    compile_checks(out, src)
    compile_driver(out, False, sources=[src/p.name for p in STEPS], name="replay")
    return info


def captures():
    rows = []
    for side, rival, back in (("white", "black", 7), ("black", "white", 0)):
        end = 7-back
        pawn = unit("pawn", side, 1 if end == 0 else 6, 2, has_moved=True)
        move = "c7d8" if end == 0 else "c2d1"
        for label in ("defender", "actor", "both"):
            own = "classic_king" if label == "defender" else "necromancer_king"
            enemy = "classic_king" if label == "actor" else "necromancer_king"
            kings = [unit(own, side, back, 7), unit(enemy, rival, end, 7)]
            for kind in ("knight", "bishop", "rook", "queen"):
                victim = unit(kind, rival, end, 3)
                army = [*kings, pawn, victim]

                def add(suffix, units):
                    board = position(side, sorted(units, key=lambda t: t["coordinate"]))
                    rows.append(dict(id="_".join((side, label, kind, suffix)), position=board, moves=[move]))

                add("open", army)
                if kind == "rook" and label == "both":
                    # Only the vacated origin remains available. The first
                    # answer can occupy it before the second target check.
                    blocks = [unit("pawn", rival, r, c) for r in (end, pawn["coordinate"][0])
                              for c in (2, 3, 4) if [r, c] not in [pawn["coordinate"], victim["coordinate"]]]
                    add("crowded", army+blocks)
    return rows


def verify_rules(godot, out, verified):
    rows = group(godot, out/"promotions", captures(), ORACLE)
    result = compare_samples(out/"replay", "promotion", rows)
    # The old pilot deliberately rejected this second ply. Keep the older
    # archive and demonstrate the change without weakening other exclusions.
    nested = position("white", [unit("necromancer_king","white",7,7,current_cooldown=3),
                      unit("classic_king","black",0,4),unit("knight","white",7,3),unit("pawn","black",6,2)])
    tasks = [request("nested", nested, d) for d in (1,2)]
    one, rejected = run_search(verified/"checks", tasks)
    same, two = run_search(out/"checks", tasks)
    compare(one, same)
    compare({"status":"unsupported"}, rejected)
    require(complete(one, 1) and complete(two, 2), "Lost promotion branch")
    result["nested"] = sha([same, two])
    return result


def exercise(godot, previous, verified, out, info, sanitizers):
    boards, _, control = freeze(godot, previous, verified)
    archived = read(ARCHIVE)
    tasks = batch(boards)
    interruptions, missing = controls(boards, reference_inputs(previous)[0], verified/"checks")
    protocol = dict(sources=sources(), batch=sha(tasks), interruptions=sha(interruptions+missing),
                    order=ORDER, ms=LIMIT, seed=90210, book=False)
    compare(archived["protocol"], protocol)
    rules = verify_rules(godot, out, verified)
    print("Passed", rules["transitions"], "promotion transitions", flush=True)
    reference = run_search(out/"checks", [dict(t, ms=-1) for t in tasks])
    compare(archived["reference"], sha(reference))
    trials = []
    for i, arm in enumerate(ORDER):
        rows, rss = run(godot, verified, out, str(i)+"_"+arm, WORKER, list(map(play_request, tasks)), arm)
        timing = verify(tasks, rows, reference, arm)
        compare(archived["trials"][i]["decisions"], sha(stable(rows)))
        trials.append(dict(arm=arm, peak_bytes=rss, decisions=sha(stable(rows)), **timing))
        print(arm, timing["clock"], flush=True)
    cases = [dict(id=k, plies=PLIES) for k in (CLASSIC, KING)]
    games, _ = run(godot, verified, out, "openings", "res://"+str(W/"mirror.gd"), cases)
    mirrors = check_mirrors(games)
    outcomes = []
    life = "res://"+str(W/"lifecycle.gd")
    for i in range(2):
        observed, _ = run(godot, verified, out, "lifecycle"+str(i), life, interruptions)
        absent, _ = run(godot, verified, out, "missing"+str(i), life, missing, "missing")
        outcomes.append(observed + absent)
    compare(sources(), protocol["sources"])
    compare(control, freeze(godot, previous, verified)[2])
    compare(info["library"], digest(out/LIB))
    report = dict(protocol=protocol, repair=dict(patch=digest(PATCH), rules=rules),
                  worker=info, stress=sanitizers, reference=sha(reference), trials=trials,
                  mirrors=mirrors, interruptions=outcomes)
    return report


def check_prompts(out, tasks, rows):
    compare([t["id"] for t in tasks], [r["id"] for r in rows])
    # Board setup replaces fixture RNG with the same public sample as the preview.
    checks = run_search(out/"checks", [dict(t, ms=-1, position=r["public"]) for t, r in zip(tasks, rows)])
    for t, row, expected in zip(tasks, rows, checks):
        position = dict(t["position"], random_states=row["public"]["random_states"])
        check_play(dict(t, position=position), row, expected)
        require(complete(row["search"], 5) and row["elapsed_us"] <= LIMIT*1000, "Slow capture")
        side = position["current_turn"]
        other = "black" if side == "white" else "white"
        roles = t["id"].split("_")[1]
        callers = {"actor": [side], "defender": [other], "both": [other, side]}[roles]
        choices = row["played"]["choices"]
        compare([("promotion", side)] + [("raise_dead", owner) for owner in callers],
                [(v["kind"], v["owner"]) for v in choices])
    return sha(stable(rows))


def prompt_tasks():
    return [request(x["id"], x["position"], ms=LIMIT) for x in captures() if x["id"].endswith("rook_open")]


def lifecycle(rows):
    result = stable(rows)
    for batch_results in result:
        for r in batch_results:
            if r["id"] == "short.mortar119":
                # Wall-clock truncation can legitimately stop on a different ply.
                require(0 < r.pop("depth") < 5 and r["stop"] == "clock", "Missing short prefix")
    return result


def validate(report):
    prior = read(ARCHIVE)
    compare(prior["protocol"], report["protocol"])
    compare(prior["reference"], report["reference"])
    compare(prior["mirrors"], report["mirrors"])
    compare(lifecycle(prior["interruptions"]), lifecycle(report["interruptions"]))
    compare(prior["stress"], report["stress"])
    compare([t["decisions"] for t in prior["trials"]], [t["decisions"] for t in report["trials"]])
    compare(digest(PATCH), report["repair"]["patch"])
    compare(read(ROOT/"worker.json")["repair"], report["repair"])


def measure(godot, previous, verified, out):
    boards, _, control = freeze(godot, previous, verified)
    info = build_repair(verified, control["build"], out)
    checks = [stress(out, boards, mode) for mode in ("address,undefined", "thread")]
    report = exercise(godot, previous, verified, out, info, checks)
    tasks = prompt_tasks()
    rows, _ = run(godot, verified, out, "played", WORKER, list(map(play_request, tasks)))
    report["repair"]["prompts"] = check_prompts(out, tasks, rows)
    validate(report)
    save(out/"checks.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    for name in ("coverage", "verified", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--install", action="store_true", help="Update only the local opt-in preview after verification")
    args = parser.parse_args()
    path = args.out.resolve()
    measure(args.godot, args.coverage.resolve(), args.verified.resolve(), path)
    if args.install:
        install(path)

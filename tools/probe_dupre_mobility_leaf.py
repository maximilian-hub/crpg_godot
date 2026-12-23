"""Test symmetric mobility at the horizon on a separately frozen panel."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_mobility import ROOT, KINGS, exact
from dupre_mobility_leaf import build, holdout, ordered, replay, validate_moves
from dupre_native_coverage import notation
from dupre_native_exchange import search_chunks
from dupre_supplement import read, require, save, sha
from probe_dupre_mobility import assess, continuation, replies
from run_dupre_native_promotion import validate


def load_controls(control):
    groups = read(control/"groups.json")
    tables = read(control/"tables.json")
    locked = read(ROOT/"assessment.json")
    compare(locked["inputs"], sha(groups))
    compare(locked["searches"], sha(tables))
    return groups, tables


def report(groups, tables, base, candidate, picks, lines, tasks, results):
    failed = []
    panels = {}
    for name, boards in groups.items():
        if name == "guards":
            continue
        depths = (3, 4, 5) if name in ("holdout", "fresh", "children") else (5,)
        panels[name] = {str(d): assess(boards, groups_to_rows(boards), tables, picks, d,
                                      parent=name == "parents") for d in depths}
        for d in depths:
            if d == 5:
                continue
            t = panels[name][str(d)]["totals"]
            delta = t["new"]["gap"] - t["old"]["gap"]
            if delta > 0 or (name == "holdout" and delta == 0) or t["lost_hits"]:
                failed.append(name+"."+str(d))
    proofs = read(ROOT/"assessment.json")["proof"]
    guards = {}
    for key in groups["guards"]:
        move = notation(picks[key][5]["after"])
        guards[key] = move
        require(move in proofs[key]["safe"], "Failed proven defense " + key)
    answered = replies(tasks, results)
    defense = {k: continuation(groups[k], answered) for k in ("holdout", "fresh", *KINGS)}
    for name, r in defense.items():
        compare(panels[name]["5"]["totals"]["changed"], len(r["comparisons"]))
        if r["totals"]["terminal"]:
            failed.append(name+".review_terminal")
    actual = defense["holdout"]["totals"]
    if not actual["better"] or actual["worse"]:
        failed.append("holdout.defense")
    work = {name: dict(before=sum(base[k]["resolutions"] for k in boards),
                       after=sum(candidate[k]["resolutions"] for k in boards))
            for name, boards in groups.items()}
    return dict(advance=not failed, failed=failed, panels=panels, guards=guards, defense=defense,
                work=work, replay=lines, baseline=sha(base), candidate=sha(candidate), exact=sha(tables),
                tasks=sha(tasks), responses=sha(results))


def groups_to_rows(boards):
    return {k: dict(position=p) for k, p in boards.items()}


def grade(godot, out, worker, groups, tables, base, trial):
    picks = validate_moves(groups, base, trial, tables)
    lines, tasks = replay(godot, out/"checks", out, groups, base, trial)
    save(out/"pairs.json", tasks)
    print("Replayed", lines["positions"], "positions, comparing", len(tasks)//2, "pairs", flush=True)
    results = search_chunks(worker/"checks", tasks, 4)
    save(out/"replies.json", results)
    data = report(groups, tables, base, trial, picks, lines, tasks, results)
    save(out/"leaf_results.json", data)
    return data


def measure(godot, worker, control, out):
    validate(read(worker/"checks.json"))
    groups, tables = load_controls(control)
    groups["holdout"] = holdout(godot, out, groups)
    tables.update(zip(groups["holdout"], exact(worker/"checks", groups["holdout"])))
    trial = ordered(build(worker, out), groups)
    base = ordered(worker/"checks", groups)
    data = grade(godot, out, worker, groups, tables, base, trial)
    compare(read(ROOT/"leaf_results.json"), data)
    print("Leaf comparison reproduced", data["failed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    for name in ("worker", "control", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    path = args.out.resolve()
    require(path != Path.cwd() and Path.cwd() not in path.parents, "Use a fresh temporary directory")
    path.mkdir()
    measure(args.godot, args.worker.resolve(), args.control.resolve(), path)

"""Independent offline variant. Never load the experimental evaluator into the sandbox."""
import shutil
import subprocess

from check_dupre_native import compare
from dupre_mobility import ROOT, KINGS, ORACLE
from dupre_native_coverage import request
from dupre_native_depth import compile_checks
from dupre_native_exchange import search_chunks
from dupre_native_quarterly import Q
from dupre_supplement import read, digest, require, save, sha
from run_dupre_native_search import group


def build(worker, out):
    # Compile copies of the verified worker sources. Pin *every* translation
    # unit used by the check executable, including its standalone driver.
    src = out/"src"
    src.mkdir()
    old = worker/"src"/Q.parent
    for name, expected in read(ROOT/"native.json").items():
        compare(expected, digest(old/name), name)
        shutil.copyfile(old/name, src/name)
    subprocess.run(["patch","-f","-F","0","-p1","-i",(ROOT/"leaf.patch").resolve()],
                   cwd=src, check=True, timeout=20)
    exe, compiler = compile_checks(out, src)
    save(out/"compiler.json", compiler)
    return exe


def holdout(godot, out, groups):
    d = read(ROOT/"leaf.json")
    tasks = [dict(id=k, king=king, side="white" if k.endswith("_w") else "black",
                  seed=90210, opening=line, prepare=True)
             for king in KINGS for k, line in d[king].items()]
    rows = group(godot, out/"hold", tasks, ORACLE)
    compare(read(ROOT/"leaf_freeze.json"), dict(design=digest(ROOT/"leaf.json"), roots=sha(rows)))
    def layout(p):
        return sha([p["current_turn"], sorted((q["coordinate"], q["color"], q["type"]) for q in p["pieces"])])
    new = {layout(r["position"]) for r in rows}
    old = {layout(p) for boards in groups.values() for p in boards.values()}
    require(len(new) == 16 and new.isdisjoint(old), "Repeated layout")
    return {r["id"]: r["position"] for r in rows}


def ordered(exe, groups):
    result = {}
    for label, boards in groups.items():
        tasks = [request(k, p) for k, p in boards.items()]
        runs = search_chunks(exe, tasks, 4)
        result.update(zip(boards, runs))
        print(label, len(runs), sum(r["resolutions"] for r in runs), flush=True)
    return result


LINES = "res://tools/dupre_native/mobility/lines.gd"


def primary(score):
    """Remove only the positional part of a nonterminal leaf score."""
    require(score == int(score), "Fractional score")
    if abs(score) >= 900000:
        return int(score)
    require(abs(score) % 100 != 50, "Ambiguous primary score")
    return int(round(score / 100)) * 10


def validate_moves(groups, base, trial, tables):
    from dupre_native_coverage import complete, route_key
    from dupre_native_depth import compare_bounds
    picks = {}
    for boards in groups.values():
        for name in boards:
            original, candidate = base[name], trial[name]
            require(complete(original, 5) and complete(candidate, 5), "Incomplete search " + name)
            compare_bounds(original, tables[name])
            picks[name] = {}
            for d, (a, b, full) in enumerate(zip(original["iterations"], candidate["iterations"],
                                                 tables[name]["tables"]), 1):
                compare(int(a["score"]), primary(b["score"]), name)
                best = [route_key(r["action"]) for r in full if r["value"] == a["score"]]
                require(route_key(b["line"][0]) in best, "Lost original leader " + name)
                picks[name][d] = dict(before=a["line"][0], after=b["line"][0], leaders=len(best))
    return picks


def replay(godot, exe, out, groups, base, trial):
    from dupre_mobility import grants
    from run_dupre_native_settlement import native
    tasks = []
    for name, boards in groups.items():
        for k, position in boards.items():
            a, b = base[k]["line"], trial[k]["line"]
            tasks.append(dict(id=k, position=position, lines=dict(before=a, after=b),
                              pair=name in ("holdout", "fresh", *KINGS) and a[0] != b[0]))
    rows = group(godot, out/"lines", tasks+[dict(grants(), lines=dict(test=[]))], LINES)
    samples = [s for r in rows for s in r["samples"]]
    compare([s["counts"] for s in samples], native(exe, "mobility", [s["position"] for s in samples]))
    compare([15, 0], samples[-1]["counts"])
    follow = []
    for item, row in zip(tasks, rows):
        k = item["id"]
        compare({arm:int(result[k]["value"]) for arm, result in (("before",base),("after",trial))},
                {r["arm"]:r["value"] for r in row["scores"]}, k)
        if item["pair"]:
            for arm in ("before", "after"):
                follow.append(request(k+"."+arm, row["children"][arm]))
    return dict(positions=len(samples), native_counts=sha([s["counts"] for s in samples]),
                lines=sha(rows)), follow

"""Freeze Godot's public Wraith transitions and the prior native refusals offline."""
import argparse
from copy import deepcopy
from pathlib import Path
import subprocess

from check_dupre_native import compare
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_rules_archive import BRIDGE, CODEC, CORE, PATCH
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith import PACKED, ROOT, check_live, check_rules, fixtures, inventory
from probe_dupre_native_desktop import rules
from run_dupre_native_search import group

ARCHIVE = ROOT/"checks.json"
MIXED = ROOT.parent/"mixed/checks.json"


def sources():
    paths = [Path(CORE), Path(BRIDGE), Path(CODEC), PATCH, MIXED,
             Path("scripts/core/pure/wraith_core_rules.gd"),
             ROOT/"oracle.gd", ROOT/"promotion.gd", ROOT.parent/"coverage/inventory.gd",
             ROOT.parent/"coverage/checks.json", ROOT.parent/"slime/oracle.gd", ROOT.parent/"rules.gd"]
    paths += [Path("tools")/p for p in ("dupre_wraith.py", "run_dupre_wraith.py", "dupre_native_controls.py",
              "dupre_native_slime.py", "dupre_challenger.gd", "dupre_supplement.gd", "dupre_rules_archive.py")]
    return {str(p): digest(p) for p in paths}


def prior(mixed, boards):
    archive = read(MIXED)
    result = read(mixed/"checks.json")
    compare(dict(archive, think_us=result["think_us"]), result)
    compare(archive["build"]["compiler"]["binary"], digest(mixed/"checks"))
    tasks = [request(name, boards[name]["position"], d) for name in PACKED for d in (1, 5)]
    answers = run_search(mixed/"checks", tasks)
    compare([dict(status="unsupported")]*6, answers)
    return {f"{t['id']}.{t['depth']}": a["status"] for t, a in zip(tasks, answers)}


def changed_seed(rows):
    changed = deepcopy(rows)
    for row in changed:
        streams = row["position"]["random_states"]
        for key in streams:
            streams[key] = "43" if streams[key] == "42" else "42"
    return changed


def check_seed(results, repeated):
    # Only the stream fields may differ. Compare events, options, every reply,
    # entity order and all hidden settlement fields as well as the visible board.
    from dupre_wraith import walk
    for first, second in zip(results, repeated):
        streams = first["initial"]["position"]["random_states"]
        altered = second["initial"]["position"]["random_states"]
        require(all(streams[k] != altered[k] for k in streams), "No seed change")
        for state in [second["initial"], *(t["state"] for t in walk(second["roots"]))]:
            compare(altered, state["position"]["random_states"])
            state["position"]["random_states"] = streams
        compare(sha(first), sha(second), first["id"]+" seed dependence")


def run(godot, coverage, mixed, out):
    out.mkdir()
    files = sources()
    boards = inventory(coverage)
    batch = fixtures(boards)
    baseline = prior(mixed, boards)
    public = group(godot, out/"public", [dict(id=k, position=boards[k]["position"]) for k in PACKED],
                   "res://"+str(ROOT.parent/"coverage/inventory.gd"))
    compare([boards[k] for k in PACKED], public)
    print("Public roots and six previous refusals reproduced", flush=True)
    script = "res://"+str(ROOT/"oracle.gd")
    results = group(godot, out/"oracle", batch, script)
    report = check_rules(results, boards)
    check_seed(results, group(godot, out/"seeds", changed_seed(batch), script))
    print(len(report), "boards,", sum(r["steps"] for r in report.values()), "transitions", flush=True)
    dest = out/"live.json"
    proc = subprocess.run([godot, "--headless", "--path", ".", "--log-file", out/"live.log",
                           "--script", "res://"+str(ROOT/"promotion.gd"), "--", dest],
                          capture_output=True, text=True, timeout=90)
    require(not proc.returncode and "SCRIPT ERROR" not in proc.stdout+proc.stderr, (proc.stdout+proc.stderr)[-500:])
    live = read(dest)
    check_live(live)
    compare(files, sources())
    data = dict(sources=files, rules=rules(), godot=subprocess.check_output([godot,"--version"],text=True).strip(),
                unsupported=baseline, public=sha(public), fixtures=sha(batch), controls=sha(batch[6:]),
                boards=report, live=live)
    save(out/"checks.json", data)
    if ARCHIVE.exists(): compare(read(ARCHIVE), data)
    print("Promotion and reload passed in both colors")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    for field in ("coverage", "mixed", "out"):
        parser.add_argument("--"+field, type=Path, required=True)
    args = parser.parse_args()
    run(args.godot, args.coverage, args.mixed, args.out.resolve())

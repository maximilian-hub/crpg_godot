"""Reproduce the reserve responses and verify the repaired worker on the same public turns."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_engine_passes import ROOT, controls
from dupre_engine_play import INSTALLED, TARGETS, check_games, play, stage, tasks
from run_dupre_wraith_horizon import replay
from dupre_supplement import digest, read, require, save

ARCHIVE = ROOT/"play.json"


def panel(name):
    found = {r["id"]:r["position"] for r in controls()}
    if name==INSTALLED: return {k:p for k,p in found.items() if k.startswith("boundary.")}
    return found


def jobs(name,build):
    boards = panel(name)
    return tasks(boards,build,responses=[k for k in boards if k.startswith("boundary.")])


def measure(godot,engine,baseline,out):
    builds = stage(godot,out,engine,tuple(TARGETS),baseline)
    for name,build in builds.items():
        play(godot,out,"passes",name,jobs(name,build))


def grade(godot,engine,out):
    builds = read(out/"builds.json")
    lines,results = {},{}
    for name,build in builds.items():
        tests = jobs(name,build)
        entry = check_games(out,"passes",name,tests,engine,lines)
        rows = entry["rows"]
        if name==INSTALLED:
            compare(["unsupported"]*4,[r["reason"] for r in rows])
        else:
            require(all(r["player"]=="worker" and r["commit_us"]<=7000000 for r in rows),
                    "Unexpected failure "+name)
            for side in ("white","black"):
                first,second = [r for r in rows if r["case"]=="boundary."+side]
                compare([0,1],[first["index"],second["index"]])
                before = [r for r in results[INSTALLED]["rows"] if r["case"]==first["case"]]
                for old,new in zip(before,(first,second)):
                    for field in ("index","move","actor","settled","choices"):
                        compare(old[field],new[field],side+"."+field)
                require(first["depth"]>=2 and second["choices"] and second["choices"][0]["kind"]=="split",side)
        results[name] = entry
    report = dict(builds=builds,results=results,replay=replay(godot,out,list(lines.values())),
                  script=digest(Path(__file__)),harness=digest(Path("tools/dupre_engine_play.py")))
    save(out/"play.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","baseline","out"): parser.add_argument("--"+k,required=True,type=Path)
    parser.add_argument("--grade",action="store_true")
    args = parser.parse_args()
    godot,engine,baseline,out = (p.resolve() for p in (args.godot,args.engine,args.baseline,args.out))
    if not args.grade: measure(godot,engine,baseline,out)
    print(grade(godot,engine,out)["replay"])

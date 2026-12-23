"""Measure the old immediate-win filter against complete Godot primary results."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_pursuit import ROOT
from dupre_wraith_targets import fingerprint
from run_dupre_native_generator import compile_driver
from run_dupre_native_settlement import native

DRIVER = ROOT/"frontier.cpp"
ARCHIVE = ROOT/"frontier.json"


def grade(row, observed):
    steps = row["roots"]
    compare([s["command"]["action"] for s in steps],observed["legal"],row["id"])
    order, screen = observed["order"],observed["screen"]
    compare(list(range(len(steps))),sorted(order))
    actor = row["initial"]["position"]["current_turn"]
    # The existing frontier only recognizes a win after a completed primary.
    # Keep prompts outside the count even if a particular answer could win.
    wins = [i for i,t in enumerate(steps) if t["status"]=="completed" and
            t["state"]["position"]["battle"]["result"]==actor]
    if not wins: return None
    first = steps[order[0]]
    return dict(actions=len(order),wins=wins,screen=screen,found=[i for i in wins if i in screen],
                first=order[0],replaced=any(e["data"].get("reason")=="replaced" for e in first["events"]))


def probe(out):
    checks = read(out/"checks.json")
    src = out/"src/tools/dupre_native"
    compare(checks["build"]["source"],fingerprint(src))
    cases = []
    for panel, folder in (("reference","oracle"),("extended","extended")):
        rows = read(out/folder/"grade.out")
        compare(checks[panel]["transcripts"],sha(rows))
        cases.extend(rows)
    files = [src/name for name in ("moves.cpp","codec.cpp","judgment.cpp")]
    exe, compiler = compile_driver(out,False,sources=["-I",src,*files,DRIVER],name="frontier")
    public = [r["initial"]["position"] for r in cases]
    results = native(exe,"screen",public)
    wins = {}
    for row, observed in zip(cases,results):
        report = grade(row,observed)
        if report: wins[row["id"]] = report
    require(wins,"No immediate wins")
    data = dict(source=checks["build"]["source"],driver=digest(DRIVER),compiler=compiler,
                grader=digest(Path(__file__)),boards=len(cases),inputs=sha(public),predictions=sha(results),
                wins=wins,actions=sum(len(r["legal"]) for r in results))
    save(out/"frontier.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    return wins


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,required=True,help="Completed temporary pursuit build")
    folder = parser.parse_args().build.resolve()
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use an offline build folder")
    for name, item in probe(folder).items():
        print(name,len(item["found"]),"of",len(item["wins"]),"wins detected")

"""Check all changed emergency selections, even outside the eight known dangers."""
import argparse
from pathlib import Path
import shutil

from check_dupre_emergency import ARCHIVE as FIRST, controller
from check_dupre_native import compare
from check_dupre_reserve import ROOT, ORACLE, index, panel
from dupre_deeper_timed import prior
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation
from dupre_supplement import digest, read, require, save, sha
from time_dupre_reserve import NAME, prepare, trials

ARCHIVE = ROOT/"extended.json"
COMPARE = ROOT/"compare.gd"


def adjacent(p):
    own,rival = sorted([u for u in p["pieces"] if u["type"].endswith("_king")],
                       key=lambda u:u["color"]!=p["current_turn"])
    return rival["type"]=="minotaur_king" and max(abs(a-b) for a,b in
                       zip(own["coordinate"],rival["coordinate"]))<=1


def check(godot,rules,engine,out):
    opts = prepare(godot,out,engine)
    folder = out/NAME
    shutil.copyfile(folder/"ordered/ticket.gd",folder/"previous.gd")
    compare(read(FIRST)["build"],controller(folder,opts))
    script = folder/"compare.gd"
    prior.substitute(COMPARE,script,[(f'"{s}.gd"',f'"{folder}/{s}.gd"') for s in ("player","previous")])
    boards = {}
    for _,(positions,rows) in panel(rules).items():
        for p,t in zip(positions,rows):
            if adjacent(p): boards[t["id"]] = p
    compare(73,len(boards))
    jobs = dict(trials(boards,opts))["expire"]
    replies = group(godot,out/"model",jobs,str(script),"play")
    compare([t["id"] for t in jobs],[r["id"] for r in replies])
    changed = {k:r for k,r in zip(boards,replies) if r["before"]!=r["after"]}
    tests = [dict(id=k,position=boards[k]) for k in changed]
    oracle = group(godot,out/"responses",tests,resource(ORACLE))
    report = dict(before=digest(FIRST),script=digest(Path(__file__)),observer=digest(COMPARE),
                  previous=opts["ticket"],inputs=sha(boards),reviewed=len(boards),different=len(changed),
                  choices=sha(replies),truth=sha(oracle),replies=sum(r["replies"] for r in oracle),
                  prompts=sum(r["choices"] for r in oracle),cases={},saved=[],lost=[],lost_win=[])
    for t in oracle:
        k = t["id"]
        actor = boards[k]["current_turn"]
        result = {}
        for name in ("before","after"):
            move = changed[k][name].copy()
            move.pop("piece_type")
            row = t["actions"][index([x["action"] for x in t["actions"]],move)]
            result[name] = dict(move=notation(move),winner=row["winner"],held=row["survives"])
        report["cases"][k] = result
        a,b = result.values()
        if a["winner"]==actor and b["winner"]!=actor: report["lost_win"].append(k)
        if a["held"]!=b["held"]: report["lost" if a["held"] else "saved"].append(k)
    save(out/"extended.json",report)
    require(not report["lost_win"] and not report["lost"],"Review losses")
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","rules","engine","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys))
    for k in ("reviewed","different","replies","saved","lost","lost_win"):print(k,result[k])

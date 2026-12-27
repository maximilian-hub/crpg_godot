"""Check collisions, dormant last moves and the real en passant rule after abilities."""
import argparse
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import build
from build_dupre_reuse import ROOT,trials
from check_dupre_native import compare
from check_dupre_table import ROOT as PRIOR
from dupre_engine_cases import ORACLE,all_actions
from dupre_grants import name
from dupre_native_controls import position,unit
from dupre_supplement import digest,require,save,sha
from run_dupre_native_generator import compile_driver
from run_dupre_wraith_pursuit import replay
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"history.json"
CHECK = ROOT/"history.cpp"
COLLISIONS = PRIOR/"collisions.cpp"


def chess():
    for side,rival,r in (("white","black",3),("black","white",4)):
        y = 7 if side=="white" else 0
        start = 1 if side=="white" else 6
        pieces = [unit("cannon_king",side,y,4),unit("cannon_king",rival,7-y,4),
                  unit("pawn",side,r,3,has_moved=True),unit("pawn",rival,r,4,has_moved=True)]
        for tag,old in (("double",start),("single",(start+r)//2),("empty",None)):
            h = None if old is None else {"piece_type":"pawn","piece_color":rival,"to":[r,4],"from":[old,4]}
            p = position(side,sorted(pieces,key=lambda v:v["coordinate"]),history=h)
            shots = ["@e1c4","@e8b4"][::1 if side=="white" else -1]
            if tag=="double": shots.append("d5e6" if side=="white" else "d4e3")
            yield dict(id=side+"/"+tag,position=p,lines=dict(abilities=shots))


def game(godot,out,src):
    inputs = list(chess())
    (out/"rules").mkdir()
    rows = integers(all_actions(godot,out/"rules",inputs))
    for r in rows:
        steps = r["lines"]["abilities"]
        white = r["id"].startswith("white")
        active = r["id"].endswith("double")
        move = "d5e6" if white else "d4e3"
        compare(2+int(active),len(steps))
        for state in (r["initial"],steps[1]["state"]):
            compare(r["initial"]["last_move"],state["last_move"])
            compare(int(active),sum(name(a)==move for a in state["legal"]))
        if active:
            compare(3,len(steps[-1]["state"]["position"]["pieces"]))
            compare(move,name(steps[-1]["command"]["action"]))
    results = []
    for guard in (False,True):
        folder = out/("sanitized" if guard else "optimized")
        build(folder,src,drivers=("replay",),sanitize=guard)
        results.append(replay(folder/"replay",rows))
    compare(*results)
    return results[0]


def boundaries(src,out):
    reports = {}
    for i,unit in enumerate((CHECK,COLLISIONS)):
        code = ["-I",src,unit]
        if unit==CHECK: code.append(src/"moves.cpp")
        exe,info = compile_driver(out,True,sources=code,name="check"+str(i))
        proc = subprocess.run([exe],capture_output=True,text=True,timeout=60)
        require(not proc.returncode and not proc.stderr,proc.stderr[-1400:])
        reports[unit.name] = dict(source=digest(unit),test=json.loads(proc.stdout),
                                   compiler=info["compiler"],flags=info["flags"])
    return reports


def audit(godot,book,builds,out):
    stamp = trials(book,builds)
    src = builds/"passage"/"src"
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        checks = boundaries(src,folder)
        game_result = game(godot,folder,src)
    report = dict(source=stamp["arms"]["passage"]["source"],driver=digest(Path(__file__)),
                  oracle=digest(ORACLE),positions=sha(list(chess())),transcripts=game_result,checks=checks)
    save(out/ARCHIVE.name,report)
    print([check["test"] for check in checks.values()],game_result)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","builds","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

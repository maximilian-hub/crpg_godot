"""Bound outcomes of the changed Classic trades without relying on either player's estimates."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess

from check_dupre_entry_search import ARCHIVE as TEST, ROOT
from check_dupre_endings import back, value
from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from solve_dupre_endings import FLAGS, INVALID, STRIP, table, verified

PLAN = ROOT/"trade-proof.json"
ARCHIVE = ROOT/"trades-checked.json"
DRIVER = ROOT/"trade-proof.cpp"
KINDS = ("bishop","knight","pawn","rook")


def key(p,side):
    compare(4,len(p["pieces"]))
    slots = {}
    for piece in p["pieces"]:
        require(piece["has_moved"] and not piece["stunned"] and not piece["granted_movement_types"],
                "Unexpected rights or effects")
        compare([1,1,1],[piece[k] for k in ("current_hp","max_hp","attack_power")])
        own = piece["color"]==side
        num = (0 if piece["type"]=="classic_king" else 2)+int(not own)
        r,c = piece["coordinate"]
        slots[num] = (r if side=="white" else 7-r)*8+c,piece["type"]
    (a,_),(b,_),(x,kind),(y,enemy) = [slots[i] for i in range(4)]
    require(kind in KINDS and enemy==("bishop" if kind=="rook" else "pawn"),"Outside graph")
    if kind=="rook":
        points = [a,b,x,y]
        if y//8>=4: points = [q^56 for q in points]
        if y%8>=4: points = [q^7 for q in points]
        if points[-1]//8 < points[-1]%8: points = [q%8*8+q//8 for q in points]
        a,b,x,y = points
        band = [(r,c) for r in range(4) for c in range(r+1)].index(divmod(y,8))*64+x
    elif kind=="pawn":
        band = range(12,53,8).index(y)*6+range(12,53,8).index(x)
    else:
        band = range(28,53,8).index(y)*64+x
    return kind,band*STRIP+(a*64+b)*2+int(side!=p["current_turn"])


def inspect(cells,games,model,position,side):
    require(side!=position["current_turn"],"Unexpected retained turn")
    if model["distance"] is not None:
        d = back(value(cells,position))
        compare(d,model["distance"])
        pair = [(d>0)-(d<0)]*2
        record = dict(distance=d)
    else:
        kind,k = key(position,side)
        t = games[kind]
        pair = [-t[k],-t[len(t)//2+k]]
        require(-1<=pair[0]<=pair[1]<=1,"Unproven ordering")
        record = dict(kind=kind,key=k)
    return dict(record,move=model["move"],bounds=pair)


def grade(cells,games,study,positions):
    records = {}
    for k,case in study["cases"].items():
        a,b = [case["players"][role] for role in ("previous","trial")]
        if a["move"]==b["move"]: continue
        x,y = [inspect(cells,games,r,positions[r["board"]],k.split("/")[0]) for r in (a,b)]
        l,h = x["bounds"]
        v,w = y["bounds"]
        if v>h: result = "improved"
        elif w<l: result = "worse"
        elif l==v==h==w:
            if v==1 and "distance" in x and "distance" in y and y["distance"]<x["distance"]:
                result = "faster"
            else: result = ("win","hold","loss")[1-v]
        else: result = "open"
        records[k] = dict(previous=x,trial=y,result=result)
    compare(study["summary"]["changed"],len(records))
    return records,Counter(row["result"] for row in records.values())


def audit(book,source,controls,out):
    base = verified(book,source)
    study = read(TEST)
    compare(study,read(controls/TEST.name))
    positions = read(controls/"positions.json")
    compare(study["positions"],sha(positions))
    cells = table(source/"classic.bin")
    out.mkdir(exist_ok=True)
    src,exe = book/"src",out/"trades"
    cxx = os.environ.get("CXX","clang++")
    subprocess.run([cxx,*FLAGS,"-I",src,DRIVER,src/"moves.cpp",src/"resolve.cpp","-o",exe],
                   check=True,timeout=120)
    inputs = dict(plan=digest(PLAN),study=digest(TEST),source=base["build"]["source"],
                  table=base["table"]["values"],driver=digest(DRIVER),script=digest(Path(__file__)),
                  compiler=subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],flags=FLAGS)
    graphs,games = {},{}
    for i,kind in enumerate(KINDS):
        print("Solving",kind,flush=True)
        dest = out/(kind+".bin")
        proof = subprocess.check_output([exe,source/"classic.bin",str(i),dest],text=True,timeout=1800)
        counts = dict(zip("states edges terminals captures promotions unknown".split(),map(int,proof.split())))
        compare(6,len(counts))
        view = games[kind] = memoryview(dest.read_bytes()).cast("b")
        size = STRIP*(36 if kind=="pawn" else 640 if kind=="rook" else 256)
        compare(size*2,len(view))
        expected = 2*62*61*(30 if kind=="pawn" else 63*(10 if kind=="rook" else 4))
        compare(expected,counts["states"])
        compare(expected,size-view[:size].tobytes().count(bytes([INVALID%256])))
        if kind=="rook": compare([0,0],[counts["promotions"],counts["unknown"]])
        graphs[kind] = dict(counts,binary=digest(dest))
        print(kind,counts,flush=True)
    before,initial = grade(cells,games,study,positions)
    dest = out/"bishop-strong.bin"
    proof = subprocess.check_output([exe,source/"classic.bin","0",dest,out/"rook.bin"],text=True,timeout=1800)
    counts = dict(zip("states edges terminals captures promotions unknown".split(),map(int,proof.split())))
    for field in ("states","edges","terminals","captures","promotions"):
        compare(graphs["bishop"][field],counts[field])
    graphs["refined"] = dict(counts,binary=digest(dest))
    prior,refined = games["bishop"],memoryview(dest.read_bytes()).cast("b")
    compare(len(prior),len(refined))
    size = len(prior)//2
    for k in range(size):
        if prior[k]==INVALID:
            compare([INVALID,INVALID],[refined[k],refined[k+size]])
            continue
        turn = -1 if k%2 else 1
        require(prior[k]*turn<=refined[k]*turn<=refined[k+size]*turn<=prior[k+size]*turn,
                "Promotion refinement invalidated a result")
    games["bishop"] = refined
    cases,summary = grade(cells,games,study,positions)
    save(out/ARCHIVE.name,dict(inputs=inputs,graphs=graphs,before=before,initial=initial,cases=cases,summary=summary))
    print(summary,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("book","source","controls","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

"""Compare larger search limits on the packed panel and on composed endings."""
import argparse
from copy import deepcopy
from pathlib import Path

from build_dupre_book import players
from build_dupre_horizon import MAX, PLAN, ROOT, layout
from check_dupre_horizon import ARCHIVE, equal
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_deeper_timed import PACKED
from dupre_engine_baseline import verified
from dupre_native_controls import position, unit
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha

SAMPLE = ROOT/"sample.json"
UNSUPPORTED = ("giant22","debate33","queen20")
ARMS = {"current":7,"extended":MAX}


def endings():
    # Coordinates are given from White's view. Start both colors in
    # corresponding roles and keep the reversal within the same motif.
    compositions = {
        "passers":("Kd4","Pa2","kf6","ph7"),
        "block":("Kc4","Pe5","kg6","pe6"),
        "rook":("Kb3","Rh1","kf6"),
        "majority":("Kc3","Pa4","Pb4","kd6","pb5","pc5")}
    for label,men in compositions.items():
        for side in ("white","black"):
            group = []
            for kind,col,rank in men:
                row = 8-int(rank)
                if side=="black": row = 7-row
                color = ("white","black")[kind.islower() != (side=="black")]
                name = {"p":"pawn","r":"rook","k":"classic_king"}[kind.lower()]
                group.append(unit(name,color,row,ord(col)-97,
                              has_moved=name!="pawn" or row!=(6 if color=="white" else 1)))
            yield label+"."+side,position(side,sorted(group,key=lambda v:v["coordinate"]))


def panel(baseline):
    verified(baseline)
    boards = read(baseline/"boards.json")
    supported = {k:boards[k] for k in (*PACKED,"charge48","win44")}
    pursuit = {}
    for side in ("white","black"):
        for n in (6,8):
            k = f"{n}.{side}.queen"
            pursuit[k] = boards[k]
        for variation in ("later","farther"):
            p = deepcopy(boards[k])
            shot, = p["autonomous_entities"]
            if variation=="later": shot["custom"]["next_move_turn"] += 1
            else: shot["coordinate"][0] += -1 if side=="white" else 1
            pursuit[variation+"."+side] = p
    return dict(packed=supported,pursuit=pursuit,endings=dict(endings()),
                unsupported={k:boards[k] for k in UNSUPPORTED})


def questions(cases,cap):
    work = read(SAMPLE)["budget"]
    compare(read(PLAN)["hard_work"],work)
    return {k:request(k,p,cap,work=work) for group in cases.values() for k,p in group.items()}


def same_prefix(a,b):
    # Until the ceiling is reached, even counters and root bounds should
    # agree. Longer searches may try a verification after completing seven.
    if a["status"]=="unsupported" or a.get("depth",-1)<7:
        equal(a,b)
        return
    compare(a["iterations"],b["iterations"][:7])
    compare(a["tables"],b["tables"][:7])


def collect(baseline,book,trial,out):
    data = layout(trial,book)
    compare(read(ARCHIVE)["build"],data)
    cases = panel(baseline)
    sets = {k:questions(cases,d) for k,d in ARMS.items()}
    compare([24,8,8,3],list(map(len,cases.values())))
    compare(43,len(sets["current"]))
    out.mkdir(exist_ok=True)
    header = dict(build=sha(data),study=digest(SAMPLE),inputs=sha(sets),bounds=digest(ARCHIVE),script=digest(Path(__file__)))
    if (out/"begin.json").exists(): compare(header,read(out/"begin.json"))
    else: save(out/"begin.json",header)
    executables = dict(current=players(book)[0],extended=trial/"engine")
    results = {}
    for key in sets["current"]:
        rows = {}
        for label,engine in executables.items():
            r, = run(engine,[sets[label][key]])
            rows[label] = r
            compare(key in UNSUPPORTED,r["status"]=="unsupported",key)
        same_prefix(rows["current"],rows["extended"])
        results[key] = rows
    signature = dict(header=header,results=sha(results))
    if (out/"complete.json").exists(): compare(signature,read(out/"complete.json"))
    else: save(out/"complete.json",signature)
    return signature,cases,results


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("baseline","book","trial","out")
    for name in paths: parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    print(collect(*(getattr(args,k).resolve() for k in paths))[0])

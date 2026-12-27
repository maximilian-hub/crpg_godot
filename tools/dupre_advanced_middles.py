"""Sample both sides of every historical Openings match using only actor and move number."""
import argparse
import base64
from collections import Counter
import json
from pathlib import Path
import zlib

from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as MATCHES
from dupre_advanced import ROOT
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import PLAN as PAIRS,restore,schedule

PLAN = ROOT/"middles-plan.json"
ARCHIVE = ROOT/"middles.json"


def plan():
    spec = read(PLAN)
    compare([[24,40],3,6],[spec[k] for k in ("after","rounds","batch")])
    return spec


def pick(turns,side,after):
    return next(i for i,t in enumerate(turns) if i>=after and t["played"]["color"]==side)


def extract(out):
    source = read(MATCHES)["series"]["games"]
    cases = {}
    spec = plan()
    for k,w,b,advised in schedule(read(PAIRS)):
        job, = read(out/k/"in.json")
        record,turns = restore(out,k,job)
        compare(source[k],record)
        second = "black" if advised=="white" else "white"
        compare([True,False],[job[advised],job[second]])
        for side,after in zip((advised,second),spec["after"]):
            i = pick(turns,side,after)
            p = turns[i-1]["settled"]
            compare(dict(p,random_states=turns[i]["public"]["random_states"]),turns[i]["public"])
            compare([False,side],[p["battle"]["over"],p["current_turn"]])
            cases[k+"."+side] = dict(position=p,index=i+1,after=after,actor=side,king=w if side=="white" else b)
    return cases


def freeze(source,out):
    require(not out.exists(),"Use a fresh destination")
    cases = extract(source)
    raw = json.dumps(cases,separators=(",",":")).encode()
    save(out,dict(plan=digest(PLAN),evidence=digest(MATCHES),method=digest(Path(__file__)),positions=sha(cases),
                  zlib=base64.b64encode(zlib.compress(raw,9)).decode()))
    compare(cases,load(out))
    print("Actor",Counter(t["king"] for t in cases.values()),"actions",Counter(t["index"] for t in cases.values()))
    print("Pieces",Counter(len(t["position"]["pieces"]) for t in cases.values()),"states",
          len({sha(dict(t["position"],random_states={})) for t in cases.values()}))


def load(path=ARCHIVE):
    data = read(path)
    compare([digest(PLAN),digest(MATCHES),digest(Path(__file__))],[data[f] for f in ("plan","evidence","method")])
    cases = json.loads(zlib.decompress(base64.b64decode(data["zlib"],validate=True)))
    compare([48,data["positions"]],[len(cases),sha(cases)])
    for k,w,b,advised in schedule(read(PAIRS)):
        for side in ("white","black"):
            v = cases[k+"."+side]
            compare([side,side,w if side=="white" else b,24 if side==advised else 40],
                    [v["actor"],v["position"]["current_turn"],v["king"],v["after"]])
            require(v["index"]>v["after"],"Early decision")
    return cases


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("source","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    freeze(args.source.resolve(),args.out.resolve())

"""Seal prior opportunities to vary a repeated action, including the exact clock cuts."""
import argparse
import base64
import json
from pathlib import Path
import zlib

from check_dupre_late_memory import ARCHIVE as LATE, requests
from check_dupre_native import compare
from dupre_advanced import ROOT
from dupre_loops import hinted, signature
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"visits.json"
PAWN = "quarterly_initiative-minotaur-white/94"


def check(panels):
    data = read(LATE)
    compare(["original","live"],list(panels))
    seen = set()
    pairs = {}
    for source,rows in panels.items():
        compare(data["panels"][source]["tests"],{k:b["id"] for k,(q,b) in rows.items()})
        for k,(q,b) in rows.items():
            old = data["cases"][b["id"]]
            compare([old["inputs"],old["position"]],[sha([q,b]),signature(q["position"])])
            compare(b,hinted(q,b["tried"]))
            compare([7,1500000],[q["depth"],q["target"]])
            require("opening" not in q and q["ms"]==-1 and q["witness"],"Incorrect lab controls")
            compare([q,b],pairs.setdefault(b["id"],[q,b]))
            seen.add(old["position"])
    compare([310,32,334],[*(len(x) for x in panels.values()),len(pairs)])
    for rows in panels.values(): compare("e3e2",data["cases"][rows[PAWN][1]["id"]]["players"]["experiment"]["move"])
    return dict(states=len(seen),inputs=len(pairs),evidence=digest(LATE),keys=sha(panels))


def load(path=ARCHIVE):
    pack = read(path)
    panels = json.loads(zlib.decompress(base64.b64decode(pack["zlib"],validate=True)))
    compare(pack["header"],check(panels))
    return panels


def freeze(book,direct,source,played,out):
    panels = requests(book,direct,source,played)
    raw = json.dumps(panels,separators=(",",":")).encode()
    header = check(panels)
    save(out,dict(header=header,zlib=base64.b64encode(zlib.compress(raw,9)).decode()))
    compare(sha(panels),sha(load(out)))
    print(header,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("book","direct","source","played","out")
    for name in names: parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    freeze(*(getattr(args,n).resolve() for n in names))

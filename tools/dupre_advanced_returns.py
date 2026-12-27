"""Freeze the original stalls, the promotion opportunity and two active Wraith chases."""
import argparse
import base64
import json
from pathlib import Path
import zlib

from check_dupre_conversion import GAME
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as MATCHES, comparable
from dupre_advanced import ROOT
from dupre_grants import name
from dupre_loops import command, signature
from dupre_restarts import deferred, owned
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import restore

ARCHIVE = ROOT/"returns.json"
PROOF = ROOT.parent/"loops/branch-checked.json"


def extract(source):
    evidence = read(MATCHES)
    starts = {}
    for k,match in evidence["matches"].items():
        loop = match["repeated"]
        if not loop and not k.startswith("wraith-wraith-"): continue
        job, = read(source/k/"in.json")
        record,turns = restore(source,k,job)
        compare(evidence["series"]["games"][k],record)
        prefix = "loop." if loop else "wraith."
        if loop:
            compare(True,loop["at_end"])
            index = loop["start"]-1
            later = index+loop["period"]
            # Compare actual positions with their original streams. The AI
            # receives a new public sample at each step.
            compare(comparable(turns[index-1]["settled"]),comparable(turns[later-1]["settled"]))
            compare(signature(turns[index]["public"]),signature(turns[later]["public"]))
        else:
            index = next(i for i,t in enumerate(turns) if deferred("dismiss",t["public"],t["played"]))
        p = turns[index-1]["settled"]
        compare(dict(p,random_states=turns[index]["public"]["random_states"]),turns[index]["public"])
        starts[prefix+k] = dict(n=index+1,position=p)
        if k==GAME:
            compare([85,8], [loop["start"], loop["period"]])
            q,r = turns[85],turns[93]
            compare(signature(q["public"]),signature(r["public"]))
            compare(["d3e4","d3e4"],[name(t["selected"]) for t in (q,r)])
            starts["pawn94"] = dict(n=94,position=turns[92]["settled"],tried=[command(q["played"])])
    compare(9,len(starts))
    return starts


def freeze(source,out):
    positions = extract(source)
    raw = json.dumps(positions,separators=(",",":")).encode()
    save(out,dict(evidence=digest(MATCHES),proof=digest(PROOF),positions=sha(positions),
                  zlib=base64.b64encode(zlib.compress(raw,9)).decode()))
    compare(positions,load(out))


def load(path=ARCHIVE):
    archive = read(path)
    compare([digest(MATCHES),digest(PROOF),"won"],
            [archive["evidence"],archive["proof"],read(PROOF)["status"]])
    cases = json.loads(zlib.decompress(base64.b64decode(archive["zlib"],validate=True)))
    compare([9,archive["positions"]],[len(cases),sha(cases)])
    compare([85,94],[cases["loop."+GAME]["n"],cases["pawn94"]["n"]])
    for k,v in cases.items():
        if k.startswith("wraith."): compare(2,len(owned(v["position"])))
        else: require(signature(v["position"]),"Unexpected active effect")
    return cases


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    freeze(args.source,args.out)

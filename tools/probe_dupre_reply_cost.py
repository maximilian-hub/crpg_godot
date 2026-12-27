"""Measure the work of reusing one reply at different distances from the frontier."""
import argparse
import os
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, compile_checks, load
from dupre_deeper_order import LIMIT, check_build, equal, notation, source
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_order import ARCHIVE as WORK

ROOT = DEPTH/"tactics"
ARCHIVE = ROOT/"layers.json"
CASES = ("wraith42","cannon34","grant27","slime27","bones24","wraith43","mortar119",
         "italian","gambit","fork14","cannon158","quarterly100")


def arms():
    for name in CASES:
        for depth in ((6,0,1,2,3,4,5) if name=="wraith42" else (0,1,3)):
            yield name,depth


def probe(exe,name,board,depth,base):
    previous = os.environ.get("DUPRE_LAYERS")
    try:
        os.environ["DUPRE_LAYERS"] = str(depth)
        r, = run_search(exe,[request(name,board,7,LIMIT)])
    finally:
        if previous is None: os.environ.pop("DUPRE_LAYERS")
        else: os.environ["DUPRE_LAYERS"] = previous
    equal(base,r,name,7)
    trace = r.pop("trace")
    if depth==6: compare(base,r)
    counts = [r["resolutions"],r["sibling"]["early_cuts"],r["sibling"]["ranked"]]
    peak = sorted([(v,notation(t["action"])) for v,t in zip(trace["roots"],r["root_rows"])],reverse=True)
    return dict(counts=counts,trace=trace,peaks=peak,scores=[it["score"] for it in r["iterations"]])


def analyze(folder):
    sources = {str(p):digest(p) for p in (WORK,ROOT/"layers.patch",Path("tools/probe_dupre_reply_cost.py"))}
    data = dict(sources=sources,search=digest(folder/"checks"),observed={})
    for name,n in arms():
        parts = data["observed"].setdefault(name,{})
        item = read(folder/(name+"_"+str(n)+".json"))
        t = item["trace"]
        work,hints,ranked = item["counts"]
        compare([hints,ranked],[sum(t["cuts"]),sum(t["ranked"])])
        for i in range(1,8):
            require(0<=t["cuts"][i]<=t["hits"][i]<=t["tries"][i],"Inconsistent hint counts")
            require(i<=n or t["tries"][i]==0,"Unexpected hint")
            require(t["cut_work"][i]+t["fail_work"][i]<=work,"Work overlap at one depth")
        parts[str(n)] = dict(resolutions=work,hints=hints,ranked=ranked,peak=item["peaks"][0],
                             trace=sha(item))
        if name=="wraith42": parts[str(n)]["layers"] = {k:v[1:7] for k,v in t.items() if k!="roots"}
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    save(folder/"layers.json",data)
    return data


def run(proof,comparison,folder):
    base = comparison/"pv"
    compare(read(WORK)["builds"]["pv"],check_build(base))
    rows = read(base/"seven.json")
    compare(read(WORK)["levels"]["seven"]["pv"]["rows"],sha(rows))
    boards = load(proof)
    src = source(folder)
    shutil.copytree(source(base),src)
    apply(src,ROOT/"layers.patch")
    exe,_ = compile_checks(folder,src)
    for k,n in arms():
        data = probe(exe,k,boards[k],n,rows[k])
        save(folder/(k+"_"+str(n)+".json"),data)
        print(k,n,data["counts"],flush=True)
    return analyze(folder)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("proof","comparison","out"): parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    run(args.proof.resolve(),args.comparison.resolve(),args.out.resolve())

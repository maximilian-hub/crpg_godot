"""Census of compatible repeated subtrees without using a single stored result."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, compile_checks, load
from dupre_deeper_order import PACKED, source
from dupre_native_coverage import request
from dupre_search_trial import Trial
from dupre_supplement import digest, read, require, save
from run_dupre_challenger import stable
from run_dupre_deeper_timed import MIDDLE
from run_dupre_native_generator import compile_driver

ROOT = DEPTH/"repeats"
ARCHIVE = ROOT/"census.json"
METHODS = ("strict","relaxed")


def sources():
    files = [ROOT/name for name in ("protocol.json","observe.hpp","observe.patch","identity.cpp")]
    files += [Path("tools/probe_dupre_deeper_repeats.py"),DEPTH/"tactics/work.json"]
    return {str(p):digest(p) for p in files}


def build(folder,base):
    src = source(folder)
    shutil.copytree(source(base),src)
    for name in ("observe.hpp","identity.cpp"):
        shutil.copyfile(ROOT/name,src/name)
    apply(src,ROOT/"observe.patch")
    identity,info = compile_driver(folder,True,sources=[src/"identity.cpp"],name="identity")
    del info["binary"]
    test = subprocess.run([identity],capture_output=True,text=True,timeout=60,check=True)
    require(not test.stderr,test.stderr[-600:])
    _,compiler = compile_checks(folder,src)
    return dict(mutations=int(test.stdout),sanitizers=info,compiler=compiler)


def observe(folder,k,board,depth,control):
    task = request(k,board,depth)
    del task["id"]
    p = subprocess.run([folder/"checks","search"],input=json.dumps([task]),capture_output=True,text=True,timeout=180)
    require(not p.returncode,p.stderr[-1200:])
    result, = stable(json.loads(p.stdout))
    compare(control,result,k)
    info = json.loads(p.stderr)
    info["work"] = result["resolutions"]
    for method in METHODS:
        m,u,c,w = info[method]
        require(0<=c<=u<=m<=info["probes"]<=info["work"],"Inconsistent hit counts")
        require(c<=w<=info["work"],"Repeated work counted twice")
    require(info["relaxed"][3]>=info["strict"][3],"Lost strict work")
    return info


def totals(rows):
    total = sum(r["work"] for r in rows.values())
    data = dict(work=total,probes=sum(r["probes"] for r in rows.values()))
    for method in METHODS:
        m,u,c,w = (sum(r[method][i] for r in rows.values()) for i in range(4))
        high = sorted(k for k,v in rows.items() if k in MIDDLE and v[method][3]*5>v["work"])
        data[method] = dict(matches=m,usable=u,credited=c,work=w,middle=high,
                            investigate=w*10>total or len(high)>=2)
    return data


def run(proof,comparison,out):
    Trial("tactics").verified(comparison)
    base = comparison/"both"
    boards = load(proof)
    results = dict(sources=sources(),build=build(out,base),levels={})
    for name,cap in (("five",5),("seven",7)):
        expected = read(base/(name+".json"))
        data = {}
        for k in PACKED:
            data[k] = r = observe(out,k,boards[k],cap,expected[k])
            print(cap,k,r["work"],r["strict"][3],r["relaxed"][3],flush=True)
        results["levels"][name] = dict(rows=data,summary=totals(data))
        print(cap,totals(data),flush=True)
    if ARCHIVE.exists(): compare(read(ARCHIVE),results)
    save(out/"census.json",results)
    return results


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("proof","comparison","out"): parser.add_argument("--"+name,required=True,type=Path)
    args = parser.parse_args()
    run(args.proof.resolve(),args.comparison.resolve(),args.out.resolve())

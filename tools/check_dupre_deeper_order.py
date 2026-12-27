"""Independent roots, bounded interruptions and sanitizer checks for new orderings."""
import argparse
from pathlib import Path
import json
import shutil
import subprocess

from check_dupre_native import compare
from dupre_deeper import (ROOT as DEPTH, apply, cases, clock_boards, compile_checks, expensive_bait,
                          fingerprint, load)
from dupre_deeper_order import check_build, counters, source
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds, run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_limits import oracle
from dupre_wraith_targets import CORE
from probe_dupre_wraith_order import intervals
from run_dupre_deeper import SUPPLEMENT, checked, verify_line
from run_dupre_deeper_order import ARCHIVE as WORK, ROOT
from run_dupre_native_generator import compile_driver
from run_dupre_wraith_horizon import PAIR

ARCHIVE = ROOT/"interrupts.json"


def sources():
    return {str(p):digest(p) for p in (WORK,PAIR,Path("tools/check_dupre_deeper_order.py"),
             DEPTH/"guard.cpp",DEPTH/"ticks.patch",Path("tools/probe_dupre_wraith_order.py"),
             Path("tools/run_dupre_wraith_limits.py"))}


def exercise(folder,src):
    """Trip the cancel flag or clock just before, during and after an iteration."""
    dst = source(folder)
    shutil.copytree(src,dst)
    compare(fingerprint(src),fingerprint(dst))
    apply(dst,DEPTH/"ticks.patch")
    shutil.copyfile(DEPTH/"guard.cpp",dst/"guard.cpp")
    units = [dst/f.name for f in CORE if f.name not in ("search.cpp","resolve.cpp")]
    exe,compiler = compile_driver(folder,True,sources=[*units,dst/"guard.cpp"],name="guard")
    tests = {**clock_boards(),**{k:p for k,p in expensive_bait().items() if k.startswith("8.")}}
    proc = subprocess.run([exe],input=json.dumps(list(tests.values())),text=True,capture_output=True,timeout=150)
    require(not proc.returncode and not proc.stderr,str((proc.returncode,proc.stderr[-900:])))
    counts = json.loads(proc.stdout)
    for field in ("deadlines","work","cancel"): compare(10*len(tests),counts[field])
    compare(0,counts["late"])
    return dict(compiler=compiler["compiler"],flags=compiler["flags"],inputs=sha(tests),checks=counts)


def sanitized(folder,src,exe,boards,full):
    folder.mkdir()
    safe,build = compile_checks(folder,src,True)
    del build["binary"]
    positions = {**clock_boards(),**cases(),**expensive_bait(),**{k:boards[k] for k in SUPPLEMENT}}
    tasks = [request(k,p,7,2_000_000) for k,p in positions.items()]
    limited = checked(exe,safe,tasks)
    tests = [dict(t,exact=True) for t in tasks if t["id"] not in SUPPLEMENT]
    opened = checked(exe,safe,tests)
    for task,r in zip(tasks,limited):
        verify_line(r,7)
        counters(r)
        k = task["id"]
        if k in full: compare(full[k],r,k)
    for r in opened:
        verify_line(r,7)
        counters(r)
    ties = sum(compare_bounds(r,other) for r,other in zip(limited,opened))
    return dict(compiler=build,bounded=len(limited),exact=len(opened),ties=ties,checks=sha([limited,opened]))


def safety(godot,boards,out):
    counts = {k:v["limits"] for k,v in read(PAIR)["risk"].items()}
    panel = {k:boards[k] for k in counts}
    truth = {r["id"]:r for r in oracle(godot,out,panel)}
    return counts,truth


def sweep(folder,boards,counts,truth):
    full = read(folder/"five.json")
    cases = {}
    for k,size in counts.items():
        safe = intervals(folder/"checks",k,boards[k],full[k],truth[k],size-1)
        cases[k] = [i for i,holds in enumerate(safe) if not holds]
    return cases


def diffs(control,observed):
    require(control.keys()==observed.keys(),"Mismatched safety panels")
    return {k:dict(recovered=sorted(set(control[k])-set(observed[k])),
                   lost=sorted(set(observed[k])-set(control[k]))) for k in control if control[k]!=observed[k]}


def check(godot,proof,comparison,out):
    out.mkdir()
    lock = read(WORK)
    compare(lock,read(comparison/"work.json"))
    boards = load(proof)
    counts,truth = safety(godot,boards,out)
    data = dict(sources=sources(),limits=counts,truth=sha(truth),arms={})
    for arm,build in lock["builds"].items():
        folder = comparison/arm
        compare(build,check_build(folder))
        compare(lock["levels"]["five"][arm]["rows"],sha(read(folder/"five.json")))
        full = read(folder/"seven.json")
        compare(lock["levels"]["seven"][arm]["rows"],sha(full))
        info = dict(unsafe=sweep(folder,boards,counts,truth))
        data["arms"][arm] = info
        if arm!="ordinary":
            info["diff"] = diffs(data["arms"]["ordinary"]["unsafe"],info["unsafe"])
            print(arm,"work changes",[(k,len(v["lost"]),len(v["recovered"])) for k,v in info["diff"].items()],flush=True)
            info["guard"] = exercise(out/(arm+"-guard"),source(folder))
            print(arm,info["guard"]["checks"],flush=True)
            info["open"] = sanitized(out/(arm+"-sanitized"),source(folder),folder/"checks",boards,full)
        save(out/(arm+".json"),info)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    save(out/"interrupts.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","comparison","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    check(*(p.resolve() for p in (args.godot,args.proof,args.comparison,args.out)))

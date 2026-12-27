"""Check the soft goal under clock expiry, work limits and final cancellation."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from check_dupre_deeper_order import ARCHIVE as ORACLE, exercise, safety, sanitized
from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, fingerprint, load
from dupre_deeper_order import long_jobs, source, trial
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_pace import ROOT, WORK, boundaries, verified
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_targets import CORE
from run_dupre_native_generator import compile_driver
from run_dupre_wraith_limits import grade

ARCHIVE = ROOT/"interrupts.json"


def sources(parent):
    files = [WORK,ORACLE,DEPTH/parent/"interrupts.json",DEPTH/"ticks.patch",ROOT/"boundaries.cpp",
             Path("tools/check_dupre_deeper_order.py"),Path("tools/check_dupre_pace.py")]
    return {str(p):digest(p) for p in files}


def exercise_target(folder,src,inputs):
    dst = source(folder)
    shutil.copytree(src,dst)
    compare(fingerprint(src),fingerprint(dst))
    apply(dst,DEPTH/"ticks.patch")
    shutil.copyfile(ROOT/"boundaries.cpp",dst/"boundaries.cpp")
    units = [dst/f.name for f in CORE]
    exe,compiler = compile_driver(folder,True,sources=[*units,dst/"boundaries.cpp"],name="limits")
    tests = {k:t["position"] for k,t in inputs.items() if k.startswith("8.")}
    compare(8,len(tests))
    proc = subprocess.run([exe],input=json.dumps(list(tests.values())),text=True,capture_output=True,timeout=150)
    require(not proc.returncode and not proc.stderr,str((proc.returncode,proc.stderr[-1300:])))
    counts = json.loads(proc.stdout)
    compare(dict(clock=48,cancel=64,work=48,targets=16),counts)
    return dict(compiler=compiler["compiler"],flags=compiler["flags"],inputs=sha(tests),checks=counts)


def sweep(exe,boards,reference,counts,truth):
    """A target of one forces the earliest legal pause. Every shorter
    interruption must still return the ordinary answer at the same cost."""
    unsafe = {}
    for k,n in counts.items():
        lost = []
        for i in range(0,n,48):
            jobs = [dict(request(k,boards[k],7,w),target=1) for w in range(i,min(n,i+48))]
            for t,r in zip(jobs,run_search(exe,jobs)):
                compare(min(t["work"],reference[k]["resolutions"]),r["resolutions"])
                if r["stop"]=="target":
                    compare([5,r["resolutions"]],[r["depth"],r.pop("estimated_work")])
                    r["stop"] = ""
                if not grade(r,reference[k],truth[k])["safe"]: lost.append(t["work"])
        unsafe[k] = lost
    return unsafe


def check(godot,proof,engine,out):
    info = verified(engine)
    out.mkdir()
    boards = load(proof)
    counts,truth = safety(godot,boards,out)
    frozen = read(ORACLE)
    compare([frozen["limits"],frozen["truth"]],[counts,sha(truth)])
    src,exe = source(engine),engine/"checks"
    base = trial(exe,boards)
    compare(info["shallow"],sha(base))
    previous = read(DEPTH/info["parent"]/"interrupts.json")["arms"][info["arm"]]
    unsafe = sweep(exe,boards,base,counts,truth)
    compare(previous["unsafe"],unsafe)
    data = dict(sources=sources(info["parent"]),unsafe=unsafe,limits=counts)
    tests = {t["id"]:t for t in long_jobs(boards)}
    data["target"] = exercise_target(out/"target",src,tests)
    print(data["target"]["checks"],flush=True)
    data["guard"] = exercise(out/"guard",src)
    full = read(engine/"maximum.json")
    folder = out/"sanitized"
    data["open"] = sanitized(folder,src,exe,boards,full)
    data["edges"] = boundaries(folder/"sanitized",tests,full)
    compare(info["edges"],data["edges"])
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    save(out/"interrupts.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","engine","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    print(check(*(p.resolve() for p in (args.godot,args.proof,args.engine,args.out)))["edges"])

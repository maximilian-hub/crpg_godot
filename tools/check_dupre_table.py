"""Bound compatibility, full identity, cold starts and interruptions in the table experiment."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess

from check_dupre_native import compare
from dupre_deeper import load
from dupre_deeper_order import PACKED, counters, source
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_search_trial import Trial
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_generator import compile_driver

TRIAL = Trial("table")
ROOT = TRIAL.root
ARCHIVE = ROOT/"validation.json"


def sources():
    return {str(p):digest(p) for p in (ROOT/"work.json",ROOT/"collisions.cpp",Path("tools/check_dupre_table.py"),
              ROOT.parent/"repeats/observe.hpp")}


def collision_test(folder,src):
    folder.mkdir()
    for path in src.glob("*.hpp"): shutil.copy2(path,folder/path.name)
    shutil.copy2(ROOT/"collisions.cpp",folder/"collisions.cpp")
    # Ensure the exact field comparison matches the observer's code.
    baseline = (ROOT.parent/"repeats/observe.hpp").read_text()
    functions = baseline[baseline.index("inline bool same("):baseline.index("// Diagnostic alternative only.")]
    require(functions in (folder/"memo.hpp").read_text(),"Comparator changed")
    exe,build = compile_driver(folder,True,sources=[folder/"collisions.cpp"],name="collisions")
    del build["binary"]
    proc = subprocess.run([exe],text=True,capture_output=True,timeout=60)
    require(not proc.returncode and not proc.stderr,proc.stderr[-1200:])
    return dict(build=build,tests=json.loads(proc.stdout))


def inspect(r):
    counters(r)
    fields = r["memo"]
    p,m = fields["probes"],fields["matches"]
    hits = sum(fields[k] for k in ("exact","upper","lower"))
    stores = fields["filled"]+fields["replaced"]
    require(0<=hits<=m<=p<=r["nodes"],"Improbable hits")
    require(0<=fields["filled"]<=8192,"Overfull cache")
    require(hits+stores<=p,"Charged a hit and a store")
    if r["status"]=="completed": compare(p,hits+stores)
    if r["resolutions"]<4096: compare(0,p)
    if stores: require(fields["bytes"]>0,"Missing allocation")
    else: compare(0,fields["bytes"])
    return fields


def prefixes(folder,boards,rows):
    tasks = []
    for k in PACKED:
        full = rows[k]
        goal = full["resolutions"]
        if goal<4200: continue
        tests = {4095,4096,4097,goal-1,full["iterations"][-2]["resolutions"]+1}
        tests.update(n for n in (5000,14000,80000) if n<goal)
        for n in sorted(tests):
            if n<goal: tasks.append(request(k,boards[k],7,n))
    # Finish the same small roots on both sides of interrupted probes.
    sentinel = request("promotion",boards["promotion"],7)
    tasks = [sentinel,*tasks,sentinel]
    results = run_search(folder/"checks",tasks)
    compare(results[0],results[-1])
    compare(rows["promotion"],results[0])
    cases = Counter()
    for task,r in zip(tasks[1:-1],results[1:-1]):
        full = rows[task["id"]]
        d = r["depth"]
        compare(["work",task["work"]],[r["stop"],r["resolutions"]])
        inspected = inspect(r)
        compare(full["iterations"][:d],r["iterations"])
        compare(full["tables"][:d],r["tables"][:d])
        if len(r["tables"])>d:
            table = r["tables"][d]
            compare(full["tables"][d][:len(table)],table)
        if r["status"]=="partial_comparison":
            pair = r["pair"]
            old,new = pair["prior"],pair["alternative"]
            compare(["exact","exact",d+1,None,[new["action"]]],
                    [old["bound"],new["bound"],pair["depth"],r["value"],r["line"]])
            compare(r["iterations"][-1]["line"][0],old["action"])
            require(new["value"]>old["value"],"No exact improvement")
        else:
            compare("last_completed",r["status"])
            compare([r["iterations"][-1]["line"],r["iterations"][-1]["score"]],[r["line"],r["value"]])
        cases[r["status"]] += 1
        cases["allocated"] += int(inspected["bytes"]>0)
    return dict(samples=len(results)-2,counts=dict(cases),results=sha(results))


def report(proof,comparison,out):
    TRIAL.verified(comparison)
    out.mkdir()
    boards = load(proof)
    data = dict(sources=sources(),arms={})
    for k in TRIAL.patch:
        folder = comparison/k
        verified = collision_test(out/k,source(folder))
        entry = dict(collision=verified,levels={})
        for key in ("five","seven"):
            rows = read(folder/(key+".json"))
            base = read(comparison/TRIAL.ref/(key+".json"))
            record = {}
            for name,r in rows.items():
                if r["status"]=="unsupported": continue
                summary = inspect(r)
                if not summary["probes"]:
                    compare(base[name],{f:v for f,v in r.items() if f!="memo"},name)
                if summary["bytes"]: compare(verified["tests"]["bytes"],summary["bytes"])
                if name in PACKED: record[name] = summary
            entry["levels"][key] = record
        data["arms"][k] = entry
        entry["cuts"] = prefixes(folder,boards,rows)
        print(k,entry["collision"]["tests"],entry["cuts"]["counts"],flush=True)
    return TRIAL.finish(out,"validation",data)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("proof","comparison","out"): parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    report(args.proof.resolve(),args.comparison.resolve(),args.out.resolve())

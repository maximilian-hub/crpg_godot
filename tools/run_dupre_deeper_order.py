"""Compare reply ordering and principal variation search on the same public roots."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_deeper import ROOT as PREVIOUS, load
from dupre_deeper_order import (BOUNDARY, LIMIT, LOCK, PACKED, PROOF, ROOT, UNSUPPORTED, VARIANTS,
                                 build, check_build, counters, decision, equal, long_jobs, measurements,
                                 run, shallow)
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_timed import MIDDLE
from run_dupre_wraith_horizon import replay

ARCHIVE = ROOT/"work.json"


def sources():
    files = [PROOF,LOCK,Path("tools/dupre_deeper_order.py"),Path("tools/run_dupre_deeper_order.py")]
    files.extend(ROOT/(p+".patch") for patches in VARIANTS.values() for p in patches)
    return {str(p):digest(p) for p in files}


def solve(proof,out,name):
    folder = out/name
    info = build(proof,folder,name)
    boards = load(proof)
    if name=="ordinary": save(folder/"five.json",read(proof/"five/-1.json"))
    else: shallow(proof,folder)
    compare(info,check_build(folder))
    tasks = long_jobs(boards)
    raw = run(folder,tasks)
    save(folder/"seven.json",{t["id"]:r for t,r in zip(tasks,raw)})


def totals(rows):
    counts = Counter()
    for r in rows:
        for field in ("nodes","leaves","resolutions","cutoffs","policy_choices"):
            counts[field] += r[field]
        counts["terminal"] += r["extension"]["resolutions"]
        counts.update(r["sibling"])
        counts.update({"pv_"+k:v for k,v in r.get("scout",{}).items()})
    return dict(counts)


def summarize(rows,control,cap):
    compare(sorted(control),sorted(rows))
    refused = sorted(k for k,r in rows.items() if r["status"]=="unsupported")
    compare(sorted(UNSUPPORTED+BOUNDARY),refused)
    complete = []
    short = []
    for k,r in rows.items():
        old = control[k]
        if old["status"]=="last_completed" or r["status"]=="last_completed":
            for part in (r,old):
                if part["status"]=="last_completed":
                    compare([LIMIT,"work"],[part["resolutions"],part["stop"]])
            common = min(r["depth"],old["depth"])
            compare(decision(old)["iterations"][:common],decision(r)["iterations"][:common],k)
            short.append(k)
        else:
            equal(old,r,k,cap)
            if k not in refused: complete.append(k)
    changed = sorted(k for k in complete if rows[k]["line"]!=control[k]["line"])
    subsets = {}
    for name,keys in (("all",complete),("packed",PACKED),("middle",MIDDLE)):
        valid = [k for k in keys if k in complete]
        diff = [rows[k]["resolutions"]-control[k]["resolutions"] for k in valid]
        subsets[name] = dict(boards=len(valid),less=sum(d<0 for d in diff),more=sum(d>0 for d in diff),
                             total=totals([rows[k] for k in valid]))
    return dict(rows=sha(rows),decisions=sha({k:decision(r) for k,r in rows.items()}),refused=refused,
                changed=changed,limited=short,depths=dict(Counter(str(r["depth"]) for r in rows.values()
                                                               if r["status"]!="unsupported")),
                groups=subsets,packed={k:measurements(rows[k]) for k in PACKED})


def review(godot,proof,out):
    boards = load(proof)
    control = out/"ordinary"
    compare(read(PREVIOUS/"baseline.json")["runs"]["-1"]["results"],sha(read(control/"five.json")))
    tasks = long_jobs(boards)
    all_inputs = {**boards,**{t["id"]:t["position"] for t in tasks}}
    forecasts = {}
    report = dict(sources=sources(),inputs=sha(boards),deep=sha(tasks),builds={},levels={})
    for name in VARIANTS: report["builds"][name] = check_build(out/name)
    for cap,level in ((5,"five"),(7,"seven")):
        base = read(control/(level+".json"))
        compare(sorted(boards if cap==5 else [t["id"] for t in tasks]),sorted(base))
        entries = {}
        for name in VARIANTS:
            rows = read(out/name/(level+".json"))
            entries[name] = summarize(rows,base,cap)
            for k,r in rows.items():
                for it in r.get("iterations",[]):
                    key = sha([all_inputs[k],it["line"],it["score"]])
                    forecasts[key] = (key,all_inputs[k],it,50)
            summary = entries[name]["groups"]["packed"]
            print(level,name,summary["boards"],summary["total"]["resolutions"],"limited",entries[name]["limited"])
        report["levels"][level] = entries
    report["replay"] = replay(godot,out,list(forecasts.values()))
    if ARCHIVE.exists(): compare(read(ARCHIVE),report)
    save(out/"work.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","out"): parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    godot,proof,out = (p.resolve() for p in (args.godot,args.proof,args.out))
    out.mkdir()
    for name in VARIANTS: solve(proof,out,name)
    print(review(godot,proof,out)["replay"])

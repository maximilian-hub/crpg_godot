"""Differentially check the optional last-ply grant ceiling under ordinary and full windows."""
import argparse
from pathlib import Path

from build_dupre_grant_bound import stamp
from check_dupre_grants import controls, exact, studies
from check_dupre_native import compare
from dupre_deeper_order import long_jobs, run, trial
from dupre_grants import extra, replay
from dupre_native_coverage import request
from dupre_pace import TARGETS
from dupre_root_order import positions
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import ROOT, compose
from measure_dupre_grants import quarterly, record

OLD = ROOT/"costs.json"
CHECKS = ROOT/"checks.json"


def comparison(panels,branch,arm,key,raw):
    if key=="composed":
        return [trial(f/"engine/checks",panels[key],3) for f in (branch,arm)]
    old = read(raw/(key+".json"))
    compare(read(OLD)["samples"][key]["candidate"],sha(old))
    if key in ("five","public"):
        return old,trial(arm/"engine/checks",panels[key])
    jobs = [dict(t,target=TARGETS[key]) for t in long_jobs(panels["five"]) if quarterly(t["position"])]
    return old,dict(zip((t["id"] for t in jobs),run(arm/"engine",jobs)))


def compare_pair(a,b):
    if a["status"]=="unsupported" or "grant_skips" not in b:
        compare(a,b)
        return
    require(b["grant_skips"]%3==0 and 0<b["grant_skips"]<=b["grant_work"]["pruned"],"Invalid skip count")
    extra(b)
    n = min(len(a["iterations"]),len(b["iterations"]))
    compare(a["tables"][:n],b["tables"][:n])
    for old,new in zip(a["iterations"],b["iterations"]):
        compare([old["score"],old["line"]],[new["score"],new["line"]])
    if a["depth"]==b["depth"]:
        keys = ("line","value","verification","vetoes")
        compare([a[k] for k in keys],[b[k] for k in keys])
    else:
        require(a["stop"]=="target" or b["stop"]=="target","Unexplained depth change")


def grade(before,after,boards,lines):
    compare(list(before),list(after))
    changed,skips = {},0
    for k,b in after.items():
        a = before[k]
        compare_pair(a,b)
        if b.get("grant_skips"):
            changed[k] = dict(skips=b["grant_skips"],before=record(a),after=record(b))
            skips += b["grant_skips"]
        if a.get("depth")!=b.get("depth"):
            for it in b["iterations"]:
                tag = sha([boards[k],it["line"],it["score"]])
                lines[tag] = (boards[k],it,False)
    return dict(reference=sha(before),actual=sha(after),compared=len(before),grants=skips,
                work=[sum(r.get("resolutions",0) for r in rows.values()) for rows in (before,after)],
                worked=[sum(rows[k]["resolutions"] for k,r in before.items() if quarterly(boards[k]) and
                            r["status"]!="unsupported") for rows in (before,after)],
                tables=sum(len(z) for k,b in after.items() for z in b.get("tables",[])[:before[k].get("depth",0)]),
                changes=changed)


def check(godot,branch,arm,baseline,public,corner,raw,out):
    out.mkdir()
    data = stamp(branch,arm)
    compare(read(OLD)["builds"],data["reference"])
    compare(data,read(arm/"trial.json"))
    tests = controls()
    tests.update({k:t["position"] for k,t in studies().items()})
    short = exact(godot,out,arm/"engine",arm/"guard",tests)
    compare(read(CHECKS)["exhaustive"]["pure"],short["pure"])
    print("Checked",short["roots"],"oracle roots",flush=True)
    panels,_ = positions(baseline,corner,public)
    panels["composed"] = compose()
    lines,results = {},{}
    for key in ("composed","five","public",*TARGETS):
        before,after = comparison(panels,branch,arm,key,raw)
        # Preserve all counterexamples even when a later check fails.
        if key=="composed": save(out/"unbounded.json",before)
        save(out/(key+".json"),after)
        if key=="composed": compare(after,trial(arm/"guard/checks",panels[key],3))
        result = grade(before,after,panels[key],lines)
        results[key] = result
        print(key,result["worked"],result["grants"],[(k,t["before"]["depth"],t["after"]["depth"])
                for k,t in result["changes"].items() if t["before"]["depth"]!=t["after"]["depth"]],flush=True)
    report = dict(version=data,reference=digest(OLD),checks=digest(CHECKS),script=digest(Path(__file__)),
                  short=short,results=results,additional=replay(godot,out,lines) if lines else {})
    save(out/"bound.json",report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","branch","arm","baseline","public","corner","raw","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

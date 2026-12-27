"""Measure one full-width ordering change at a time, always from the qualified source."""
import shutil

from check_dupre_native import compare
from dupre_deeper import (BOUNDARY, ROOT as PREVIOUS, UNSUPPORTED, apply, clock_boards, compile_checks,
                          fingerprint, load, notation)
from dupre_deeper_timed import PACKED, PROOF, STRESS, TRAPS
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper import SUPPLEMENT, verify_line

ROOT = PREVIOUS/"order"
LOCK = ROOT/"protocol.json"
LIMIT = 45_000_000
VARIANTS = {"ordinary":(),"siblings":("siblings",),"pv":("siblings","pv")}


def source(folder):
    return folder/"src"/PREVIOUS.parent


def build(proof,folder,name):
    compare(read(PROOF),read(proof/"checks.json"))
    control = read(PROOF)["equivalent"]
    base = proof/"seven"
    compare(control["source"],fingerprint(source(base)))
    compare(control["compiler"]["binary"],digest(base/"checks"))
    src = source(folder)
    shutil.copytree(source(base),src)
    for patch in VARIANTS[name]: apply(src,ROOT/(patch+".patch"))
    if name=="ordinary":
        shutil.copy(base/"checks",folder/"checks")
        compiler = control["compiler"]
    else:
        _,compiler = compile_checks(folder,src)
    result = dict(source=fingerprint(src),compiler=compiler)
    save(folder/"build.json",result)
    print("Compiled",name,compiler["binary"][:12],flush=True)
    return result


def check_build(folder):
    info = read(folder/"build.json")
    compare(info["source"],fingerprint(source(folder)))
    compare(info["compiler"]["binary"],digest(folder/"checks"))
    return info


def run(folder,tasks):
    """Cache an individual control outside the tree for a restartable offline run."""
    tag = digest(folder/"checks")
    path = folder/"raw"
    path.mkdir(exist_ok=True)
    results = []
    for task in tasks:
        f = path/(sha([task,tag])+".json")
        if f.exists():
            r = read(f)
        else:
            r, = run_search(folder/"checks",[task])
            save(f,r)
        print(folder.name,task["id"],r["status"],r.get("depth"),r.get("resolutions"),flush=True)
        results.append(r)
    return results


def decision(r):
    """With a fixed root order, exact improvements and ties must be preserved.
    Inexact upper bounds and interior continuations can change with traversal."""
    if r["status"]=="unsupported":
        compare({"status":"unsupported"},r)
        return r
    def rows(table):
        return [[{k:v for k,v in row["action"].items() if k!="promotion"},
                 row if row["bound"]=="exact" else row["bound"]] for row in table]
    return dict(status=r["status"],depth=r["depth"],score=r["value"],first=r["line"][0],
                verification=r["verification"],iterations=[[it["score"],it["line"][0]] for it in r["iterations"]],
                exact=[rows(t) for t in r["tables"][:r["depth"]]])


def counters(r):
    h = r["sibling"]
    require(0<=h["early_cuts"]<=h["matches"]<=h["probes"],"Invalid refutations")
    require(h["early_cuts"]<=r["cutoffs"],"Missing cutoff")
    completed = r["status"]=="completed"
    remaining = h["generated"]-h["ranked"]
    require(0<=remaining<=h["matches"]-h["early_cuts"],"Double-ranked hint")
    if completed:
        compare(h["matches"]-h["early_cuts"],remaining)
    if "scout" in r:
        s = r["scout"]
        require(0<=s["retries"]<=s["probes"] and s["retry_work"]<=r["resolutions"],"Invalid retries")


def equal(control,current,k,cap):
    for r in (control,current):
        if r["status"]=="unsupported": continue
        verify_line(r,cap)
        counters(r)
    compare(decision(control),decision(current),k)


def trial(exe,targets,d=5):
    results = {}
    pairs = list(targets.items())
    for off in range(0,len(pairs),40):
        part = pairs[off:off+40]
        rows = run_search(exe,[request(k,p,d) for k,p in part])
        results.update({k:r for (k,_),r in zip(part,rows)})
    return results


def shallow(proof,folder):
    inputs = load(proof)
    rows = trial(folder/"checks",inputs)
    base = read(proof/"five/-1.json")
    compare(read(PREVIOUS/"baseline.json")["runs"]["-1"]["results"],sha(base))
    for k,r in rows.items(): equal(base[k],r,k,5)
    save(folder/"five.json",rows)
    return rows


def long_jobs(boards):
    targets = dict.fromkeys((*PACKED,*SUPPLEMENT,*STRESS,*TRAPS,*BOUNDARY,*UNSUPPORTED))
    return [request(k,p,7,LIMIT) for k,p in {**{k:boards[k] for k in targets},**clock_boards()}.items()]


def measurements(r):
    if r["status"]=="unsupported": return r
    return dict(status=r["status"],depth=r["depth"],verify=r["verification"],value=r["value"],
                line=[notation(m) for m in r["line"]],nodes=r["nodes"],total=r["resolutions"],
                by_depth=[it["resolutions"] for it in r["iterations"]],choices=r["policy_choices"],
                cutoffs=r["cutoffs"],terminal_work=r["extension"]["resolutions"],hints=r["sibling"],
                scout=r.get("scout"))

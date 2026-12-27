"""Isolate repeated costs inside one decision before testing full matches."""
import argparse
from pathlib import Path
import shutil
from statistics import median

from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, compile_checks, fingerprint, load
from dupre_deeper_order import PACKED, check_build, equal, source
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import MIDDLE
from run_dupre_native_settlement import native

ROOT = DEPTH/"runtime"
PRIOR = DEPTH/"tactics/work.json"
LOCK = ROOT/"screen.json"
ARCHIVE = ROOT/"cost.json"


def schedule():
    names = ("early",*read(LOCK)["sequence"])
    for i in range(len(names)):
        arms = names[i:]+names[:i]
        keys = list(PACKED)
        shift = (i*len(keys))//len(names)
        keys = keys[shift:]+keys[:shift]
        yield arms,keys[::-1] if i%2 else keys


def sources():
    paths = [LOCK,PRIOR,Path("tools/probe_dupre_runtime.py"),ROOT/"early.patch"]
    paths.extend(ROOT/(name+".patch") for name in read(LOCK)["sequence"])
    return {str(p):digest(p) for p in paths}


def build(comparison,out):
    p = read(PRIOR)
    compare(p,read(comparison/"work.json"))
    previous = comparison/"both"
    compare(p["builds"]["both"],check_build(previous))
    out.mkdir()
    builds = {}
    for name in ("early",*read(LOCK)["sequence"]):
        folder = out/name
        src = source(folder)
        shutil.copytree(source(previous),src)
        apply(src,ROOT/(name+".patch"))
        _,compiler = compile_checks(folder,src)
        save(folder/"build.json",dict(source=fingerprint(src),compiler=compiler))
        builds[name] = check_build(folder)
        print(name,compiler["binary"][:12],flush=True)
        previous = folder
    save(out/"builds.json",builds)


def summarize(batches,names):
    result = {}
    prev = None
    for arm in names:
        sums = [sum(b[arm].values()) for b in batches]
        middle = [sum(t for k,t in b[arm].items() if k in MIDDLE) for b in batches]
        entry = dict(totals=sums,middle=middle,median=median(sums),middle_median=median(middle))
        if prev:
            entry.update(faster=sum(a<b for a,b in zip(sums,prev)),
                         ratio=round(median(a/b for a,b in zip(sums,prev)),6))
        result[arm] = entry
        prev = sums
    return result


def measure(proof,comparison,out):
    builds = read(out/"builds.json")
    for arm,b in builds.items(): compare(b,check_build(out/arm))
    previous = read(comparison/"both/five.json")
    compare(read(PRIOR)["levels"]["five"]["both"]["rows"],sha(previous))
    inputs = load(proof)
    boards = {k:inputs[k] for k in PACKED}
    control = {}
    data = dict(builds=builds,sources=sources(),inputs=sha(boards),batches=[])
    for order,keys in schedule():
        batch = {}
        for arm in order:
            payload = [request(k,boards[k]) for k in keys]
            for task in payload: del task["id"]
            rows = native(out/arm/"checks","search",payload)
            stamps = {}
            for k,row in zip(keys,rows):
                cleaned = stable(row)
                if k in control: compare(control[k],cleaned,k)
                else:
                    equal(previous[k],cleaned,k,5)
                    control[k] = cleaned
                stamps[k] = row["iterations"][-1]["elapsed_us"]
                require(stamps[k]>=0,"Negative time")
            batch[arm] = stamps
        data["batches"].append(batch)
        print({k:sum(v.values()) for k,v in batch.items()},flush=True)
    data.update(results=sha(control),work=sum(r["resolutions"] for r in control.values()),
                summary=summarize(data["batches"],list(builds)))
    if ARCHIVE.exists():
        prior = read(ARCHIVE)
        for field in ("builds","sources","inputs","results","work"): compare(prior[field],data[field])
    save(out/"cost.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("proof","comparison","out"): parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    proof,comparison,out = (p.resolve() for p in (args.proof,args.comparison,args.out))
    build(comparison,out)
    print(measure(proof,comparison,out)["summary"])

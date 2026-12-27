"""Audit the four-piece extension under clock, cancellation and work pressure."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import CORE, files
from build_dupre_entry import ROOT, layout
from check_dupre_ending_stops import CLOCK, CUT
from check_dupre_ending_trial import (ARCHIVE as EARLIER, batches, inputs, limits,
                                      samples, scan, table, verified)
from check_dupre_entry_search import ARCHIVE as STUDY, confirm, name, validate
from check_dupre_native import compare
from check_dupre_table import inspect
from dupre_deeper import apply
from dupre_engine_baseline import verified as baseline_check
from dupre_entry import cases
from dupre_grants import advance
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_generator import compile_driver

DRIVER = ROOT/"entry-cuts.cpp"
ARCHIVE = ROOT/"entry-limits.json"


def cut(out,entry_build):
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        src = folder/"src"
        shutil.copytree(entry_build/"src",src)
        apply(src,CLOCK)
        record = dict(clock=digest(CLOCK),source=sha(files(src)))
        for driver,fields in ((CUT,"ticks"),(DRIVER,"ticks work pairs last unscored probed tagged")):
            sources = ["-I",src,driver,*(src/k for k in CORE if k not in ("search_wire.cpp","codec.cpp"))]
            exe,build = compile_driver(folder,True,sources=sources,name="interrupt")
            proc = subprocess.run([exe],capture_output=True,text=True,timeout=240)
            require(proc.returncode==0 and not proc.stderr,proc.stderr[-1200:])
            counts = dict(zip(fields.split(),map(int,proc.stdout.split())))
            compare(len(fields.split()),len(counts))
            require(counts["ticks"]>=100 and all(v>=0 for v in counts.values()),"Clock sample")
            counts["cancellations"] = counts["ticks"]
            record[driver.name] = dict(counts=counts,driver=digest(driver),flags=build["flags"],
                                       compiler=build["compiler"])
            print(driver.name,counts,flush=True)
        return record


def controls(godot,out,baseline,direct,cells,engines):
    baseline_check(baseline)
    jobs = list(inputs(read(baseline/"boards.json"),direct))
    compare(587,len(jobs))
    a,b = [batches(exe,jobs) for exe in engines[:2]]
    compare(read(EARLIER)["controls"]["trial"],sha(a))
    changes,lines,detail = {},{},{}
    for i,(q,x,y) in enumerate(zip(jobs,a,b)):
        if x==y: continue
        p = q["position"]
        require(len(p["pieces"])==4 and y.get("ending_probes",0)>0 and "opening" not in q,
                "Outside intended scope")
        for r in (x,y):
            inspect(r)
            validate(p,r,7)
            for it in r["iterations"]:
                h = sha([p,it["line"]])
                lines[h] = dict(id=h,position=p,moves=it["line"],cost=50)
                detail.setdefault(h,[]).append((p,it,r==y))
        changes[str(i)] = dict(case=q["id"],budget=q["work"],depths=[x["depth"],y["depth"]],
                   moves=[name(t["line"][0]) for t in (x,y)],scores=[x["value"],y["value"]],
                   work=[x["resolutions"],y["resolutions"]],probes=y["ending_probes"])
    with TemporaryDirectory(dir=out) as temp:
        played = advance(godot,Path(temp),list(lines.values()))
        hits = sum(confirm(cells,p,it,r,enabled) for r in played for p,it,enabled in detail[r["id"]])
    return dict(n=len(jobs),input=sha(jobs),previous=sha(a),trial=sha(b),changes=changes,ending_scored=hits,
                lines=len(played),commands=sum(r["work"] for r in played),replay=sha(played))


def prefixes(engines):
    requests = [request(k,p,7) for k,p in cases().items()]
    rows = batches(engines[1],requests)
    tests = []
    study = read(STUDY)["cases"]
    for q,r in zip(requests,rows):
        inspect(r)
        expected = study[q["id"]]["players"]["trial"]
        compare([expected["move"],expected["value"],expected["tail"],expected["work"]],
                [name(r["line"][0]),r["value"],r.get("ending_distance"),r["resolutions"]])
        # Early stops, interrupted entries, the end of each of the first
        # two levels, and pauses while comparing deeper alternatives.
        bounds = {0,1,2,25,840,3700}
        for it in r["iterations"][:2]:
            bounds.update((it["resolutions"]-1,it["resolutions"],it["resolutions"]+1))
        for work in sorted(bounds):
            tests.append(dict(q,work=work))
    a,b = [batches(exe,tests) for exe in engines[1:]]
    compare(a,b)
    pairs,probes,tails = 0,0,0
    for q,r in zip(tests,a):
        inspect(r)
        require(r["resolutions"]<=q["work"],"Over budget")
        probes += r.get("ending_probes",0)>0
        if r["value"] is None:
            require("ending_distance" not in r,"Partial score")
        else:
            compare(r["iterations"][-1].get("ending_distance"),r.get("ending_distance"))
            tails += "ending_distance" in r
        if r["status"]=="partial_comparison":
            pairs += 1
            validate(q["position"],r,7)
    return dict(n=len(tests),inputs=sha(tests),answers=sha(a),pairs=pairs,probed=probes,tagged=tails)


def audit(godot,book,baseline,direct,source,trial,entry_build,out):
    out.mkdir(exist_ok=True)
    record = verified(book,source)
    version = layout(book,trial,entry_build)
    cells = table(source/"classic.bin")
    engines = [trial/"engine/checks",entry_build/"engine/checks",entry_build/"guard/checks"]
    result = dict(version=version,script=digest(Path(__file__)),study=digest(STUDY))
    result["clock"] = cut(out,entry_build)
    result["limits"] = limits(engines,cells)
    compare(read(EARLIER)["limits"],result["limits"])
    with TemporaryDirectory(dir=out) as temp:
        result["sample"] = samples(godot,Path(temp),out,list(scan(cells,record)),cells,engines[1:])
    compare(read(EARLIER)["sample"],result["sample"])
    print("Same roots",result["sample"]["positions"],flush=True)
    result["controls"] = controls(godot,out,baseline,direct,cells,engines)
    print(result["controls"]["changes"],flush=True)
    result["prefixes"] = prefixes(engines)
    print(result["prefixes"],flush=True)
    save(out/ARCHIVE.name,result)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","baseline","direct","source","trial","entry_build","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

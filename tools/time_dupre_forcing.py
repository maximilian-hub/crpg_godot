"""Measure a single shared deadline across the optional proof attempts, in isolation."""
import argparse
from math import ceil
from pathlib import Path
from statistics import median

from check_dupre_native import compare
import dupre_forcing as force
from dupre_supplement import digest, read, require, save, sha
import review_dupre_forcing as study
from time_dupre_advanced_regular import stamp


def indices(n):
    # Midpoint of each third, independent of score, move and player.
    return [min(n-1,k*n//6) for k in (1,3,5)]


def orders(keys):
    split = len(keys)//3
    return [keys,keys[::-1],keys[split:]+keys[:split]]


def inputs(panel):
    return {label:r["job"] for label,r in panel.items()}


def collect(godot,out,root):
    version = force.build(godot,out)
    p = force.settings()
    runs, sample = {}, {}
    controls = read(force.ROOT/"controls.json")
    compare(version,{k:controls[k] for k in version})
    codes = {}
    for k,q in force.tasks().items():
        sample[k] = dict(job=force.schedule(p,q["position"]),expected=controls["results"]["schedule"][k])
        codes[k] = "controls"
    for name in p["series"]:
        label = name+"-checked.json"
        report = read(force.ROOT/label)
        source,games,jobs = study.inputs(root,name,False,p)
        compare(digest(out/label),digest(force.ROOT/label))
        runs[name] = digest(out/label)
        compare([version,source,sha(jobs),False,digest(Path(study.__file__)),digest(force.ROOT/"controls.json")],
                [{k:report[k] for k in version},report["source"],report["jobs"],report["reset"],
                 report["driver"],report["controls"]])
        references = {}
        for group in study.chances.blocks(jobs):
            key = sha([{k:report[k] for k in [*version,"controls","source","series","reset","inputs","jobs"]},group])
            saved = read(out/name/"blocks"/(key+".json"))
            compare([key,sha(saved["answers"]),list(group)],[saved["key"],saved["check"],list(saved["answers"])])
            references.update(saved["answers"])
        compare(report["checked"],sha(references))
        for tag,g in sorted(games.items()):
            for where,i in zip(("early","middle","late"),indices(len(g))):
                code = g[i]["board"]
                k = name+"/"+tag+"/"+where
                sample[k] = dict(job=jobs[code],expected=references[code])
                codes[k] = where
        print(name,len(games),"games",flush=True)
    compare(292,len(sample))
    key = dict(version,series=runs,controls=digest(force.ROOT/"controls.json"),method=digest(Path(__file__)))
    save(out/"sample.json",dict(key=key,panel=sample,codes=codes,check=sha([sample,codes])))


def assess(row,ref,cap):
    # Compare identity, not the time spent. A clock cutoff must discard the
    # whole certificate even if the last step was finishing at that instant.
    us = row["us"]
    if row["status"] == "interrupted":
        compare([],row["tokens"])
        require(us>=cap and row["work"]<=ref["work"],"Unexplained cancellation")
    else:
        require(us<cap,"Late proposal")
        expected = {k:v for k,v in ref.items() if k!="proof"}
        actual = {k:v for k,v in row.items() if k not in ("tokens","us")}
        compare(expected,actual)
        if "proof" in ref: compare(ref["proof"]["tokens"],sha(row["tokens"]))
        else: compare([],row["tokens"])
    return dict(status=row["status"],us=us,work=row["work"],proved="proof" in ref)


def stats(rows):
    times = sorted(r["us"] for r in rows)
    return dict(n=len(times),median=median(times),p95=times[ceil(.95*len(times))-1],maximum=max(times),
                proved=sum(r["proved"] for r in rows),returned=sum(r["status"]=="candidate" for r in rows),
                stopped=sum(r["status"]=="interrupted" for r in rows),work=sum(r["work"] for r in rows))


def trial(godot,out):
    data = read(out/"sample.json")
    version = force.build(godot,out)
    p = force.settings()
    key,panel,codes = data["key"],data["panel"],data["codes"]
    compare(dict(version,series={s:digest(force.ROOT/(s+"-checked.json")) for s in p["series"]},
                 controls=digest(force.ROOT/"controls.json"),method=digest(Path(__file__))),key)
    compare(data["check"],sha([panel,codes]))
    jobs = inputs(panel)
    elapsed = []
    for i,order in enumerate(orders(list(jobs))):
        path = out/("time-"+str(i)+".json")
        sig = sha([data["check"],key,order])
        if not path.exists():
            results = force.probe(out/"probe",{k:dict(jobs[k],usec=p["usec"]) for k in order},timed=True)
            save(path,dict(signature=sig,results=results,check=sha(results)))
        cached = read(path)
        results = cached["results"]
        compare([sig,sha(results),order],[cached["signature"],cached["check"],list(results)])
        target = {k:assess(r,panel[k]["expected"],p["usec"]) for k,r in results.items()}
        elapsed.append(target)
        print(i,stats(list(target.values())),flush=True)
    compare(p["rounds"],len(elapsed))
    summary = {label:stats([r for series in elapsed for k,r in series.items() if codes[k]==label])
               for label in sorted(set(codes.values()))}
    for k in panel:
        if codes[k]=="controls": summary[k] = stats([rows[k] for rows in elapsed])
    print(summary)
    stamp(out/"clock.json",dict(key,panel=data["check"],clock=p["usec"],summary=summary,rows=elapsed),True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("prepare","time"))
    for field in ("godot","out"): parser.add_argument("--"+field,type=Path,required=True)
    parser.add_argument("--root",type=Path)
    args = parser.parse_args()
    if args.action=="prepare": collect(args.godot.resolve(),args.out.resolve(),args.root.resolve())
    else: trial(args.godot.resolve(),args.out.resolve())

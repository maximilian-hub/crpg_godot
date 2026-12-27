"""Vary only move order in the second pass and measure which forecasts become provable."""
import argparse
from collections import Counter
from pathlib import Path

import build_dupre_ordered_forecast as build
import check_dupre_guided_grants as grant
from check_dupre_native import compare
from dupre_forcing import ROOT
from dupre_supplement import digest,read,require,sha
from time_dupre_advanced_regular import stamp


def select(events,jobs):
    samples = {k:e for k,e in events.items() if e["group"]!="verified" or jobs[e["case"]]["movements"][0]}
    include = {s["case"] for s in samples.values()}
    return samples,{k:v for k,v in jobs.items() if k in include}


def queries(out,jobs):
    responses = {}
    for i in range(0,len(jobs),24):
        group = list(jobs)[i:i+24]
        rows = grant.check.run(out,"confirm",[jobs[k] for k in group])
        for k,v in zip(group,rows):
            if v["status"]=="completed":
                p = v["extension_win"]
                grant.check.review.inspect(v,p["tokens"],p["latest"],False)
                compare([len(jobs[k]["forecast"]),True],[p["depth"],grant.submitted(jobs[k],v["line"][0])])
            else:
                require(v["status"]=="open" and 0<=v["work"]<=63488 and 0<=v["audit"]<=63488 and
                        "line" not in v and "extension_win" not in v,"Unsettled result")
            responses[k] = v
    compare(set(jobs),set(responses))
    return responses


def normalized(row):
    """Set aside only search effort. Compare the proof and every response byte for byte."""
    p = row["extension_win"]
    return dict(row,resolutions=row["resolutions"]-p["search"],extension_win=dict(p,search=0))


def tie(row,proof):
    if row["status"]=="completed":
        p = row["extension_win"]
        compare([p["search"],p["audit"],sha(p["tokens"]),p["latest"],p["granted"],p["placed"],p["promoted"]],
                [proof[k] for k in ("search","spent","proof","latest","grants","placed","promoted")])
    else:
        compare(dict(search=row["work"],spent=row["audit"]),proof)


def tally(previous,events,results):
    groups = {}
    for e in events.values():
        k = e["case"]
        total = groups.setdefault(e["group"],Counter())
        a,b = previous[k],results[k]
        won = "proof" in b
        total["n"] += 1
        total["previous"] += int("proof" in a)
        total["ordered"] += int(won)
        total["gain"] += int(won and "proof" not in a)
        total["loss"] += int(not won and "proof" in a)
        total["before"] += a["search"]
        total["after"] += b["search"]
        if won: require(e["group"]!="negative" and b["latest"]<=e["depth"],"Contradicted prior defeat")
    return {g:dict(v) for g,v in groups.items()}


def review(godot,root,out,prior,part,version,earlier,trial="ordered"):
    jobs,all_events,source = grant.inputs(root,part)
    events,sample = select(all_events,jobs)
    archive = ROOT/("grants-"+part+".json")
    old = read(archive)
    compare([old.pop("check"),digest(archive)],[sha(old),digest(prior/archive.name)])
    compare([part,source,sha(jobs),all_events,earlier,digest(Path(grant.__file__))],
            [old["series"],old["source"],old["queries"],old["events"],{k:old[k] for k in earlier},old["review"]])
    info = dict(version,prior=digest(archive),series=part,queries=sha(sample),method=digest(Path(__file__)),
                grade=old["review"],trace=old["trace"],referee=old["verifier"])
    path = out/f"{trial}-{part}.json"
    if not path.exists():
        print(part,len(events),"decisions",len(sample),"questions",flush=True)
        before = queries(prior,sample)
        after = queries(out,sample)
        controls = grant.refusals(out,sample)
        extra = {}
        results = {}
        shared = {}
        for k,r in after.items():
            original = old["results"][k]
            tie(before[k],original)
            if r["status"]=="open":
                results[k] = dict(search=r["work"],spent=r["audit"])
            elif before[k]["status"]=="completed" and normalized(before[k])==normalized(r):
                compare(normalized(before[k]),normalized(r))
                shared[k] = sha(normalized(r))
                results[k] = dict(original,search=r["extension_win"]["search"])
            else:
                extra[k] = sample[k]
        print("Same proofs",len(shared),"new proofs",len(extra),flush=True)
        results.update(grant.evaluate(godot,out,extra,info))
        for k,r in after.items(): tie(r,results[k])
        summary = tally(old["results"],events,results)
        doc = dict(info,events=events,results=results,shared=shared,controls=controls,summary=summary)
        stamp(path,dict(doc,check=sha(doc)),True)
    record = read(path)
    compare(record.pop("check"),sha(record))
    compare([info,events,set(sample),tally(old["results"],events,record["results"])],
            [{k:record[k] for k in info},record["events"],set(record["results"]),record["summary"]])
    print(part,record["summary"],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","out","prior"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--series",required=True,nargs="+")
    args = cli.parse_args()
    ready = build.build(args.godot,args.out)
    base = build.previous.build(args.godot,args.prior)
    for tag in args.series: review(args.godot,args.root,args.out,args.prior,tag,ready,base)

"""Independently reopen every changed first choice under a full root window."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from check_dupre_root_order import inspect, primary
from dupre_native_coverage import notation
from dupre_planning_offense import untimed
from dupre_root_order import ARMS, CONDITIONS, CONTROL, PREVIOUS, load, positions
from dupre_supplement import digest, read, require, save, sha


def verify(rows,it,truth):
    # Compare by primary ID and path, since moving a previous best to
    # the front alters both cutoff order and the search window.
    counts = inspect(rows,it)
    require(counts==Counter(primary(v["action"]) for v in truth),"Mismatched primary routes")
    values = {}
    for row in truth:
        require(row["bound"]=="exact","Full search stopped early")
        k = primary(row["action"])
        compare(row,values.setdefault(k,row))
    leader = max(values.values(),key=lambda r:r["value"])
    compare(leader["value"],it["score"])
    best = None
    ties = 0
    for r in rows:
        value = values[primary(r["action"])]
        if r["bound"]=="exact": compare(value,r)
        else:
            require(value["value"]<=r["value"] and best and r["value"]<=best["value"],"False upper bound")
            if value["value"]==best["value"]: ties += 1
        if best is None or value["value"]>best["value"]: best = value
    compare([it["line"][0],it["score"]],[best["action"],best["value"]])
    return ties


def selected(ps,sweep):
    # A different depth can cause a different choice. Keep the ranking
    # at both achieved depths, even for the same pair seen at two paces.
    selected = {}
    for key in CONDITIONS:
        trials = {a:load(sweep,key,a) for a in (CONTROL,*ARMS)}
        for k,r in trials[CONTROL].items():
            if "line" not in r: continue
            if key!="rook" and all(trials[a][k]["line"][0]==r["line"][0] and
                                  trials[a][k]["depth"]==r["depth"] for a in ARMS): continue
            p = ps[key][k]
            item = selected.setdefault(sha(p),dict(position=p,rows={}))
            for a,rs in trials.items():
                q = rs[k]
                item["rows"]["/".join((key,k,a))] = q
    return selected


def compare_searches(rs,truth):
    counts = dict(tables=0,rows=0,ties=0)
    maxima = []
    for table in truth["tables"]:
        v = max(v["value"] for v in table)
        maxima.append(dict(value=int(v),leaders=[notation(t["action"]) for t in table if t["value"]==v]))
    choices = {}
    for name,r in rs.items():
        compare(r["depth"],len(r["iterations"]))
        require(r["depth"]<=truth["depth"],"Too few exact comparisons")
        for i,it in enumerate(r["iterations"]):
            table = r["tables"][i]
            counts["ties"] += verify(table,it,truth["tables"][i])
            counts["tables"] += 1
            counts["rows"] += len(table)
        a = r["line"][0]
        values = [next(t["value"] for t in tab if primary(t["action"])==primary(a)) for tab in truth["tables"]]
        choices[name] = dict(move=notation(a),depth=r["depth"],values=list(map(int,values)))
    return dict(checks=counts,depth=truth["depth"],exact=sha(truth),work=truth["resolutions"],
                leaders=maxima,choices=choices)


def collect(base,baseline,corner,public,sweep,out,batch=0):
    info = checked(base)
    compare(read(PREVIOUS)["source"],info["source"])
    ps,groups = positions(baseline,corner,public)
    index = read(sweep/"index.json")
    compare(index["cases"],{k:sha(v) for k,v in ps.items()})
    compare(info["source"],index["arms"]["parent"])
    changed = selected(ps,sweep)
    out.mkdir(exist_ok=True)
    cases = {}
    attempted = 0
    for k,t in changed.items():
        p,rs = t["position"],t["rows"]
        depth = max(r["depth"] for r in rs.values())
        cache = out/(sha([k,depth,info["drivers"]["checks"]["binary"]])+".json")
        if cache.exists():
            truth = read(cache)
        else:
            if batch and attempted>=batch:
                print("Paused between complete comparisons",len(cases),len(changed),flush=True)
                return
            truth = untimed(base,p,depth,True)
            attempted += 1
            save(cache,truth)
        compare(depth,truth["depth"])
        cases[k] = compare_searches(rs,truth)
        print(len(cases),len(changed),next(iter(rs)),depth,truth["resolutions"],flush=True)
    total = {k:sum(t["checks"][k] for t in cases.values()) for k in ("tables","rows","ties")}
    work = sum(t["work"] for t in cases.values())
    record = dict(script=digest(Path(__file__)),index=sha(index),source=info["source"],cases=cases,total=total,work=work)
    save(out/"ranks.json",record)
    return record


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("base","baseline","corner","public","sweep","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--batch",type=int,default=0,help="Limit new searches, then resume using the same output folder")
    args = parser.parse_args()
    report = collect(*(getattr(args,k).resolve() for k in keys),batch=args.batch)
    if report: print(report["total"])

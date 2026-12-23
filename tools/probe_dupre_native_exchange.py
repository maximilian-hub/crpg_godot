"""Can changing only the choice among exact ties repair these horizon misses?"""
import argparse
import json
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import COVERAGE, OPENINGS, complete, notation, request
from dupre_native_exchange import EX, MODES, inputs, query, search_chunks
from dupre_supplement import digest, read, require, sha
from run_dupre_native_exchange import protocol


def scores(table):
    require(all(r["bound"]=="exact" for r in table),"Cannot rank a bound")
    result = {notation(r["action"]):int(r["value"]) for r in table}
    require(len(result)==len(table)>0,"Expected unique Classic moves")
    return result


def tied(table,selected,longer):
    values = scores(table)
    compare(sorted(values),sorted(longer))
    leaders = [k for k,v in values.items() if v==max(values.values())]
    compare(selected,leaders[0])
    high = max(longer.values())
    return dict(selected=selected,ties=len(leaders),gap=high-longer[selected],
                best_gap=high-max(longer[k] for k in leaders),
                worst_gap=high-min(longer[k] for k in leaders))


def summary(rows):
    # Bounds on the utility of *any* tie breaker, with hindsight. Include
    # the risk of losing a correct decision when changing a tied incumbent.
    return dict(count=len(rows),multiple=sum(r["ties"]>1 for r in rows),
                missed=sum(r["gap"]>0 for r in rows),
                repairable=sum(r["gap"]>0 and r["best_gap"]==0 for r in rows),
                at_risk=sum(r["gap"]==0 and r["worst_gap"]>0 for r in rows),
                gap=sum(r["gap"] for r in rows),minimum=sum(r["best_gap"] for r in rows))


def probe(previous,verified,out):
    out.mkdir(parents=True)
    boards = inputs(previous)
    evidence = read(EX/"checks.json")
    compare(evidence,read(verified/"checks.json"))
    compare(evidence["protocol"],protocol(boards))
    compare(read(verified/"builds.json")["checks"]["binary"],digest(verified/"checks"))
    ref = evidence["paired"]["children"]
    tasks = [query(v["id"],v["position"],0) for v in read(verified/"opening_roots/grade.out")]
    compare(ref["inputs"],sha(tasks))
    kids = search_chunks(previous/"checks",[dict(request(t["id"],t["position"]),exact=True) for t in tasks])
    compare(ref["reference"],sha(kids))
    saved = read(verified/"children.json")
    compare(ref["comparisons"],sha(saved))
    groups = {}
    for d in (3,4):
        rows = []
        for t,s,r in zip(tasks,kids,[r for r in saved if r["depth"]==d]):
            compare(t["id"],r["id"])
            row = tied(s["tables"][d-1],r["picks"][0][0],scores(s["tables"][-1]))
            compare(row["gap"],r["best"]-r["picks"][0][1])
            rows.append(dict(id=t["id"],**row))
        groups[str(d)] = dict(summary=summary(rows),rows=rows)
        print(d,summary(rows),flush=True)
    reports = {}
    for name in OPENINGS:
        prior = read(COVERAGE/"checks.json")["openings"]["boards"][name]["roots"]
        longer = {k:v[1] for k,v in prior.items()}
        batch = [dict(query(name,boards[name],m),exact=True) for m in MODES]
        reports[name] = {}
        for m,s in zip(MODES,search_chunks(verified/"checks",batch,1)):
            require(complete(s,5),"Incomplete root table")
            roots = evidence["preflight"]["arms"][str(m)]["openings"][name]
            rows = [tied(table,r["line"][0],longer) for table,r in zip(s["tables"][2:],roots)]
            compare([r["gap"] for r in roots],[r["gap"] for r in rows])
            reports[name][str(m)] = rows
            print(name,m,rows[-1],flush=True)
    result = dict(source=digest(Path(__file__)),checks=digest(EX/"checks.json"),children=groups,roots=reports)
    (out/"ties.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for flag in ("coverage","verified","out"):
        ap.add_argument("--"+flag,required=True,type=Path)
    args = ap.parse_args()
    probe(args.coverage.resolve(),args.verified.resolve(),args.out.resolve())

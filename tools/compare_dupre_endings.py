"""Score the usual heuristic searches against independently solved choices."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_horizon import layout
from check_dupre_ending_trial import ARCHIVE as CONTROL,identify
from check_dupre_endings import ARCHIVE as RULES,ROOT,scan,table,verified
from check_dupre_extended_depth import audit
from check_dupre_horizon import ARCHIVE as CAPACITY
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_grants import name
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
from run_dupre_extended_depth import ARMS,SAMPLE

ARCHIVE = ROOT/"comparison.json"


def original_jobs(book,solver,cases):
    cert = verified(book,solver)
    cells = table(solver/"classic.bin")
    jobs = list(scan(cells,cert))
    compare(read(RULES)["jobs"],sha(jobs))
    roots = read(cases/"roots.json")
    compare(read(CONTROL)["sample"]["moves"],sha(roots))
    compare(list(roots),[v["id"] for v in jobs])
    study = {q["id"]:q["position"] for q in jobs if q["id"].endswith(".0")}
    compare(len(jobs),2*len(study))
    return study,roots


def records(book,higher,study):
    compare(layout(higher,book),read(CAPACITY)["build"])
    budget = read(SAMPLE)["budget"]
    engines = {"current":players(book)[0],"extended":higher/"engine"}
    answers = {k:{} for k in study}
    for label,n in ARMS.items():
        jobs = [request(k,p,n,budget) for k,p in study.items()]
        for k,r in zip(study,run(engines[label],jobs)): answers[k][label] = r
    return budget,answers


def verdict(q,score,options):
    move = q["line"][0]
    chosen, = [v for a,v in options if a==move]
    goal = identify(score)
    earned = identify(chosen)
    require(not (goal=="hold" and chosen>0 or goal=="loss" and chosen>=0),"Inconsistent score")
    if q["verification"] not in ("none","rejected"):
        require(0<chosen<=len(q["line"]) and q["value"]==1_000_000-len(q["line"]),
                "False victory claim")
    best = [name(a) for a,v in options if score==v]
    require(best,"Missing optimal route")
    return dict(move=name(move),achieved=chosen,kept=goal==earned,best=chosen==score,
                claimed=q["verification"],status=q["status"],line=len(q["line"]),
                value=q["value"],depth=q["depth"],stop=q["stop"],work=q["resolutions"])


def summary(rows):
    result = {}
    for arm in ARMS:
        moves = [r["search"][arm] for r in rows]
        def category(key):
            parts = [r["search"][arm] for r in rows if identify(r["truth"])==key]
            return dict(n=len(parts),best=sum(v["best"] for v in parts),kept=sum(v["kept"] for v in parts),
                        outcomes=Counter(identify(v["achieved"]) for v in parts))
        result[arm] = dict(n=len(moves),best=sum(v["best"] for v in moves),kept=sum(v["kept"] for v in moves),
                work=sum(v["work"] for v in moves),depths=Counter(str(v["depth"]) for v in moves),
                stops=Counter(v["stop"] or v["claimed"] for v in moves),
                goals={k:category(k) for k in ("win","loss","hold")})
    pairs = [(v["search"]["current"],v["search"]["extended"]) for v in rows]
    return dict(result,different=sum(a["move"]!=b["move"] for a,b in pairs),
                gained=sum(a["kept"]<b["kept"] for a,b in pairs),lost=sum(a["kept"]>b["kept"] for a,b in pairs),
                gain_optimal=sum(a["best"]<b["best"] for a,b in pairs),loss_optimal=sum(a["best"]>b["best"] for a,b in pairs))


def compare_search(godot,book,higher,source,cases,out):
    study,roots = original_jobs(book,source,cases)
    truth = read(RULES)["tests"]
    budget,forecasts = records(book,higher,study)
    rows = {}
    for k,arms in forecasts.items():
        score = truth[k]["distance"]
        reviews = {arm:verdict(r,score,roots[k]) for arm,r in arms.items()}
        rows[k] = dict(truth=score,best=truth[k]["optimal"],search=reviews)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        _,checks = audit(godot,Path(temp),dict(endings=study),forecasts)
    return dict(controls=digest(CONTROL),script=digest(Path(__file__)),capacity=digest(CAPACITY),budget=budget,
                inputs=sha(study),results=sha(forecasts),cases=rows,summary=summary(rows.values()),**checks)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","higher","source","cases","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = compare_search(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,result)
    print(result["summary"])

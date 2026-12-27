"""Measure the cost of preserving both the forecast and the submitted response."""
import argparse
from itertools import permutations
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_advanced import calculate, key, starts, verify
from check_dupre_native import compare
from dupre_advanced import ROOT
from dupre_advanced_cases import load, groups
from dupre_advanced_replay import proofs, safety
from dupre_grants import name
from dupre_match_safety import first
from dupre_supplement import digest, read, require, save, sha
from time_dupre_cost import LIMIT, timed

PLAN = ROOT/"speed.json"
ARCHIVE = ROOT/"speed-checked.json"
ARMS = ("openings","speed","advanced")
ORDERS = tuple(permutations(ARMS))


def questions():
    return {str(d)+"/"+q["id"]:dict(q,depth=d,work=LIMIT if d==7 else q["work"])
            for q in load()["work"] for d in (5,7)}


def compare_decisions(q,results,boards):
    rows = {}
    for label,r,child in zip(ARMS,results,boards):
        rows[label] = dict(depth=r["depth"],status=r["status"],verification=r["verification"],
                        value=r["value"],move=name(r["line"][0]),work=r["resolutions"],child=sha(child),
                        lines=sha([[it["score"],it["line"]] for it in r["iterations"]]))
    reason = ""
    if any(r["verification"]!="none" for r in results): reason = "proof"
    elif any(r["status"]!="completed" or r["depth"]!=q["depth"] or r["stop"] for r in results):
        reason = "incomplete"
    elif len({row["lines"] for row in rows.values()})>1: reason = "line"
    elif len({row["child"] for row in rows.values()})>1: reason = "answer"
    return dict(excluded=reason,results=rows)


def prepare(godot,table,jobs,engines,out):
    versions,positions,raw = {},{},{}
    for label,exe in engines.items():
        rows = raw[label] = dict(zip(jobs,calculate(exe,list(jobs.values()),out,"work")))
        require(all(r["status"]!="unsupported" and r["line"] for r in rows.values()),"Missing result")
        control = label!="advanced"
        claims = proofs(godot,out,table,jobs,rows,control=control)
        with TemporaryDirectory(dir=out) as tmp:
            _,info,children = (first if control else safety)(godot,Path(tmp),starts(jobs,rows))
        positions[label] = {k:children[key(q,rows[k])] for k,q in jobs.items()}
        versions[label] = dict(answers=sha(rows),claims=claims,safety=info)
    cases = {}
    for k,q in jobs.items():
        cases[k] = compare_decisions(q,[raw[v][k] for v in ARMS],[positions[v][k] for v in ARMS])
    blocks = {}
    for d in ("5","7"):
        for group,keys in groups().items():
            sample = [d+"/"+k for k in keys if not cases[d+"/"+k]["excluded"]]
            if sample: blocks[d+"/"+group] = sample
    print("Matched", {k:len(v) for k,v in blocks.items()},flush=True)
    expected = {k:{a:[sha([raw[a][h] for h in keys]),sum(raw[a][h]["resolutions"] for h in keys)]
                   for a in ARMS} for k,keys in blocks.items()}
    return dict(versions=versions,cases=cases,blocks=blocks,expected=expected)


def order(blocks):
    labels = list(blocks)
    require(labels,"No equivalent decisions")
    for i in range(len(ORDERS)):
        j = (i*3)%len(labels)
        cycle = labels[j:]+labels[:j]
        if i%2: cycle.reverse()
        for label in cycle:
            for arm in ORDERS[(i+labels.index(label))%len(ORDERS)]: yield i,label,arm


def results(rows,block):
    answer = {}
    for d in ("5","7"):
        keys = [label for label in block if label.startswith(d+"/")]
        require(keys,"Missing horizon")
        data = {}
        for arm in ARMS:
            by_round = [[r for r in rows if r["arm"]==arm and r["cycle"]==i and r["group"] in keys]
                        for i in range(len(ORDERS))]
            for v in by_round: compare(set(keys),{r["group"] for r in v})
            costs = {k:[sum(r[k] for r in v) for v in by_round] for k in ("cpu","elapsed","transitions")}
            compare(1,len(set(costs["transitions"])))
            stats = data[arm] = dict(costs,median_cpu=median(costs["cpu"]),median_elapsed=median(costs["elapsed"]))
            stats["faster"] = sum(x<y for x,y in zip(costs["cpu"],data[ARMS[0]]["cpu"]))
        answer[d] = dict(matched=sum(len(block[k]) for k in keys),summary=data)
    return answer


def evaluate(godot,book,table,reference,build,out,*,measure):
    out.mkdir(exist_ok=True)
    engine,_,version = players(book)
    engines = dict(openings=engine/"checks",speed=reference/"both/checks",advanced=build/"engine/checks")
    jobs = questions()
    compare(114,len(jobs))
    header = dict(book=version["source"],trial=verify(book,table,reference,build),plan=digest(PLAN),
                  evaluator=digest(Path(__file__)),drivers={k:digest(v) for k,v in engines.items()},inputs=sha(jobs))
    seal = out/"selection.json"
    if not measure:
        data = prepare(godot,table,jobs,engines,out)
        save(seal,dict(header=header,**data))
        return
    selection = read(seal)
    compare(header,selection["header"])
    series = []
    proof = digest(seal)
    blocks = selection["blocks"]
    for i,key,arm in order(blocks):
        tasks = [jobs[h] for h in blocks[key]]
        path = out/("-".join([str(i),key.replace("/","-"),arm])+".json")
        if not path.exists():
            probe = timed(engines[arm],tasks)
            save(path,dict(probe,cycle=i,group=key,arm=arm,selection=proof))
        row = read(path)
        compare([i,key,arm,proof],[row[v] for v in ("cycle","group","arm","selection")])
        compare(selection["expected"][key][arm],[row["results"],row["transitions"]])
        require(min(row["elapsed"],row["cpu"])>0,"Invalid timing")
        series.append(row)
        print(i,key,arm,row["cpu"],row["elapsed"],flush=True)
    data = results(series,blocks)
    save(out/ARCHIVE.name,dict(**selection,runs=series,summary=data))
    print({d:[v["matched"],[r["median_cpu"] for r in v["summary"].values()]] for d,v in data.items()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","table","reference","build","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--measure",action="store_true",help="Time the decisions selected by an earlier untimed run")
    args = cli.parse_args()
    evaluate(*(getattr(args,k).resolve() for k in keys),measure=args.measure)

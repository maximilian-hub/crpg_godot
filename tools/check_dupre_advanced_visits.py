"""Compare identical searches with and without a prior visit on the historical panels."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_advanced import calculate, key, starts
from check_dupre_advanced_targets import CAP, engine, inspect_pair
from check_dupre_late_memory import ARCHIVE as LATE
from check_dupre_native import compare
from dupre_advanced import ROOT
from dupre_advanced_budget import settings
from dupre_advanced_replay import proofs, safety
from dupre_advanced_visits import ARCHIVE as SOURCE, PAWN, load
from dupre_grants import name
from dupre_loops import counts, frequency, signature
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"visits-checked.json"


def requests(panels):
    # Preserve both real work cuts. The additional Maximum pass uses the
    # longest observed history per board, breaking ties by the first sample.
    chosen = {}
    jobs,links = {},{}
    def submit(panel,label,pair,mode):
        keys = []
        for q in pair:
            spec = dict(q,**settings()[mode])
            if mode=="maximum": spec["work"] = CAP
            spec["id"] = sha(dict(spec,id=""))
            compare(spec,jobs.setdefault(spec["id"],spec))
            keys.append(spec["id"])
        links.setdefault(panel,{})[label] = keys
    for source,rows in panels.items():
        for k,pair in rows.items():
            submit(source,k,pair,"balanced")
            tag = signature(pair[0]["position"])
            if tag not in chosen or len(pair[1]["tried"])>len(chosen[tag][1][1]["tried"]):
                chosen[tag] = source+"/"+k,pair
    for label,pair in chosen.values(): submit("maximum",label,pair,"maximum")
    compare([310,32,38],list(map(len,links.values())))
    return jobs,links


def observed(q,r,history,risks,boards):
    move = r["line"][0]
    h = key(q,r)
    return dict(move=name(move),action=sha(move),board=sha(boards[h]),value=r["value"],depth=r["depth"],
                visits=frequency(history,move),selection=r["status"],verified=r["verification"],
                work=r["resolutions"],stop=r["stop"] or r["status"],risks=risks[h])


def inspect(jobs,answers,links,risks,boards,*,confirmed=False):
    old = read(LATE)
    summary,pairs,tests,changes,selected,alerts = {},{},{},{},{},{}
    for panel,rows in links.items():
        subset = []
        for label,(a,b) in rows.items():
            p = jobs[b]["position"]
            parent = signature(p)
            history = jobs[b]["tried"]
            inspect_pair(answers[a],answers[b],history,confirmed=confirmed)
            x,y = (observed(jobs[k],answers[k],history,risks,boards) for k in (a,b))
            item = dict(position=parent,actor=p["current_turn"],players=dict(prior=x,experiment=y))
            compare(item,tests.setdefault(b,item))
            subset.append(item)
            issues = []
            if x["depth"]>y["depth"]: issues.append("depth")
            if x["risks"]["safe"]>y["risks"]["safe"]: issues.append("unsafe")
            if x["risks"]["hp"]>y["risks"]["hp"]: issues.append("hp")
            if x["risks"]["winner"]==item["actor"]!=y["risks"]["winner"]: issues.append("win")
            if panel!="maximum":
                prev = old["cases"][old["panels"][panel]["tests"][label]]
                if y["depth"]<prev["players"]["experiment"]["depth"]: issues.append("earlier")
                if label==PAWN and y["move"]!="e3e2": issues.append("pawn")
            if issues: alerts[panel+"/"+label] = issues
            if x["action"]!=y["action"]:
                h = sha([parent,x["action"],y["action"]])
                picked = changes.setdefault(h,dict(item,request=b,samples=[]))
                picked["samples"].append(panel+"/"+label)
                for k in (a,b):
                    child = boards[key(jobs[k],answers[k])]
                    selected[sha(child)] = child
        summary[panel] = dict(counts(subset),actions=sum(
            v["players"]["prior"]["action"]!=v["players"]["experiment"]["action"] for v in subset))
        print(panel,summary[panel],flush=True)
        pairs[panel] = {label:pair[1] for label,pair in rows.items()}
    return dict(summary=summary,tests=tests,samples=pairs,changed=changes,alerts=alerts),selected


def review(godot,book,table,build,out):
    version = engine(book,table,build)
    require("memory" in version["components"],"Missing revisit ordering")
    jobs,links = requests(load())
    out.mkdir(exist_ok=True)
    answers = dict(zip(jobs,calculate(build/"engine/checks",list(jobs.values()),out,"work")))
    require(all(r.get("depth",0)>0 for r in answers.values()),"Missing comparison")
    compare(len(jobs),len(answers))
    claims = proofs(godot,out,table,jobs,answers)
    risks,coverage,boards = safety(godot,out,starts(jobs,answers))
    report,selected = inspect(jobs,answers,links,risks,boards,confirmed="confirmed" in version["components"])
    if "confirmed" in version["components"]:
        cases = [r["variation"] for r in answers.values() if "variation" in r]
        report["confirmation"] = dict(attempts=len(cases),budget_stops=sum(v["limited"] for v in cases),
                                      probes=sum(v["probes"] for v in cases),changes=sum(v["changed"] for v in cases),
                                      work=sum(v["work"] for v in cases))
    save(out/"positions.json",selected)
    record = dict(report,study=version,method=digest(Path(__file__)),fixture=digest(SOURCE),
                  claims=claims,safety=coverage,positions=sha(selected),questions=sha(jobs),
                  requests=len(jobs),outputs=sha(answers))
    save(out/ARCHIVE.name,record)
    print("Distinct changes",len(report["changed"]),"alerts",
          Counter(x for issues in report["alerts"].values() for x in issues),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("godot","book","table","build","out")
    for argument in names: parser.add_argument("--"+argument,type=Path,required=True)
    args = parser.parse_args()
    review(*(getattr(args,n).resolve() for n in names))

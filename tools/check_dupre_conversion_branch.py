"""Decompose the ten-ply question by every legal action and prompt at White 95."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import analyze, layout, verify
from check_dupre_conversion import ARCHIVE as STUDY, GAMES, outcomes, records
from check_dupre_native import compare
from check_dupre_split_escape import actions
from dupre_grants import name
from dupre_proofs import JUDGE, goal
from dupre_supplement import digest, read, require, runtime, save, sha

PLAN = STUDY.parent/"branch.json"
ARCHIVE = STUDY.parent/"branch-checked.json"


def roots(godot,played,out):
    turns = records(played,GAMES)
    p = turns[93]["settled"]
    compare(["white","e3e2"],[p["current_turn"],name(turns[93]["played"])])
    with TemporaryDirectory(dir=out) as tmp:
        table = actions(godot,Path(tmp)/"all",{"choice":p})["choice"]
    cases,boards = {},{}
    for i,step in enumerate(table):
        a = step["command"]["action"]
        for path,child in outcomes(step):
            require(not child["battle"]["over"] and child["current_turn"]=="black","Unexpected immediate result")
            k = sha([i,path])
            require(k not in boards,"Duplicate continuation")
            cases[k] = dict(move=name(a),choices=list(path),board=sha(child),king=a["from"]==[5,5])
            boards[k] = child
    compare([40,49],[len(table),len(cases)])
    return sha(table),cases,boards


def efforts(solver,out,boards,cases):
    marks = {}
    for n in (250000,2000000,10000000):
        remaining = [k for k in cases if k not in marks or marks[k]["status"]=="limit"]
        if n==10000000: remaining.sort(key=lambda k:not cases[k]["king"])
        for i,k in enumerate(remaining):
            if n!=250000 and any(v["status"]=="survives" for v in marks.values()): break
            q = goal(boards[k],"black",True,9,limit=n)
            code = sha([k,q,digest(solver/"analysis")])
            path = out/(code+".json")
            if not path.exists():
                r = analyze(solver/"analysis",{k:q})[k]
                save(path,dict(code=code,attempt=r["status"],work=r["work"],answer=sha(r),
                               commands=sum(max(1,-i) for i in r["tokens"])))
            info = read(path)
            compare(code,info["code"])
            marks[k] = dict(status=info["attempt"],answer=info["answer"],commands=info["commands"],
                            work=info["work"],limit=n)
            if n>250000: print(i+1,len(remaining),cases[k]["move"],info["attempt"],flush=True)
        print(n,dict(Counter(v["status"] for v in marks.values())),flush=True)
    return marks


def evidence(godot,solver,out,boards,cases,marks):
    holds = sorted((k for k,v in marks.items() if v["status"]=="survives"),key=lambda k:marks[k]["commands"])
    if holds: selected = holds[:1]
    elif all(v["status"]=="won" for v in marks.values()): selected = list(marks)
    else: selected = []
    proofs = {}
    checked = out/"verified"
    checked.mkdir(exist_ok=True)
    code = [digest(godot),runtime(),digest(JUDGE),digest(Path(__file__)),digest(solver/"instrumented")]
    for k in selected:
        m = marks[k]
        q = {k:goal(boards[k],"black",True,9,limit=m["limit"])}
        path = checked/(sha([code,q,m])+".json")
        if path.exists():
            item = read(path)
            compare([k,sha(item["proof"])],[item["key"],item["digest"]])
            proofs[k] = item["proof"]
            continue
        print("Checking",cases[k]["move"],m["commands"],flush=True)
        answers = analyze(solver/"analysis",q)
        compare(m["answer"],sha(answers[k]))
        compare(answers,analyze(solver/"instrumented",q))
        with TemporaryDirectory(dir=out) as tmp:
            proof = verify(godot,Path(tmp)/"rules",q,answers)[k]
        compare(m["commands"],proof["summary"]["actions"]+proof["summary"]["prompts"])
        proofs[k] = dict(status=answers[k]["status"],certificate=sha(proof),summary=proof["summary"])
        save(path,dict(key=k,proof=proofs[k],digest=sha(proofs[k])))
    compare(code[1],runtime())
    return proofs


def run(godot,finder,solver,played,out):
    version = layout(finder,solver)
    out.mkdir(exist_ok=True)
    source,cases,boards = roots(godot,played,out)
    marks = efforts(solver,out,boards,cases)
    proofs = evidence(godot,solver,out,boards,cases,marks)
    previous = read(STUDY)
    compare("open",previous["cases"]["95"]["status"])
    compare(list(previous["promotion"]["answers"]),list(cases))
    for k,t in cases.items():
        r = previous["promotion"]["answers"][k]
        for f in ("move","choices","board"): compare(r[f],t[f])
    state = "open"
    if any(p["status"]=="survives" for p in proofs.values()): state = "survives"
    elif set(proofs)==set(cases) and all(p["status"]=="won" for p in proofs.values()): state = "won"
    data = dict(study=digest(STUDY),plan=digest(PLAN),script=digest(Path(__file__)),version=version["version"],
                command_tree=source,cases=cases,screen=marks,verified=proofs,status=state)
    save(out/ARCHIVE.name,data)
    print(state,len(proofs))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","finder","solver","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    run(*(getattr(args,k).resolve() for k in keys))

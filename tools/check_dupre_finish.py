"""Verify early stopping after a real opponent reply. Include every clock read in the proof."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from build_dupre_engine import CORE, SRC, checked, compile_driver
from check_dupre_native import compare
from dupre_deeper import ROOT as PAST, apply
from dupre_deeper_order import long_jobs, run, trial
from dupre_engine_baseline import verified
from dupre_engine_cases import group, resource
from dupre_finish import JUDGE, PUBLIC, ROOT, controls, evaluate, public, queen
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from time_dupre_minotaur import LINES

REFERENCE = ROOT.parent/"minotaur/search.json"
BEFORE = ROOT.parent/"reserve/checks.json"
TICKS = PAST/"ticks.patch"
INTERRUPT = ROOT/"interrupt.cpp"


def sources():
    paths = [ROOT/"protocol.json",ROOT/"terminal.json",Path(__file__),Path("tools/dupre_finish.py"),
             INTERRUPT,JUDGE,LINES,TICKS,REFERENCE,BEFORE]
    return {resource(p):digest(p) for p in paths}


def faults(out,tests):
    source = out/"src"
    shutil.copytree(SRC,source)
    apply(source,TICKS)
    files = ["-I",source,*(source/f for f in CORE if f not in ("search.cpp","search_wire.cpp")),INTERRUPT]
    exe,compiler = compile_driver(out,True,sources=files,name="interrupt")
    save(out/"interrupt.json",tests)
    proc = subprocess.run([exe],input=json.dumps(tests),text=True,capture_output=True,timeout=240)
    require(not proc.returncode and not proc.stderr,str((proc.returncode,proc.stderr[-1200:])))
    counts = json.loads(proc.stdout)
    compare([11,6,149],[counts[k] for k in ("positions","false_lines","adversarial")])
    require(counts["cancel"]==counts["clock"]+11 and counts["work"]>0,"Missing interrupts")
    return dict(inputs=sha(tests),compiler=compiler["compiler"],flags=compiler["flags"],counts=counts)


def speculative(p,x):
    """Give the verifier a legal winning line even on a refuted position."""
    actor = p["current_turn"]
    alt = "black" if actor=="white" else "white"
    r = next(r for r in x["replies"] if r["wins"])
    return [dict(action=dict(v,color=c)) for v,c in zip([x["first"],r["reply"],r["wins"][0]],[actor,alt,actor])]


def exercise(godot,out,engine,guard,inputs):
    tests = [request(k,p,5) for k,p in inputs.items()]
    results = run_search(engine/"checks",tests)
    compare(results,run_search(guard/"checks",tests))
    save(out/"cases.json",results)
    check,alt,debug,lines = [],[],[],{}
    for (k,p),r in zip(inputs.items(),results):
        v = r["verification"]
        prefix = k.split(".")[0]
        if prefix in ("knight","grant","promote"):
            compare(["none",5],[v,r["depth"]])
            require("proof" not in r and "verified_replies" not in r,k)
            if prefix!="knight":
                compare(999997.0,r["value"],k)
                require(r["policy_choices"] or r["promotion_work"]["prompts"],k)
            alt.append(dict(id=k,position=p,move=queen(p)))
        elif prefix=="retained": compare(["retained_win",2],[v,r["depth"]])
        else:
            compare("reply_win",v,k)
            check.append(dict(id=k,position=p,move=r["line"][0]))
            debug.append(dict(position=p))
        for it in r["iterations"]:
            name = sha([p,it["line"],it["score"]])
            lines[name] = dict(id=name,position=p,moves=it["line"],cost=50)
    oracle = group(godot,out/"independent",check+alt,resource(JUDGE))
    by_id = {r["id"]:r for r in oracle}
    compare(len(check+alt),len(by_id))
    evidence = {}
    for (k,p),r in zip(inputs.items(),results):
        if r["verification"]=="reply_win":
            q = by_id[k]
            cost = evaluate(r,q)
            evidence[k] = dict(replies=len(q["replies"]),terminal=sum(w["finish"] is None for w in r["proof"]),
                              steps=cost,work=r["resolutions"],search=r["iterations"][-1]["resolutions"],
                              move=notation(r["line"][0]),proof=sha(r["proof"]))
    for a in alt:
        k = a["id"]
        x = by_id[k]
        problem, = [r for r in x["replies"] if not r["wins"]]
        compare("normal" if k.startswith("knight") else "pending",problem["result"])
        debug.append(dict(position=a["position"],speculative=speculative(a["position"],x)))
    verdict = group(godot,out/"lines",list(lines.values()),resource(LINES))
    scores = {sha([p,it["line"],it["score"]]):it["score"] for p,r in zip(inputs.values(),results)
              for it in r["iterations"]}
    for t in verdict:
        compare([int(scores[t["id"]]),len(lines[t["id"]]["moves"])],[t["score"],len(t["turns"])])
    exact_jobs = [dict(request(k,inputs[k],4),exact=True) for k in evidence if k!=PUBLIC]
    exact = run_search(engine/"checks",exact_jobs)
    compare(exact,run_search(guard/"checks",exact_jobs))
    for r in exact:
        compare([4,999997.0,"none"],[r["depth"],r["value"],r["verification"]])
        require(all(x["bound"]=="exact" for tab in r["tables"] for x in tab),"Inexact comparison")
    return dict(boards=sha(inputs),answers=sha(results),proofs=evidence,oracle=sha(oracle),
                resolutions=sum(x["work"] for x in oracle),exact=sha(exact),diagnostics=len(exact),
                adversaries=[t["id"] for t in alt],interruptions=faults(out,debug),
                replay=dict(lines=len(verdict),actions=sum(len(r["turns"]) for r in verdict),transcript=sha(verdict)))


def regression(out,boards,engine,before,inputs,proofs):
    prior = read(REFERENCE)
    cases = {}
    for name in ("five",*TARGETS):
        def play(folder):
            if name=="five": return trial(folder/"checks",boards)
            jobs = [dict(t,target=TARGETS[name]) for t in long_jobs(boards)]
            return dict(zip((j["id"] for j in jobs),run(folder,jobs)))
        old = play(before)
        new = play(engine)
        save(out/(name+".json"),new)
        baseline = prior["five"] if name=="five" else prior["profiles"][name]
        compare(baseline["results"],sha(old))
        compare(sorted(old),sorted(new))
        changed = {}
        for k,r in new.items():
            base = old[k]
            if base==r: continue
            require(k in proofs and name=="five" and inputs[k]==boards[k],"Changed "+k)
            compare(base["iterations"][:3],r["iterations"])
            compare(base["tables"][:3],r["tables"])
            compare([base["value"],base["line"]],[r["value"],r["line"]])
            compare(proofs[k]["proof"],sha(r["proof"]))
            changed[k] = dict(before=base["resolutions"],after=r["resolutions"])
        compare(["later.white","later.black"] if name=="five" else [],list(changed))
        cases[name] = dict(before=sha(old),after=sha(new),changed=changed,count=len(old))
    return cases


def check(godot,baseline,before,source,engine,guard,out):
    verified(baseline)
    info = checked(engine)
    compare(info["source"],checked(guard)["source"])
    compare(read(BEFORE)["source"],checked(before,source)["source"])
    require("-fsanitize=address,undefined" in checked(guard)["drivers"]["checks"]["flags"],"Missing guard")
    boards = read(baseline/"boards.json")
    out.mkdir()
    inputs = {**controls(),**{k:boards[k] for k in ("later.white","later.black")},
              PUBLIC:public(godot,out/"public",boards)}
    record = exercise(godot,out,engine,guard,inputs)
    record.update(source=info["source"],sources=sources(),baseline=regression(out,boards,engine,before,inputs,record["proofs"]))
    save(out/"checks.json",record)
    return record


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","before","source","engine","guard","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys))
    print(result["interruptions"]["counts"],result["replay"])

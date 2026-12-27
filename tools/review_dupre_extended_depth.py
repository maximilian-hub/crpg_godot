"""Independently reply to the changes in the longer depth study and verify pursuit claims."""
import argparse
from pathlib import Path

from check_dupre_extended_depth import ARCHIVE as SCREEN, validate
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_grants import replay
from dupre_native_coverage import request
from dupre_proofs import checked, goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from review_dupre_development import one_earlier
from run_dupre_extended_depth import ARMS, ROOT, collect

PLAN = ROOT/"response.json"
ARCHIVE = ROOT/"response-results.json"


def changes(screen):
    return {k:r["players"] for k,r in screen["tests"].items()
            if r["players"]["current"]["board"]!=r["players"]["extended"]["board"]}


def agreement(row,v):
    bound = row["bound"]
    require(bound in ("exact","upper","lower"),"Unknown bound")
    if bound=="exact": compare(row["value"],v)
    elif bound=="upper": require(v<=row["value"],"Reply outside upper bound")
    else: require(v>=row["value"],"Reply outside lower bound")
    return bound


def forecast(original,move,reply):
    require(original["depth"]>=3 and reply["depth"]>=3,"No common extended horizon")
    rows = []
    for i,it in enumerate(reply["iterations"][:original["depth"]-1]):
        row, = [r for r in original["tables"][i+1] if r["action"]==move]
        value = one_earlier(-it["score"])
        # A new root starts the frontier check at its own third ply.
        # Only the parent had that check at 1+2.
        check = agreement(row,value) if i!=1 else "different_frontier"
        rows.append(dict(depth=i+2,value=value,bound=check))
    return rows


def replies(trial,screen,positions,results,roots):
    lines,tests,answers = {},{},{}
    for k,opts in changes(screen).items():
        tests[k],answers[k] = {},{}
        for arm in ARMS:
            v = opts[arm]
            p = positions[v["board"]]
            require(not p["battle"]["over"] and p["current_turn"]!=v["actor"],"Expected independent reply")
            q = request("",p,13,work=6_000_000)
            q["id"] = sha(q)
            r, = run(trial/"engine",[q])
            fields = validate(p,r,13)
            require(fields["verification"]=="none","New win certificate needs independent review")
            raw = results[k][arm]
            compare(v["board"],sha([roots[k],raw["line"][0]]))
            history = forecast(results[k]["extended"],raw["line"][0],r)
            for it in r["iterations"]: lines[sha([p,it["score"],it["line"]])] = p,it,False
            answers[k][arm] = p,r
            tests[k][arm] = dict(move=v["move"],board=v["board"],reply=fields,common=history)
    return tests,answers,lines


def pursuit(godot,finder,out,answers):
    plan = read(PLAN)
    attempts,good,witness = {},{},{}
    for label in ("later.white","later.black"):
        for arm,(p,r) in answers[label].items():
            side = p["current_turn"]
            for win in (True,False):
                targets = plan["win"] if win else reversed(plan["survive"])
                claimant = side if win else label.split(".")[1]
                for d in targets:
                    key = "/".join([label,arm,"win" if win else "survive",str(d)])
                    line = r["iterations"][min(r["depth"],d-1)-1]["line"]
                    t = goal(p,claimant,win,d-1,limit=plan["limit"],guide=line[:d-1])
                    a = propose(finder,{key:t})[key]
                    attempts[key] = dict(status=a["status"],work=a["work"],tokens=len(a["tokens"]))
                    print(key,attempts[key],flush=True)
                    if a["status"]=="candidate":
                        good[key],witness[key] = t,a
                        break
    save(out/"attempts.json",attempts)
    save(out/"evidence.json",witness)
    proofs = verified(godot,out/"verify",good,witness) if good else {}
    for k,t in proofs.items():
        attempts[k].update(status="verified",proof=sha(t),summary=t["summary"])
    return attempts


def review(godot,baseline,book,trial,source,grade,finder,out):
    screen = read(SCREEN)
    positions = read(grade/"positions.json")
    compare(screen["positions"],sha(positions))
    compare(screen,read(grade/SCREEN.name))
    require((source/"complete.json").is_file(),"Missing original evidence")
    stamp,cases,results = collect(baseline,book,trial,source)
    compare(screen["source"],stamp)
    compare(sorted(changes(screen)),["later.black","later.white","passers.black","passers.white"])
    engine = checked(finder)
    out.mkdir()
    roots = {k:p for group in cases.values() for k,p in group.items()}
    tests,answers,lines = replies(trial,screen,positions,results,roots)
    summary = replay(godot,out,lines)
    attempts = pursuit(godot,finder,out,answers)
    return dict(study=digest(PLAN),screen=digest(SCREEN),review=digest(Path(__file__)),finder=engine,
                tests=tests,replay=summary,attempts=attempts)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","baseline","book","trial","source","grade","finder","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = review(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,result)
    print(result["replay"])

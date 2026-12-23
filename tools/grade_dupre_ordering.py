"""Independent checks for locked M5 ordering pilots. No search configuration here."""
import argparse
import json
from pathlib import Path
from statistics import median

from dupre_supplement import GRADER, digest, invoke, move, read, require, save, sha
from grade_dupre_challenger import compact, native
from grade_dupre_m4 import write_scorecard
from run_dupre_ordering import ARMS, HORIZONS, REFERENCE, committed, protocol
from run_dupre_planning_exam import engine, source


def targets():
    reference = read(REFERENCE)
    answers = {k:r["played"] for k,r in reference["uncapped"].items()}
    reply, = [r["line"] for k,r in reference["lines"].items() if k.startswith("uncapped.cannon158.")]
    answers["qb8"] = reply[-1]
    return answers


def verify(godot,out,folder,panel,runs):
    # Include even the fixed-work selections. Always grade from the actual
    # settled root including its prompts. The setup probe also checks choices
    # that look safe on the immediate reply but lose on the next one.
    checks, cannon = {}, {}
    for batch in runs.values():
        for r in batch:
            name = r["id"].split(".")[0]
            a = r["played"]
            key = sha([name,a])
            checks[key] = dict(id=key,category="queen20" if name=="wraith42" else "original",
                               position=panel[name]["position"],played=a)
            if name=="cannon158":
                require(not a["choices"],"Cannon proof requires an explicit prompt replay")
                cannon[key] = native(a)
    evidence = {r["id"]:r for r in invoke(godot,folder,"grade",list(checks.values()))}
    case, = [c for c in read(out/"fixtures/frozen.json")["cases"] if c["id"]=="cannon158"]
    fixture = folder/"study.json"
    save(fixture,dict(schema="crpg_dupre_fixed_work_fixture",position=panel["cannon158"]["position"],
                      source=dict(record=case["record"],frame=case["frame"]),study=source(case,None)["grader"]))
    for key,action in cannon.items():
        proof = engine(godot,folder,fixture,"previous-defense","--challenge="+json.dumps(action),"--all-answers=on")
        require(proof["status"] in ("refuted","holds all setups"),"Unresolved Cannon proof")
        evidence[key]["defense"] = proof
    return evidence


def summarize(r, target, evidence):
    name,arm = r["id"].split(".")
    s = r["search"]
    row = compact(r)
    key = sha([name,r["played"]])
    proof = evidence[key]
    goal = proof["safety"]=="HOLD" and proof["goal"]=="HOLD"
    if name=="cannon158":
        goal &= proof["defense"]["status"]=="holds all setups"
    completed = s["status"] in ("completed","last_completed")
    played = completed and r["played"]==target
    diagnostic = name=="wraith42"
    visits = []
    for v in s["root_visits"]:
        if v["action"]!=native(target): continue
        entry = {k:t for k,t in v.items() if k!="action"}
        for k in ("start_us","finish_us"):
            if k in entry: entry[k] += s["setup_us"]
        visits.append(entry)
    ready = None
    for it in s["iterations"]:
        a = dict(it["line"][0])
        sampled = a.pop("sampled")
        if not sampled and (a==target or a==r["played"]):
            require(any(v["action"]==native(a) and v["depth"]==it["depth"]
                        and v.get("bound")=="exact" and v["value"]==it["score"]
                        for v in s["root_visits"]),"Selected a bound")
        if not sampled and a==r["played"]:
            if ready is None: ready=it["ready_us"]
        else:
            # Don't credit a line subsequently displaced by the next iteration.
            ready = None
    if completed: require(ready is not None,"No completed forecast for played move")
    solved = None if diagnostic else completed and goal
    return dict(arm=arm,proof=key,goal=None if diagnostic else goal,solved=solved,
                target_played=played, safe=proof["safety"]=="HOLD",target_visits=visits,
                answer_us=ready if solved else None,ordering=s["sibling"],royal_hints=s["royal_hints"],**row)


def report(godot,out,folder):
    spec,panel,batches = committed(godot,out)
    folder.mkdir(parents=True)
    answers = targets()
    proofs = verify(godot,out,folder,panel,batches)
    cases = {k:[] for k in panel}
    values, by_arm = {}, {}
    for trial,batch in batches.items():
        for r in batch:
            name,arm = r["id"].split(".")
            row = summarize(r,answers[name],proofs)
            for it in row["iterations"]:
                key = (name,it["depth"])
                require(values.setdefault(key,it["score"])==it["score"],"Changing minimax value")
                identity = [it[k] for k in ("score","line","nodes","leaves","cutoffs","generated","ranked","resolutions")]
                require(by_arm.setdefault((key,arm),identity)==identity,"Non-deterministic iteration")
            cases[name].append(dict(trial=trial,**row))
    require(protocol(godot,panel)==spec,"Changed inputs or build during grading")
    data = dict(protocol=spec,commits={t:read(out/t/"commit.json") for t in batches},
                targets=answers,proofs=proofs,grader=digest(Path(__file__)),immediate=digest(Path(GRADER[6:])),
                cases=cases)
    write_scorecard(folder/"scorecard.json",data)
    for name,rows in cases.items():
        for arm in ARMS:
            relevant = [r for r in rows if r["arm"]==arm]
            full = relevant[-1]
            timed = [r for r in relevant if r["trial"].startswith("seven")]
            if name=="wraith42":
                print(name,arm,"diagnostic only",[(r["move"],r["safe"]) for r in timed])
                continue
            answers_us = [r["answer_us"] for r in timed if r["solved"]]
            print(name,arm,full["resolutions"],full["move"],round(full["elapsed_us"]/1e6,3),
                  len(answers_us),round(median(answers_us)/1e6,3) if answers_us else "-",
                  [(r["depth"],r["move"]) for r in timed])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    report(args.godot,args.out.resolve(),args.report.resolve())

"""Prove the actual setup and intervene with a different delaying reply after sealing."""
from pathlib import Path

from check_dupre_native import compare
from dupre_grants import LINES, advance, name
from dupre_native_coverage import route_key
from dupre_proofs import checked, goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from dupre_transfer_defense import SCRIPT, boards_after, choices, conditions, escapes
from find_dupre_plans import opposite
from time_dupre_combined import BATCHES, args_of, arguments, panels, start
from time_dupre_transfer import follow, seal

FILE = "defenses.json"


def relevant(exam):
    items = panels()
    root = {b:{k:exam["maximum",b][k] for k in items} for b in BATCHES}
    return items,root


def forecasts(godot,out,groups):
    # A grant belongs to the primary. Recreate every predicted board
    # with that choice, including the older, possibly refuted setup.
    cases = []
    for tag,c in groups.items():
        for key,moves in (("line",c["line"]),("previous",c["previous"]),("shallow",c["previous"][:1]),
                          ("committed",[c["actual"]])):
            if moves:
                cases.append(dict(id=tag+"."+key,position=c["before"],moves=moves,cost=50))
    results = {r["id"]:r for r in advance(godot,out,cases)}
    for tag,c in groups.items():
        r = results[tag+".committed"]
        compare(c["after"],r["position"])
        observed = [{k:v for k,v in a.items() if k!="searched"} for a in r["turns"][0]["answers"]]
        compare(c["choices"],observed)
    return results


def opening_questions(groups,db,steps):
    jobs = {}
    for tag,c in groups.items():
        p,q,d,line = c["before"],c["after"],c["depth"],c["line"]
        side = p["current_turn"]
        jobs[tag+".root"] = goal(p,side,True,d,limit=6_000_000,first=db[tag+".start"][0]["index"],guide=line)
        if not q["battle"]["over"]:
            jobs[tag+".played"] = goal(q,side,True,d-1,limit=6_000_000,guide=line[1:])
        if c["previous"] and c["previous"][0]!=c["actual"]:
            a = steps[tag+".shallow"]["position"]
            if not a["battle"]["over"]:
                jobs[tag+".different"] = goal(a,opposite(side),False,d-1,limit=2_000_000)
    return jobs


def review(godot,finder,exam,out):
    out.mkdir()
    items,records = relevant(exam)
    groups,keys = conditions(items,records)
    db = choices(godot,groups,out)
    trace = forecasts(godot,out,groups)
    questions = opening_questions(groups,db,trace)
    answers = propose(finder,questions)
    extra,proofs,replies,traces = escapes(finder,groups,db)
    questions.update(extra)
    answers.update(proofs)
    require(list(questions)==list(answers),"Missing strategy proposal")
    proposed = {k:r for k,r in answers.items() if r["status"]=="candidate"}
    tests = {k:questions[k] for k in proposed}
    judged = verified(godot,out/"verified",tests,proposed)
    decisions = {}
    for tag,c in groups.items():
        evidence = {}
        for kind in ("root","played","different","reply"):
            key = tag+"."+kind
            if key not in answers: continue
            r = answers[key]
            t = dict(status=r["status"],verified=key in judged,work=r["work"])
            if key in judged:
                summary = judged[key]["summary"]
                t.update(board=judged[key]["board"],leaves=summary["leaves"],latest=summary["latest"],
                         proof=sha(judged[key]))
                if kind=="root":
                    chosen, = summary["roots"]
                    compare(route_key(c["actual"])[:-1],route_key(chosen["action"])[:-1])
            evidence[kind] = t
        result = dict(case=c["id"],selected=name(c["actual"]),proof=evidence,
                      attempts=traces.get(tag,[]),response=replies.get(tag))
        if tag+".shallow" in trace: result.update(previous_result=trace[tag+".shallow"]["result"])
        decisions[tag] = result
    data = dict(script=digest(Path(__file__)),finder=checked(finder),oracle=digest(SCRIPT),replay=digest(LINES),
                decision_tool=digest(Path("tools/dupre_transfer_defense.py")),lookup=keys,decisions=decisions,
                inputs=sha(questions),proofs=sha(judged),verified=len(judged),trace=sha(trace),responses=sha(db))
    save(out/FILE,data)
    return data,trace


def play(godot,base,package,folder,baseline,corner,out,finder,grade):
    grade.mkdir()
    _,_,_,exam,_,meta = start(godot,base,package,folder,baseline,corner,out,rebuild=grade/"rebuild")
    data,_ = review(godot,finder,exam,grade/"decisions")
    seal(out,"resistance",data,True)
    boards = boards_after(data)
    print("Fresh alternatives",len(boards[BATCHES[0]]),"proofs",data["verified"],flush=True)
    follow(out,meta["builds"]["maximum"],panels(),boards,"spoiler",2,godot=godot)
    print("Interventions sealed",digest(out/"spoiler.json"))


if __name__=="__main__":
    parser = arguments(__doc__)
    for key in ("grade","finder"): parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    play(*args_of(args),args.finder.resolve(),args.grade.resolve())

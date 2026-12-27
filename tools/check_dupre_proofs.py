"""Require complete upper and lower bounds for the old six-action forecasts."""
import argparse
from pathlib import Path

from build_dupre_engine import checked as check_player
from check_dupre_native import compare
from check_dupre_planning import ARCHIVE as PLANS
from dupre_engine_advance import SCRIPT, advance
from dupre_engine_baseline import verified as check_baseline
from dupre_finish import controls
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_proofs import (FINDER, JUDGE, ROOT, checked, goal, judge, propose, question, verified)
from dupre_supplement import digest, read, require, save, sha

PROTOCOL = ROOT/"protocol.json"
PUBLIC = ("cannon158","quarterly100")
ARCHIVE = ROOT/"claims.json"


def sources():
    paths = [FINDER,JUDGE,SCRIPT,PROTOCOL,PLANS,Path(__file__),Path("tools/dupre_proofs.py"),
             Path("tools/dupre_engine_advance.py"),Path("tools/dupre_finish.py")]
    return {p.name:digest(p) for p in paths}


def challenge(godot,engine,baseline,out):
    check_baseline(baseline)
    check_player(engine)
    boards = read(baseline/"boards.json")
    forecast = read(PLANS)["games"]["7/trial0"]
    queries = [request(k,boards[k],7) for k in PUBLIC]
    starts = run_search(engine/"checks",queries)
    tests,forecasts = {},{}
    for k,r in zip(PUBLIC,starts):
        line = r["line"]
        compare([7,-999994,6],[r["depth"],int(r["value"]),len(line)])
        compare(forecast[k]["forecast"],[notation(m) for m in line])
        compare(forecast[k]["public"],sha(boards[k]))
        forecasts[k] = line
    # The claim still has to hold after the named threat and the
    # forecast response. Neither is permitted to constrain the initial proof.
    after = advance(godot,out/"steps",{k+str(i):(boards[k],line[:i]) for k,line in forecasts.items() for i in (2,3)})
    for k,line in forecasts.items():
        for i in (0,2,3):
            pos = after[k+str(i)]["position"] if i else boards[k]
            for side,win,d in [("white",True,6),("black",False,5)]:
                tests[f"{k}.{i}.{side}"] = goal(pos,side,win,d-i,guide=line[i:])
    for k,p in controls().items():
        win = not k.startswith("knight.")
        side = p["current_turn"] if win else ("black" if p["current_turn"]=="white" else "white")
        tests[k] = goal(p,side,win,3)
    return tests,forecasts


def damage(godot,out,tests,answers):
    k = PUBLIC[0]+".0.white"
    t = tests[k]
    path = answers[k]["tokens"]
    require(path[0]<-1 and path[1]>0,"Expected universal defenses and a selectable attack")
    bad = {"truncated":path[:-1],"extra":path+[1],"invented":[path[0],10000]+path[2:],
           "fraction":[path[0],1.125]+path[2:],"skip":[path[0]+1]+path[1:],"only_one":[1]+path[1:]}
    rows = [question(label,t,mutated) for label,mutated in bad.items()]
    rows.append(question("shorter",dict(t,depth=5),path))
    rows.append(question("actor",dict(t,side="black"),path))
    # Find the leaf-level grant/promotion choice in a second pair of
    # proofs. Truncating it must not count as checking every option.
    for name in ("promote.white","grant.white","duplicate.black","retained.black"):
        rows.append(question(name,tests[name],answers[name]["tokens"][:-1]))
    results = judge(godot,out/"tamper",rows)
    require(all(r["error"] and "summary" not in r for r in results.values()),"Accepted damaged strategy")
    return {k:r["error"] for k,r in results.items()}


def check_main(trees,forecasts):
    for k,line in forecasts.items():
        positive,negative = (trees[k+".0."+side]["summary"] for side in ("white","black"))
        compare([6,5],[positive["latest"],negative["latest"]])
        first,reply = [notation(m) for m in line[:2]]
        hold, = negative["roots"]
        compare(first,notation(hold["action"]))
        forced, = [x for x in positive["roots"] if notation(x["action"])==first]
        compare([reply],[notation(m) for m in forced["replies"]])
        if k=="cannon158":
            compare([first],[notation(x["action"]) for x in positive["roots"] if x["latest"]>4])
            compare(14,len(positive["roots"]))
        else: compare(5,len(positive["roots"]))
    for c in ("white","black"):
        for k in ("promote","grant"):
            require(trees[k+"."+c]["summary"]["prompts"]>=4,"Skipped opposing choice")
        compare(31,trees["duplicate."+c]["summary"]["leaves"])
        compare(2,trees["retained."+c]["summary"]["latest"])


def evaluate(godot,engine,baseline,finder,debug,out):
    out.mkdir()
    build = checked(finder)
    san = checked(debug)
    require("-fsanitize=address,undefined" in san["flags"],"Missing sanitizer")
    cases,forecasts = challenge(godot,engine,baseline,out)
    answers = propose(finder,cases)
    compare(answers,propose(debug,cases))
    # On a cut, even one command before the last, release no partial tree.
    limits = {k:dict(t,limit=answers[k]["work"]-1) for k,t in cases.items()}
    cuts = propose(debug,limits)
    for k,r in cuts.items(): compare(dict(status="limit",tokens=[],work=limits[k]["limit"]),r)
    trees = verified(godot,out/"replay",cases,answers)
    check_main(trees,forecasts)
    result = dict(sources=sources(),engine=build["engine"],solver=build,debug={k:v for k,v in san.items() if k!="binary"},
                  trees=trees,cutoffs=len(cuts),attacks=damage(godot,out,cases,answers))
    save(out/ARCHIVE.name,result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","engine","baseline","finder","debug","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = evaluate(*(getattr(args,k).resolve() for k in keys))
    print(len(result["trees"]),result["cutoffs"],result["attacks"])

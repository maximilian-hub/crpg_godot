"""Is the Cannon error a horizon effect, and which alternatives survive?"""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_resistance as referee
from build_dupre_horizon import layout
from check_dupre_extended_depth import validate,validate_lines
from check_dupre_horizon import ARCHIVE as LIMITS
from check_dupre_native import compare
from check_dupre_resistance import LIMITS as WORK,check
from dupre_grants import advance,name
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from time_dupre_last_defenses import CANNON,PLAN,PRIOR,ROOT,cases

ARCHIVE = ROOT/"cannon-checked.json"
AUDIT = Path(__file__)


def passage(godot,folder,engine,p):
    tasks = [request("normal",p,9,work=3_000_000),
             dict(request("all",p,8,work=6_000_000),exact=True)]
    normal,exact = run_search(engine/"checks",tasks)
    data,lines = {},{}
    for q,r in zip(tasks,(normal,exact)):
        h = q["depth"]
        summary = validate(p,r,h)
        compare([h,"none"],[r["depth"],r["verification"]])
        table = {}
        for it,t in zip(r["iterations"],r["tables"]):
            compare(80,len(t))
            values = {name(item["action"]):[int(item["value"]),item["bound"]] for item in t}
            compare(len(t),len(values))
            if q.get("exact"): require(all(tag=="exact" for _,tag in values.values()),"Bound from exact run")
            table[str(it["depth"])] = {k:values[k] for k in ("a6d6","b5b4","b5b6")}
            lines[sha([p,it["line"],it["score"]])] = p,it
        data[q["id"]] = dict(summary,focused=table)
    compare([i["score"] for i in normal["iterations"][:8]],[i["score"] for i in exact["iterations"]])
    moves = [it["line"][0] for it in normal["iterations"][-3:]]
    compare(["a6d6","b5b4","b5b6"],list(map(name,moves)))
    validated = validate_lines(godot,folder,lines,set())
    jobs = [dict(id=name(m),position=p,moves=[m],cost=50) for m in moves]
    (folder/"starts").mkdir()
    results = advance(godot,folder/"starts",jobs)
    for v in results:
        compare("white",v["position"]["current_turn"])
        compare([],v["turns"][0]["answers"])
    return dict(tasks=sha(tasks),results=sha([normal,exact]),scores=data,replay=validated,
                follow=sha(results)),{row["id"]:row["position"] for row in results}


def resolve(godot,folder,solver,key,child,horizon):
    if child["battle"]["over"]:
        return dict(status="won" if child["battle"]["result"]=="white" else "survives",
                    terminal=child["battle"]["result"])
    q = goal(child,"white",True,horizon,limit=WORK[0])
    return check(godot,solver,folder,key,q)


def audit(godot,book,source,trial,finder,solver,out):
    version = layout(trial,book)
    compare(read(LIMITS)["build"],version)
    verifier = referee.layout(finder,solver)["version"]
    compare(read(PRIOR)["meta"]["version"],verifier)
    case = cases(source)[CANNON]
    compare([90,10,"b5b6"],[case["question"][k] for k in ("n","depth","alternative")])
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        checked,children = passage(godot,Path(tmp),trial/"engine",case["position"])
    compare(case["after"],children["a6d6"])
    save(out/"children.json",children)
    proof = {"a6d6":dict(status="won",source=digest(PRIOR),action=91)}
    for move in ("b5b4","b5b6"):
        proof[move] = resolve(godot,out,solver,move,children[move],9)
        require(move!="b5b6" or proof[move]["status"]!="won","Earlier survival contradicted")
    record = dict(method=digest(AUDIT),plan=digest(PLAN),prior=digest(PRIOR),solver=verifier,version=version,
                  case=sha(case),checked=checked,children=sha(children),proof=proof)
    save(out/ARCHIVE.name,record)
    print({k:v["status"] for k,v in proof.items()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","source","trial","finder","solver","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in paths))

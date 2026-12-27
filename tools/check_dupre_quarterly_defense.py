"""Distinguish the alternatives to an attractive move with a proven refutation."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
from check_dupre_advanced import ARCHIVE
from check_dupre_advanced_cutoffs import verify
import check_dupre_deep_branches as deep
from check_dupre_native import compare
from dupre_advanced_replay import advance,line_source
from dupre_forcing import ROOT
from dupre_grants import name,primary
from dupre_native_coverage import request
from dupre_proofs import goal
from dupre_supplement import digest,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

PLAN = ROOT/"defenders.json"


def checked(godot,folder,solver,before,first,depth,key):
    q = goal(before,"black",True,depth,limit=read(deep.PLAN)["budget"])
    header = dict(game=first,question=sha(q),engine=digest(solver/"build.json"),
                  judge=digest(deep.proof.REFEREE),review=digest(Path(deep.proof.__file__)))
    path = folder/(sha(header)+".json")
    if not path.exists():
        jobs = {key:q}
        rows = deep.proof.proposal(solver,jobs)
        stats = deep.proof.costs(rows[key])
        print(key,stats,flush=True)
        answers = deep.proof.verify(godot,folder,jobs,rows)
        require(key in answers,"Incomplete check for "+key)
        item = dict(header,cost=stats,answer=answers[key])
        stamp(path,dict(item,check=sha(item)),True)
    report = read(path)
    compare([report.pop("check"),header],[sha(report),{k:report[k] for k in header}])
    return report


def choices(ranked):
    routes = {}
    for r in ranked:
        a = r["action"]
        choices = [a]
        if "promotion" in a:
            choices = [dict(a,promotion=k) for k in ("queen","knight","rook","bishop")]
        elif "grant" in a:
            choices = [dict(a,grant=k) for k in ("pawn","knight","bishop","rook")]
        for cmd in choices:
            k = name(cmd)
            compare(cmd,routes.setdefault(k,cmd))
    return routes


def bounds(result,exact):
    table = exact["tables"][-1]
    rows = []
    for row in result["tables"][-1]:
        move = row["action"]
        matches = [r for r in table if primary(r["action"])==primary(move)]
        # Two routes can resolve to the very same command. Promotions
        # belong to the route. Compare its best value across choices.
        values = {r["value"] for r in matches}
        require(len(values)==1,"Ambiguous primary value")
        true, = values
        b,v = row["bound"],row["value"]
        require((b=="exact" and true==v) or (b=="upper" and true<=v) or
                (b=="lower" and true>=v),"Invalid seven-ply bound")
        rows.append(dict(move=name(move),bound=b,observed=v,exact=true))
    return rows


def run(args):
    spec = read(PLAN)
    compare(["quiet-quarterly_initiative-white",65,7,10],[spec[k] for k in ("game","action","depth","deadline")])
    root = args.root
    out = root/"defenders"
    out.mkdir(exist_ok=True)
    solver = root/"deep"
    version = deep.build(args.godot,solver)
    q = deep.questions(root)["white-ten"]
    board = q["position"]
    exe = args.build/"engine/checks"
    code = digest(exe)
    compare(read(ARCHIVE)["header"]["binary"],code)
    search = request("white",board,depth=7)
    result = integers(answer(exe,code,search,out))
    exact = integers(answer(exe,code,dict(search,exact=True),out))
    scores = dict(verify({},result,exact),comparison=bounds(result,exact),exact_work=exact["resolutions"])
    earlier = read(deep.EARLIER)["positions"][spec["game"]]
    compare([spec["action"],earlier["choices"]["7"]["move"],earlier["choices"]["7"]["score"]],
            [earlier["action"],result["line"][0],result["value"]])
    candidates = [name(x["action"]) for x in result["tables"][-1] if x["value"]>=result["value"]]
    routes = choices(exact["tables"][-1])
    require(set(candidates)<=set(routes),"Missing contender")
    if args.only:
        routes = {k:routes[k] for k in args.only}
    entries = [dict(id=k,position=board,moves=[a],cost=50) for k,a in routes.items()]
    with TemporaryDirectory(dir=out) as t:
        rows = advance(args.godot,Path(t)/"settle",entries)
    tests = {}
    for item,row in zip(entries,rows):
        k = item["id"]
        b = row["position"]
        line = tests[k] = dict(position=sha(b),move=routes[k],commands=row["turns"])
        require(len(row["turns"])==1 and all(x["kind"]=="promotion" for x in row["turns"][0]["answers"]),
                "Unexamined choice after "+k)
        if b["battle"]["over"]:
            line["result"] = "won" if b["battle"]["result"]=="black" else "survives"
            line["immediate"] = b["battle"]["result"]
        elif k=="h2g2":
            # The archived tree starts on White's turn and includes this
            # exact first action. It proves survival through action ten.
            path = ROOT/"deep-checked.json"
            compare(digest(solver/path.name),digest(path))
            result = read(path)["results"]["white-ten"]
            compare([sha(q),k,10,"survives",[]],
                    [result["question"],result["answer"]["first"],result["answer"]["latest"],
                     result["answer"]["result"],row["turns"][0]["answers"]])
            line.update(result="survives",source=digest(path))
        else:
            proof = checked(args.godot,out,solver,b,sha(item),spec["deadline"]-1,k)
            line.update(result=proof["answer"]["result"],proof=proof)
    print("Outcomes",Counter(v["result"] for v in tests.values()),
          [k for k,v in tests.items() if v["result"]=="survives"],flush=True)
    if args.only: return
    doc = dict(plan=digest(PLAN),inputs=digest(deep.EARLIER),solver=version,scorer=code,
               review=digest(Path(__file__)),oracle=sha(line_source()),requests=sha(entries),
               grade=digest(Path(deep.__file__)),scores=scores,contenders=candidates,outcomes=tests)
    stamp(out/"defenders-checked.json",dict(doc,check=sha(doc)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","build"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--only",nargs="+")
    run(cli.parse_args())

"""Play out alternative first moves from the two original Quarterly losses."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_advanced_trials import inputs
import check_dupre_deep_branches as deep
from check_dupre_native import compare
import dupre_advanced_arena as arena
import dupre_advanced_live as live
from dupre_forcing import ROOT,clean
from dupre_grants import name
from dupre_supplement import digest,read,require,sha
from dupre_report_stamp import stamp

PLAN = ROOT/"defense-games.json"


def starts(args,tmp):
    spec = read(PLAN)
    compare([4,2,9],[len(spec["white"]),len(spec["black"]),spec["remaining"]])
    earlier = read(deep.EARLIER)["positions"]
    positions = deep.questions(args.root)
    proof = ROOT/"deep-checked.json"
    costs = read(proof)
    compare(costs["questions"],sha(positions))
    paths = {"deep":digest(proof),"earlier":digest(deep.EARLIER)}
    if args.mode=="smoke":
        choices = dict(white=["g5h6","h2g2"],black=spec["black"])
    else:
        control = ROOT/"defenders-checked.json"
        compare(digest(control),digest(args.root/"defenders"/control.name))
        paths["defenses"] = digest(control)
        grades = read(control)["outcomes"]
        compare(set(spec["white"][1:]),{k for k,v in grades.items() if v["result"]=="survives"})
        choices = spec
    cases,items = {},[]
    for tag,x in earlier.items():
        side = tag.rsplit("-",1)[1]
        compare("white" if side=="black" else "black",x["who"])
        b = positions[side+"-ten"]["position"]
        compare([side,65 if side=="white" else 76],[b["current_turn"],x["action"]])
        sources = [x["choices"][d]["move"] for d in ("7","9")]
        moves = {name(a):a for a in sources}
        compare([choices[side][0],choices[side][-1 if side=="black" or args.mode=="smoke" else 2]],
                list(moves))
        for k in choices[side]:
            key = side+"."+k
            cmd = moves[k] if k in moves else grades[k]["move"]
            compare(k,name(cmd))
            items.append(dict(id=key,position=b,moves=[cmd],cost=50))
            cases[key] = dict(side=side,move=k,played=cmd==sources[0],source=tag,board=sha(b))
    for row in live.advance(args.godot,tmp/"reach",items):
        c = cases[row["id"]]
        p = clean(row["position"])
        require(not p["battle"]["over"] and p["current_turn"]!=c["side"],"No opponent")
        compare([],row["turns"][0]["answers"])
        if c["side"]=="white" and args.mode!="smoke":
            compare(grades[c["move"]]["position"],sha(p))
        c.update(position=p,after=sha(p))
    return cases,paths


def schedule(cases):
    plan = read(PLAN)
    for i,pace in enumerate(arena.MODES):
        for k in sorted(cases,reverse=bool(i)):
            c = cases[k]
            players = {s:"advanced" if s==c["side"] else "openings" for s in arena.SIDES}
            yield k,arena.task(k+"."+pace,c["position"],players,pace,plan["seed"],False,plan["remaining"])


def run(args,tmp):
    cases,paths = starts(args,tmp)
    jobs = list(schedule(cases))
    if args.mode=="smoke":
        jobs = [(k,dict(q,length=2)) for k,q in jobs if k in ("white.h2g2","black.f7g8")][:2]
    else: compare(12,len(jobs))
    path = tmp/"pilot" if args.mode=="smoke" else args.out
    path.mkdir(exist_ok=True)
    origin = args.root/"play-games"
    staged,version = arena.duel(args.godot,args.book,arena.control(),origin)
    compare(read(origin/"arena.json")["paired"],version)
    current = arena.prepare(args.godot,args.book,args.table,args.build,args.package,tmp/"base")
    driver = arena.driver(tmp,"duel",dict(advanced=args.package,openings=staged))
    header = dict(release=current,control=version,driver=driver,plan=digest(PLAN),inputs=paths,
                  jobs=sha(jobs),method=digest(Path(__file__)),review=digest(Path(live.__file__)))
    stamp(path/"arena.json",header,args.mode!="grade")
    stamp(tmp/"arena.json",header,True)
    counters,results = {},{}
    pending = {k:{} for k in arena.VERSIONS}
    for key,q in jobs:
        tag = q["id"]
        if args.mode!="grade" and not (path/tag).exists():
            arena.batch(tmp,tag,[q],godot=args.godot)
            (tmp/tag).rename(path/tag)
        mark,(data,) = arena.batch(path,tag,[q])
        turns = data["turns"]
        c = cases[key]
        end = turns[-1]["settled"]["battle"]
        result = end["result"] if end["over"] else "unfinished"
        profile = current["profile"]
        record = results[tag] = dict(side=c["side"],pace=q["pace"],played=c["played"],
                first=c["move"],after=c["after"],result=result,actions=1+len(turns),
                moves=[name(t["selected"]) for t in turns],events=sha([t["played"] for t in turns]),
                clock=[t["commit_us"] for t in turns],receipt=sha(mark))
        for i,item in enumerate(inputs(q,turns,profile["caps"],bool(profile["memory"]))):
            t = item[1]
            who = t["engine"]
            pending[who][tag+"."+str(i)] = item
            cnt = counters.setdefault(who+"/"+q["pace"],Counter())
            cnt["actions"] += 1
            cnt["choices"] += len(t["answers_us"])
            cnt["us"] += t["commit_us"]
            cnt["late"] += int(t["commit_us"]>7000000)
            cnt["emergency"] += int(t["actual"]!="worker")
        print(tag,result,record["actions"],record["moves"],flush=True)
    if args.mode=="play": return
    audited = {}
    for who,tasks in pending.items():
        if not tasks: continue
        folder = tmp/("audit-"+who)
        folder.mkdir()
        control = who=="openings"
        checks,_,_ = live.audit(args.godot,args.book if control else args.build,args.table,folder,tasks,
                                control=control,arena=True)
        compare(sum(bool(q and (t["forecast"]["depth"] or
                    t["forecast"]["verification"]=="tablebase")) for _,t,q in tasks.values()),checks["choices"])
        audited[who] = checks
    summary = {k:dict(v) for k,v in counters.items()}
    print(summary,flush=True)
    if args.mode=="grade":
        doc = dict(header,results=results,audit=audited,totals=summary)
        stamp(path/"defense-games-checked.json",dict(doc,check=sha(doc)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("smoke","play","grade"))
    for k in ("godot","root","out","book","build","table","package"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.root) as t:
        run(args,Path(t))

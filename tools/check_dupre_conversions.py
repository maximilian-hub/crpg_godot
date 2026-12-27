"""Play identical tactical forks with a fixed defending controller."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_tactical_trial as worker
from check_dupre_advanced_trials import inputs
import check_dupre_guided_grants as grant
from check_dupre_native import compare
import dupre_advanced_arena as arena
import dupre_advanced_live as live
from dupre_forcing import ROOT,clean
from dupre_grants import primary,name
from dupre_supplement import digest,read,require,sha
from dupre_report_stamp import stamp
import time_dupre_tactical_trial as trial

PLAN = ROOT/"conversion.json"
ARMS = ("installed","trial")


def sources(root):
    records,refs,positions = {},{},{}
    plan = read(PLAN)
    for group in ("attacks","forecasts"):
        for part,game,index,deadline in plan[group]:
            folder = root/("play-"+part)
            report = arena.ROOT/(part+"-checked.json")
            proof = ROOT/((part+"-checked") if group=="attacks" else ("guided-"+part))
            proof = proof.with_suffix(".json")
            refs[proof.name] = digest(proof)
            owner = "source" if group=="attacks" else "study"
            compare(digest(report),read(proof)[owner])
            if game not in records:
                complete = read(folder/"complete.json")
                mark,(data,) = arena.batch(folder,game,read(folder/game/"in.json"))
                compare([sha(complete),mark],[read(report)["inputs"],complete["marks"][game]])
                records[game] = data["turns"]
            t = records[game][index-1]
            tag = game+"."+str(index)
            event = read(proof)["events"][game+"/"+t["id"]]
            b = clean(t["public"])
            compare([sha(b),game+"."+str(index-1)],[event["board"],t["id"]])
            if group=="attacks":
                compare([index,deadline],[event["index"],read(proof)["proofs"][sha(b)]["latest"]])
            else:
                if deadline==0: deadline=event["depth"]
                compare([event["depth"],event["first"]],[deadline,name(t["selected"])])
            require(1<=deadline<=11 and tag not in positions,"Invalid deadline or repeated fork")
            positions[tag] = dict(position=b,max=deadline,group=group,source=part,game=game,index=index)
    compare([7000,12,7],[plan["budget_ms"],len(positions),len(records)])
    return positions,refs


def orders(cases,seed):
    """Interleave control and experiment, swapping which starts each pair."""
    for step,pace in enumerate(arena.MODES):
        for key in sorted(cases,reverse=bool(step)):
            i = sorted(cases).index(key)
            c = cases[key]
            b = c["position"]
            teams = {s:("advanced" if s==b["current_turn"] else "openings") for s in arena.SIDES}
            tag = key+"."+pace
            q = arena.task(tag,b,teams,pace,seed,False,c["max"])
            for arm in ARMS[::1 if (i+step)%2==0 else -1]:
                yield arm,key,q


def run(args,scratch,stage,smoke):
    data,refs = sources(args.root)
    if smoke:
        data = {k:c for k,c in data.items() if c["index"] in (49,72)}
    entries = list(orders(data,read(PLAN)["seed"]))
    if smoke: entries = entries[:4]
    origin = args.root/"play-games"
    opponent,control = arena.duel(args.godot,args.book,arena.control(),origin)
    compare(read(origin/"arena.json")["paired"],control)
    profile = arena.prepare(args.godot,args.book,args.table,args.build,args.package,scratch/"base")
    test = worker.stage(args.godot,args.lab,scratch/"candidate")
    evidence = dict(plan=digest(PLAN),method=digest(Path(__file__)),trial=test,baseline=profile,
                    opponent=control,refs=refs,order=sha(entries),schedule=sha(data),
                    checks=digest(Path(trial.__file__)),replay=digest(Path(live.__file__)))
    count = {}
    games = {}
    for name,package in zip(ARMS,(args.package,scratch/"candidate")):
        dest = scratch/name
        dest.mkdir()
        expect = arena.driver(dest,"duel",dict(advanced=package,openings=opponent))
        stored = stage/name
        stored.mkdir(parents=True,exist_ok=True)
        header = dict(evidence,arm=name,driver=expect)
        stamp(dest/"arena.json",header,True)
        stamp(stored/"arena.json",header,args.mode!="grade")
    for arm,key,q in entries:
        dest = scratch/arm
        stored = stage/arm
        tag = q["id"]
        if args.mode!="grade" and not (stored/tag).exists():
            arena.batch(dest,tag,[q],godot=args.godot)
            (dest/tag).rename(stored/tag)
        mark,(record,) = arena.batch(stored,tag,[q])
        uid = arm+"/"+tag
        count[uid] = mark
        games[uid] = arm,key,q,record["turns"]
    compare(len(entries),len(games))
    if args.mode=="play": return
    evidence.update(marks=count)
    grade(args,scratch,stage,games,evidence,smoke)


def follow(out,position,t,carry):
    """A remembered attack may supply a move only after full fresh verification."""
    result = t["forecast"]
    info = result["extension_win"]
    cmd, = result["line"]
    compare(["advanced","worker",1,"completed","extended_win","continue_win",0,[],True],
            [t["engine"],t["actual"],t["calls"],result["status"],result["verification"],
             result["stop"],result["depth"],result["iterations"],bool(carry)])
    compare([primary(cmd),name(cmd)],[primary(t["selected"]),name(t["selected"])])
    q = dict(position=position,carry=carry)
    replay, = grant.check.run(out,"verify",[q])
    grant.packets.inspect_resume(out,q,replay,info["tokens"])
    for k in ("stop","line","value","verification","resolutions","extension_win"):
        compare(replay[k],result[k])
    return dict(board=position,depth=info["depth"],tokens=info["tokens"])


def report(arm,key,q,turns):
    actor = q["position"]["current_turn"]
    b = turns[-1]["settled"]["battle"]
    result = ("unfinished" if not b["over"] else "won" if b["result"]==actor else
              "draw" if b["result"]=="draw" else "lost")
    stats = dict(arm=arm,pace=q["pace"],actor=actor,first=name(turns[0]["selected"]),
                 fork=key,bound=q["length"],outcome=result,actions=len(turns),
                 committed=sha([t["played"] for t in turns]))
    for label,engine in (("actor","advanced"),("defense","openings")):
        rows = [t for t in turns if t["engine"]==engine]
        times = [t["commit_us"] for t in rows]
        stats[label+"_times"] = dict(us=sum(times),moves=len(rows),max=max(times,default=0),
             late=sum(x>7000000 for x in times),emergency=sum(t["actual"]!="worker" for t in rows),
             answers=sum(len(t["answers_us"]) for t in rows))
    return stats


def grade(args,scratch,stage,games,meta,smoke):
    pending = {e:{} for e in arena.VERSIONS}
    checks = {}
    results,queries,claims = {},{},{}
    setup = meta["baseline"]["profile"]
    for uid,(arm,key,q,turns) in games.items():
        stats = results[uid] = report(arm,key,q,turns)
        carry = []
        certified = []
        for index,(p,t,request) in enumerate(inputs(q,turns,setup["caps"],bool(setup["memory"]))):
            ident = uid+"."+str(index)
            f = t["forecast"]
            if "extension_win" not in f:
                pending[t["engine"]][ident] = p,t,request
                if t["engine"]=="advanced" and carry:
                    stats["dropped"] = stats.get("dropped",0)+1
                    carry = []
                continue
            compare(["trial","advanced",False],[arm,t["engine"],t["details"]["book_enabled"]])
            b = clean(p)
            compare(b,clean(t["public"]))
            info = f["extension_win"]
            if f["stop"]=="continue_win":
                proposal = follow(args.lab,b,t,carry)
                kind = "resumed"
            else:
                item,proposal = trial.validate(dict(q,position=b),t)
                kind = item["source"]
                if carry: stats["replaced"] = stats.get("replaced",0)+1
            carry = info["continuations"]
            proof = sha(proposal)
            compare(proposal,queries.setdefault(proof,proposal))
            claims[ident] = dict(proof=proof,command=sha(primary(t["selected"])),latest=info["latest"])
            certified.append(dict(at=index+1,source=kind,proof=proof,due=index+info["latest"],
                                  search=info["search"],audit=info["audit"],move=name(t["selected"])))
        if not certified: continue
        due = min(v["due"] for v in certified)
        if stats["outcome"]=="won" and stats["actions"]<=due:
            finding = "converted"
        elif stats["outcome"]=="unfinished" and stats["bound"]<due:
            finding = "beyond"
        else:
            finding = "missed"
        stats.update(deadline=due,claims=certified,finding=finding)
    for who,tasks in pending.items():
        if not tasks: continue
        folder = scratch/("review-"+who)
        folder.mkdir()
        old = who=="openings"
        record,_,_ = live.audit(args.godot,args.book if old else args.build,args.table,folder,tasks,
                                control=old,arena=True)
        checks[who] = dict(record,observed=sha(list(tasks)),n=len(tasks))
    receipts = trial.evaluate(args.godot,scratch,queries,claims)
    summary = totals(results)
    print(summary,flush=True)
    report_data = dict(meta,summary=summary,results=results,review=checks,certificates=receipts)
    if not smoke: stamp(stage/"conversion-checked.json",dict(report_data,check=sha(report_data)),True)


def totals(results):
    groups = {}
    for k,r in results.items():
        arm = r["arm"]
        c = groups.setdefault(arm+"/"+r["pace"],Counter())
        c["forks"] += 1
        c[r["outcome"]] += 1
        for field in ("actions","dropped","replaced"): c[field] += r.get(field,0)
        for side in ("actor","defense"):
            for field in ("us","moves","late","emergency","answers"):
                c[side+"_"+field] += r[side+"_times"][field]
        if "claims" in r:
            c[r["finding"]] += 1
            c.update(it["source"] for it in r["claims"])
        if arm=="trial":
            old = results["installed/"+k.split("/",1)[1]]
            compare([old[x] for x in ("pace","actor","bound","fork")],[r[x] for x in ("pace","actor","bound","fork")])
            c["changed_first"] += int(r["first"]!=old["first"])
            c["changed_line"] += int(r["committed"]!=old["committed"])
            c["new_win"] += int(old["outcome"]!="won" and r["outcome"]=="won")
            c["forgone_win"] += int(old["outcome"]=="won" and r["outcome"]!="won")
    return {k:dict(v) for k,v in groups.items()}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("smoke","play","grade"))
    for k in ("godot","lab","root","book","build","package","table"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.lab) as tmp:
        scratch = Path(tmp)
        smoke = args.mode=="smoke"
        run(args,scratch,(scratch/"pilot" if smoke else args.lab/"conversion"),smoke)

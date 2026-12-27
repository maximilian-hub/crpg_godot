"""Challenge every changed pacing decision and the known M4 follow-ups independently."""
import argparse
from collections import defaultdict
from pathlib import Path

from check_dupre_deeper_play import (CHALLENGES, M4, m4, materialize, resistance)
from check_dupre_native import compare
from dupre_deeper import load
from dupre_deeper_timed import PACKED, order, prior, run_batch, turns
from dupre_native_coverage import notation, request, route_key
from dupre_native_depth import play_request
from dupre_pace import ROOT, TARGETS, verified
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import immediate, replay, route
from run_dupre_wraith_targets import integers
from time_dupre_pace import ARCHIVE as CLOCK, BATCHES, extra_request, run, trials, verify

PROTOCOL = ROOT/"resistance-protocol.json"
ARCHIVE = ROOT/"resistance.json"


def sources(measured=CLOCK):
    files = [PROTOCOL,M4,Path("tools/review_dupre_pace.py"),Path("tools/check_dupre_deeper_play.py")]
    return {str(CLOCK):digest(measured),**{str(p):digest(p) for p in files}}


def sealed(proof,clock):
    report = read(clock/"clock.json")
    # Fresh rotations use the same builds and oracle but their timestamps
    # differ. Pin each local batch before deriving any challenges from it.
    known = read(CLOCK)
    for k in ("sources","builds","handoff"): compare(known[k],report[k])
    compare(report["builds"],read(clock/"builds.json"))
    data = trials(proof,clock,tuple(TARGETS))
    for (batch,arm),items in data.items():
        compare(report["batches"][batch+"/"+arm]["transcript"],sha(items))
        folder = clock/arm
        info = report["builds"][arm]
        compare([info["library"],info["ticket"]],[digest(folder/prior.LIB),digest(folder/"ordered/ticket.gd")])
    return data


def select(data):
    families = defaultdict(dict)
    first = {}
    for (batch,arm),items in data.items():
        for task,game in items:
            k = task["id"]
            if k not in PACKED: continue
            for i,row in enumerate(turns(game)):
                key = k if not i else k+".reply"+str(i)
                family = families[key,sha(row["public"])]
                identity = sha([row["played"],row["settled"]])
                entry = family.setdefault(identity,dict(row=row,from_caps=[]))
                entry["from_caps"].append([batch,arm,row["actual"]])
                if not i and k in CHALLENGES:
                    old = first.setdefault(k,row)
                    compare([old["played"],old["settled"]],[row["played"],row["settled"]])
    compare(sorted(CHALLENGES),sorted(first))
    changes = {}
    for (key,position),children in families.items():
        if len(children)<2: continue
        for i,entry in enumerate(children.values()):
            name = key+"."+position[:10]+"."+str(i)
            require(name not in changes,"Duplicate key")
            changes[name] = entry
    return changes,first


def followups(branches):
    arms = tuple(TARGETS)
    for i,batch in enumerate(BATCHES):
        for arm in arms[i:]+arms[:i]:
            tests = [play_request(request(k,branches[k]["position"],7,ms=7000))
                     for k in order(tuple(CHALLENGES),batch)]
            yield "challenge-"+batch,arm,tests


def schedule(godot,proof,clock,out):
    data = sealed(proof,clock)
    changes,first = select(data)
    out.mkdir()
    folder = out/"positions"
    branches = materialize(godot,folder,first)
    save(out/"sealed.json",dict(clock=digest(clock/"clock.json"),starts=sha(branches),variants=sha(changes),
                                protocol=digest(PROTOCOL)))
    for batch,arm,tasks in followups(branches):
        run_batch(godot,clock/arm,batch,tasks)


def review_roots(godot,proof,folder,data,first,branches):
    goals = m4(godot,folder,first,load(proof))
    reviews = {}
    for (batch,arm),items in data.items():
        result = {}
        for task,row in items:
            k = task["id"]
            if k not in goals: continue
            move = route(row)
            line = row["forecast"].get("line",[])
            entry = dict(move=notation(move),objective=route_key(move) in set(map(route_key,goals[k])),
                         line=[notation(a) for a in line],player=row["actual"],depth=row["forecast"].get("depth",0))
            if k in branches:
                reply = branches[k]["challenge"]
                entry["predicted"] = len(line)>1 and route_key(line[1])==route_key(reply)
                entry["challenge"] = notation(reply)
            if k=="cannon34":
                entry["friendly_special"] = [i for i,m in enumerate(line) if i%2==0 and m["kind"]]
            result[k] = entry
        reviews[batch+"/"+arm] = result
    return dict(proof=sha(goals),m4=reviews)


def collect(clock,branches):
    results = {}
    for batch,arm,tasks in followups(branches):
        folder = clock/arm/batch
        compare(tasks,read(folder/"in.json"))
        rows = integers(read(folder/"out.json"))
        compare([p["id"] for p in tasks],[r["id"] for r in rows])
        results[batch,arm] = list(zip(tasks,rows))
    return results


def grade(godot,proof,engine,clock,out):
    from run_dupre_deeper_timed import record
    verified(engine)
    data = sealed(proof,clock)
    changes,first = select(data)
    branches = read(out/"positions/starts.json")
    compare(read(out/"sealed.json"),dict(clock=digest(clock/"clock.json"),starts=sha(branches),variants=sha(changes),
                                         protocol=digest(PROTOCOL)))
    trials = collect(clock,branches)
    folder = out/"review"
    folder.mkdir(exist_ok=True)
    reviews = review_roots(godot,proof,folder,data,first,branches)
    jobs,lines,samples,checks = {},{},{},{}
    for (batch,arm),items in trials.items():
        for _,r in items:
            job = extra_request(stable(r),TARGETS[arm])
            if job: jobs[job["id"]] = job
    results = dict(zip(jobs,run(engine,list(jobs.values()))))
    for (batch,arm),items in trials.items():
        for task,row in items:
            k = task["id"]
            raw = stable(row)
            job = extra_request(raw,TARGETS[arm])
            expected = results[job["id"]] if job else None
            verify(raw,task["position"],TARGETS[arm],expected,False)
            key = batch+"/"+arm+"/"+k
            for it in row["forecast"].get("iterations",[]):
                label = sha([row["public"],it["line"],it["score"]])
                lines[label] = (label,row["public"],it,50)
            sample = record(row)
            board = row["settled"]
            h = sha([sample["actor"],board])
            checks[h] = dict(id=h,position=board,actor=sample["actor"])
            sample.update(immediate=h,choices=row["played"]["choices"],partial=row["forecast"].get("pair"))
            if k=="promotion":
                sample["promoted"] = route(row).get("promotion")=="queen" and any(
                    p["coordinate"]==route(row)["target"] and p["type"]=="queen" and
                    p["color"]==sample["actor"] for p in board["pieces"])
            samples[key] = sample
    report = dict(sources=sources(clock/"clock.json"),proof=reviews["proof"],m4=reviews["m4"],actual=samples,
                  standalone=sha(results),immediate=immediate(godot,folder,checks),
                  forecasts=replay(godot,folder,list(lines.values())))
    opposition = out/"opposition"
    opposition.mkdir(exist_ok=True)
    report["resistance"] = resistance(godot,proof,opposition,changes)
    save(out/"resistance.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","engine","clock","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--grade",action="store_true",help="Use a completed local challenge batch")
    args = parser.parse_args()
    godot,proof,engine,clock,out = (p.resolve() for p in (args.godot,args.proof,args.engine,args.clock,args.out))
    verified(engine)
    if not args.grade: schedule(godot,proof,clock,out)
    print(grade(godot,proof,engine,clock,out)["forecasts"])

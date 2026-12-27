"""Measure paced seven-ply searches through the same two live CPU controllers."""
import argparse
from collections import Counter
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_deeper_order import run, source
from dupre_deeper_timed import BATCHES, PACKED, TRAPS, harness, library, prepare, prior, turns
from dupre_native_coverage import request
from dupre_pace import ROOT, TARGETS, WORK, estimate, verified
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import (MIDDLE, check_bait, check_clock, committed, immediate, record, replay, stats)
from run_dupre_wraith_worker import check_row
from time_dupre_deeper_order import check_stop, measure, trials

ARCHIVE = ROOT/"clock.json"
HANDOFF_US = 125000


def sources():
    files = [WORK,Path("tools/time_dupre_pace.py"),Path("tools/time_dupre_deeper_order.py"),
             Path("tools/run_dupre_deeper_timed.py"),Path("tools/dupre_deeper_timed.py")]
    return {str(p):digest(p) for p in files}


def ticket_changes(target):
    return [("const HANDOFF_US := 50000",f"const HANDOFF_US := {HANDOFF_US}"),
            ('"depth":7,','"depth":7,"target":'+str(target)+',')]


def stage(godot,engine,out):
    info = verified(engine)
    prepare(godot,out)
    builds = {}
    initial = None
    for arm,cost in TARGETS.items():
        folder = out/arm
        folder.mkdir()
        lib = folder/prior.LIB
        if initial is None:
            initial = library(godot,out,folder,source(engine),[])
        else: shutil.copyfile(initial,lib)
        original = harness(out,folder,7)
        p = folder/"ordered/ticket.gd"
        prior.substitute(p,p,ticket_changes(cost))
        builds[arm] = dict(source=info["build"]["source"],search=digest(engine/"checks"),
                           library=digest(lib),ticket=digest(p),target=cost,unmodified=original,
                           worker=digest(out/"worker.cpp"))
    for name in ("source","search","library","worker","unmodified"):
        require(len({b[name] for b in builds.values()})==1,"Mismatched "+name)
    save(out/"builds.json",builds)


def extra_request(row,target):
    f = row["forecast"]
    if row["actual"]=="emergency" and row["reason"]!="unsupported": return None
    work = f["resolutions"] if f.get("stop")=="clock" else -1
    tag = sha([row["public"],target,work])
    return dict(request(tag,row["public"],7,work),target=target)


def extra(engine,data):
    tasks = {}
    for (_,arm),items in data.items():
        for _,game in items:
            for row in turns(game)[1:]:
                job = extra_request(stable(row),TARGETS[arm])
                if job: tasks[job["id"]] = job
    return dict(zip(tasks,run(engine,list(tasks.values()))))


def target_ok(raw,target):
    f = raw["forecast"]
    if f["stop"]!="target":
        require("estimated_work" not in f,"Unexpected prediction")
        return
    require(target>0 and f["depth"] in (5,6) and f["status"]=="completed","Invalid pacing stop")
    costs = [i["resolutions"] for i in f["iterations"]]
    # A possible win is replayed after the iteration is timestamped.
    # When the other actor gets a turn the proof stops, but the replayed
    # prefix was still paid for. The independent CLI check below compares
    # the entire record and cumulative replay counter.
    spent = f["resolutions"]
    extra = spent-costs[-1]
    if extra:
        length = len(f.get("line",[]))
        require(0<extra<=min(length,f.get("replay_work",0)) and length>=2 and
                f.get("value")==1_000_000-length and f.get("verification")=="none",
                "Unexplained work after the iteration")
        costs[-1] = spent
    probe = spent if spent>=target else min(estimate(costs),2**53-1)
    require(probe>=target and (probe>target or spent==target),"Still inside target")
    compare([len(costs),len(costs),spent,probe],[f[k] for k in (
        "depth","attempted","resolutions","estimated_work")])


def verify(r,board,limit,expected,first):
    committed(r,board)
    if r["actual"]=="emergency":
        if r["reason"]=="deadline":
            compare({},r["forecast"])
            require(r["calls"]<=1,"Repeated expired job")
        else: check_row(r,board,expected,"unsupported")
        return
    target_ok(r,limit)
    f = r["forecast"]
    if f["stop"]=="clock":
        if first: check_stop(r,expected)
        else: check_clock(r,7,expected)
        return
    if f["stop"]=="target":
        # The original checker accepts a completed depth or a work cut.
        # Compare the pacing reason above and preserve all other fields.
        compare("target",expected["stop"])
        r = dict(r,forecast=dict(f,stop=""))
        expected = dict(expected,stop="")
    else:
        compare("",f["stop"])
        require(f["depth"]==7 or f["verification"] in ("won","retained_win"),"Absent proof")
    check_row(r,board,expected)


def summary(batches,arm):
    rows = [r for batch in BATCHES for r in batches[batch+"/"+arm]["rows"]]
    roots = [r for r in rows if r["case"] in PACKED and not r["index"]]
    middle = [r for r in roots if r["case"] in MIDDLE]
    completed = {}
    for d in (5,6,7):
        matches = Counter(r["case"] for r in roots if r["depth"]>=d and r["commit_us"]<=7000000)
        completed[str(d)] = sorted(k for k in MIDDLE if matches[k]>=2)
    return dict(all=stats(rows),packed=stats(roots),middle=stats(middle),majority=completed,
                stops=dict(Counter(r["stop"] or "complete" for r in roots)),
                overshoot=sorted({r["case"] for r in roots if r["work"]>TARGETS[arm]>0}))


def compare_moves(data):
    base = data["maximum"]["roots"]
    changes = {}
    for arm,group in data.items():
        selected = group["roots"]
        compare(sorted(base),sorted(selected))
        diff = {}
        for k in base:
            for b,a in zip(base[k],selected[k]):
                if b["move"]==a["move"]: continue
                diff.setdefault(k,[]).append([b["move"],a["move"],b["depth"],a["depth"]])
        changes[arm] = diff
    return changes


def grade(godot,proof,engine,out):
    info = verified(engine)
    data = trials(proof,out,tuple(TARGETS))
    report = dict(sources=sources(),builds=read(out/"builds.json"),handoff=HANDOFF_US,batches={},stats={})
    queries = extra(engine,data)
    lines,checks,by_arm = {},{},{}
    for arm,limit in TARGETS.items():
        build = report["builds"][arm]
        compare([limit,info["build"]["source"],digest(engine/"checks"),digest(out/arm/prior.LIB),
                 digest(out/arm/"ordered/ticket.gd")],
                [build[k] for k in ("target","source","search","library","ticket")])
        roots = read(engine/(arm+".json"))
        selected = {k:[] for k in PACKED}
        for batch in BATCHES:
            records = []
            for task,game in data[batch,arm]:
                k = task["id"]
                if k in TRAPS: check_bait(game,k,7)
                board = task["position"]
                for i,row in enumerate(turns(game)):
                    r = stable(row)
                    job = extra_request(r,limit) if i else None
                    expected = roots[k] if not i else queries[job["id"]] if job else None
                    verify(r,board,limit,expected,not i)
                    f = row["forecast"]
                    item = record(row)
                    item.update(case=k,index=i,partial=f.get("pair"),estimate=f.get("estimated_work"),
                                verification=f.get("verification",""),replay_work=f.get("replay_work",0),
                                choices=row["played"]["choices"])
                    for it in f.get("iterations",[]):
                        label = sha([r["public"],it["line"],it["score"]])
                        lines[label] = (label,r["public"],it,50)
                    if k in PACKED:
                        if not i: selected[k].append(item)
                        key = sha([item["actor"],r["settled"]])
                        checks[key] = dict(id=key,position=r["settled"],actor=item["actor"])
                        item["immediate"] = key
                    board = row.get("after",row["settled"])
                    item["result"] = board["battle"]["result"]
                    records.append(item)
            first = [r for r in records if not r["index"] and r["case"] in PACKED]
            compare(sorted(PACKED),sorted(r["case"] for r in first))
            report["batches"][batch+"/"+arm] = dict(runtime=read(out/arm/batch/"runtime.json"),
                transcript=sha(data[batch,arm]),primary=stats(first),rows=records)
        by_arm[arm] = dict(roots=selected)
        report["stats"][arm] = summary(report["batches"],arm)
        print(arm,report["stats"][arm]["packed"],flush=True)
    report.update(extra=sha(queries),changed=compare_moves(by_arm),immediate=immediate(godot,out,checks),
                  replay=replay(godot,out,list(lines.values())))
    save(out/"clock.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","engine","out"): parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--grade",action="store_true",help="Validate a complete local batch without re-timing")
    args = parser.parse_args()
    godot,proof,engine,out = (p.resolve() for p in (args.godot,args.proof,args.engine,args.out))
    if not args.grade:
        stage(godot,engine,out)
        measure(godot,proof,out,tuple(TARGETS))
    print(grade(godot,proof,engine,out)["replay"])

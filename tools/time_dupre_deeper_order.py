"""Matched wall-clock checks of full-width search changes on the original desktop panel."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_deeper import load
from dupre_deeper_order import VARIANTS, check_build, source
from dupre_deeper_timed import (ARCHIVE as EARLIER, BATCHES, PACKED, ROOT as TIMING, STRESS, TRAPS,
                                 harness, jobs, library, prepare, prior, run_batch, turns)
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_order import ARCHIVE as WORK, ROOT, sources as order_sources
from run_dupre_deeper_timed import (MIDDLE, check_bait, committed, immediate, record, replay,
                                    stats, verify)
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"clock.json"


def stage(godot,comparison,out,arms):
    prepare(godot,out)
    original = read(EARLIER)["builds"]["7"]
    builds = {}
    for arm in arms:
        base = comparison/arm
        info = check_build(base)
        folder = out/arm
        folder.mkdir()
        lib = library(godot,out,folder,source(base),[])
        ticket = harness(out,folder,7)
        compare(original["ticket"],ticket)
        builds[arm] = dict(source=info["source"],worker=digest(out/"worker.cpp"),library=digest(lib),
                           search=info["compiler"]["binary"],ticket=ticket)
        if arm=="ordinary": compare(original,builds[arm])
        print(arm,digest(lib)[:12],flush=True)
    save(out/"builds.json",builds)
    return builds


def rotations(arms):
    require(len(arms)==3,"Expected three arms")
    for i,batch in enumerate(BATCHES):
        for arm in arms[i:]+arms[:i]: yield batch,arm


def measure(godot,proof,out,arms):
    boards = load(proof)
    builds = read(out/"builds.json")
    for batch,arm in rotations(arms):
        folder = out/arm
        compare(builds[arm]["library"],digest(folder/prior.LIB))
        compare(builds[arm]["ticket"],digest(folder/"ordered/ticket.gd"))
        run_batch(godot,folder,batch,jobs(boards,7,batch))


def collect(godot,proof,comparison,out):
    lock = read(WORK)
    compare(lock["sources"],order_sources())
    compare(lock,read(comparison/"work.json"))
    arms = tuple(VARIANTS)
    for arm in arms: compare(lock["builds"][arm],check_build(comparison/arm))
    stage(godot,comparison,out,arms)
    measure(godot,proof,out,arms)


def sources():
    paths = [WORK,EARLIER,Path("tools/time_dupre_deeper_order.py"),
             Path("tools/run_dupre_deeper_timed.py"),Path("tools/dupre_deeper_timed.py")]
    return {str(p):digest(p) for p in paths}


def trials(proof,out,arms):
    boards = load(proof)
    data = {}
    for batch,arm in rotations(arms):
        p = out/arm/batch
        tasks = read(p/"in.json")
        compare(jobs(boards,7,batch),tasks)
        games = integers(read(p/"out.json"))
        compare([t["id"] for t in tasks],[r["id"] for r in games])
        data[batch,arm] = list(zip(tasks,games))
    return data


def check_stop(row,expected):
    """A stop can interrupt an action. Check the whole published prefix
    against the independently finished search, including any exact pair."""
    from run_dupre_wraith_worker import route
    f = row["forecast"]
    depth = f["depth"]
    require(expected["depth"]>depth>0 and depth<=f["attempted"]<=depth+1,"Clock depth")
    step = expected["iterations"][depth-1]
    nxt = expected["iterations"][depth]
    compare(["worker",1,"","clock"],[row["actual"],row["calls"],row["reason"],f["stop"]])
    compare(integers(expected["iterations"][:depth]),f["iterations"])
    compare(integers(expected["tables"][depth-1]),f["root_rows"])
    compare(len(f["root_rows"]),f["legal"])
    for field in ("resolutions","nodes","leaves","cutoffs"):
        require(step[field]<=f[field]<=nxt[field],"Inconsistent clock cut "+field)
    compare(route(row),f["line"][0])
    if f["status"]=="last_completed":
        compare(integers([step["line"],step["score"]]),[f["line"],f["value"]])
        require("pair" not in f,"Spurious comparison")
        return
    compare("partial_comparison",f["status"])
    pair = f["pair"]
    require(2<=pair["completed_roots"]<=f["legal"],"Invalid comparison size")
    table = integers(expected["tables"][depth][:pair["completed_roots"]])
    best = max((r for r in table if r["bound"]=="exact"),key=lambda r:r["value"])
    prior, = [r for r in table if r["bound"]=="exact" and r["action"]==step["line"][0]]
    compare([depth+1,prior,best,None,[best["action"]]],
            [pair["depth"],pair["prior"],pair["alternative"],f["value"],f["line"]])
    require(best["value"]>prior["value"],"No exact improvement")


def other_checks(comparison,out,arm,data):
    """Re-search actual replies and every additional pursuit turn. The first
    moves were already fully searched, including independent legal routes."""
    from dupre_deeper_order import run
    from run_dupre_deeper_timed import fixed
    tasks = {}
    for (_,a),items in data.items():
        if a!=arm: continue
        for _,game in items:
            for r in turns(game)[1:]:
                t = fixed(r,7)
                if t: tasks[t["id"]] = t
    folder = comparison/arm
    compare(read(out/"builds.json")[arm]["search"],digest(folder/"checks"))
    return dict(zip(tasks,run(folder,list(tasks.values()))))


def grade(godot,proof,comparison,out,arms,lock):
    from run_dupre_challenger import stable
    from run_dupre_wraith_worker import check_row
    data = trials(proof,out,arms)
    report = dict(sources=sources(),builds=read(out/"builds.json"),batches={},stats={})
    forecasts,checks = {},{}
    for arm in arms:
        base = comparison/arm
        info = check_build(base)
        compare(report["builds"][arm]["source"],info["source"])
        references = other_checks(comparison,out,arm,data)
        expected = read(base/"seven.json")
        compare(lock[arm]["rows"],sha(expected))
        roots = []
        for batch in BATCHES:
            folder = out/arm/batch
            records = []
            items = data[batch,arm]
            for task,game in items:
                k = task["id"]
                if k in TRAPS: check_bait(game,k,7)
                board = task["position"]
                for i,r in enumerate(turns(game)):
                    row = stable(r)
                    if i or r["reason"]=="deadline":
                        verify(row,board,7,references)
                    else:
                        # Only the public stream labels can differ. Every
                        # stochastic transition invalidates this engine.
                        committed(row,board)
                        full = expected[k]
                        if r["actual"]=="emergency": check_row(row,board,full,"unsupported")
                        else:
                            require(not full["assumptions"]["samples"],"Sampled transition")
                            if r["forecast"]["stop"]=="clock": check_stop(row,full)
                            else: check_row(row,board,full)
                    item = record(r)
                    f = r["forecast"]
                    item.update(case=k,index=i,partial=f.get("pair"),verification=f.get("verification",""),
                                choices=r["played"]["choices"])
                    for it in f.get("iterations",[]):
                        label = sha([r["public"],it["line"],it["score"]])
                        forecasts[label] = (label,r["public"],it,50)
                    if k in PACKED:
                        h = sha([item["actor"],r["settled"]])
                        checks[h] = dict(id=h,position=r["settled"],actor=item["actor"])
                        item["immediate"] = h
                    board = r.get("after",r["settled"])
                    item["result"] = board["battle"]["result"]
                    records.append(item)
            original = [r for r in records if r["case"] in PACKED and not r["index"]]
            compare(sorted(PACKED),sorted(r["case"] for r in original))
            roots.extend(original)
            report["batches"][batch+"/"+arm] = dict(inputs=sha([t for t,_ in items]),primary=stats(original),
                transcript=sha([g for _,g in items]),runtime=read(folder/"runtime.json"),rows=records)
        total = [r for b in BATCHES for r in report["batches"][b+"/"+arm]["rows"]]
        middle = [r for r in roots if r["case"] in MIDDLE]
        counts = {k:sum(r["depth"]>=7 and r["commit_us"]<=7000000 for r in roots if r["case"]==k)
                  for k in PACKED}
        report["stats"][arm] = dict(all=stats(total),packed=stats(roots),middle=stats(middle),seven=counts,
                                  majority=sorted(k for k in MIDDLE if counts.get(k,0)>=2),
                                  extra=sha(references),extra_count=len(references))
        print(arm,report["stats"][arm]["packed"],report["stats"][arm]["majority"],flush=True)
    report.update(immediate=immediate(godot,out,checks),replay=replay(godot,out,list(forecasts.values())))
    save(out/"clock.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","comparison","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    godot,proof,comparison,out = (p.resolve() for p in (args.godot,args.proof,args.comparison,args.out))
    collect(godot,proof,comparison,out)
    print(grade(godot,proof,comparison,out,tuple(VARIANTS),read(WORK)["levels"]["seven"])["replay"])

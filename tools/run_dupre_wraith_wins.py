"""Compare two external shared workers over whole consecutive-turn victories."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_horizon import earlier
from dupre_wraith_wins import (CLOCK, COST, OPENING, ROOT, build, cutoffs, diagnostic, differential,
                               followups, guards, lifecycle, panels, prior, public_checks, recoveries)
from run_dupre_native_worker import run
from run_dupre_wraith_timed import (ARCHIVE as TIMED, BATCHES, STRESS, integers, jobs, record,
                                   sources as timed_sources, stage, verify)
from run_dupre_wraith_worker import route

ARCHIVE = ROOT/"trials.json"
ARMS = ("risk","fast")


def schedule(panel,batch):
    return [t for t in jobs(panel,batch=="reverse") if t["id"] in STRESS]


def collect(godot,out,panel):
    observer = out/"risk/retained.gd"
    prior.substitute(CLOCK/"retained.gd",observer,[
        ("res://"+str(CLOCK/"observer.gd"),str(out/"risk/observer.gd"))])
    for batch in BATCHES:
        for arm in ARMS[::-1] if batch=="reverse" else ARMS:
            folder = out/arm
            rows,_ = run(godot,folder,folder,batch,str(observer),schedule(panel,batch))
            for g in integers(rows):
                print(batch,arm,g["id"],[(r["forecast"].get("verification"),r["forecast"].get("depth"),
                      round(r["commit_us"]/1000),r["played"]["winner"]) for r in g["turns"]],flush=True)


def evaluate(godot,out,panel):
    from run_dupre_challenger import stable
    from run_dupre_wraith_horizon import replay
    games,lines,baseline,results = {},{},{},{}
    for arm in ARMS:
        tasks = {}
        for batch in BATCHES:
            folder = out/arm/batch
            trials = schedule(panel,batch)
            compare(trials,read(folder/"in.json"))
            rows = integers(read(folder/"out.json"))
            compare([t["id"] for t in trials],[g["id"] for g in rows])
            for game in rows:
                name = game["id"]
                games[batch,arm,name] = game["turns"]
                compare(5,len(game["turns"]))
                for i,r in enumerate(game["turns"]):
                    compare([name+"/"+str(i),"worker",1,"",[]],
                            [r["id"],r["actual"],r["calls"],r["reason"],r["played"]["choices"]])
                    f = r["forecast"]
                    depth = f["depth"] if f["stop"]=="clock" else 5
                    key = sha([arm,r["public"],depth])
                    tasks[key] = request(key,r["public"],depth=depth)
        raw = run_search(out/arm/"checks",list(tasks.values()))
        compare(len(tasks),len(raw))
        ref = dict(zip(tasks,raw))
        for batch in BATCHES:
            reports = {}
            for name in STRESS:
                turns = games[batch,arm,name]
                played = [route(r) for r in turns]
                board = panel[name]
                actor = board["current_turn"]
                records = []
                for i,r in enumerate(turns):
                    verify(stable(r),board,arm,ref)
                    f = r["forecast"]
                    compare([actor,actor if i==4 else "",played[i:],1000000-(5-i)],
                            [r["played"]["color"],r["played"]["winner"],f["line"],f["value"]])
                    if arm=="fast":
                        compare(["completed","","won" if i==4 else "retained_win",0 if i==4 else 5-i],
                                [f["status"],f["stop"],f["verification"],f.get("replay_work",0)])
                    for it in f["iterations"]:
                        code = sha([r["public"],it["line"],it["score"]])
                        lines[code] = (code,r["public"],it,50)
                    item = record(r)
                    records.append(dict(item,verification=f["verification"],replay=f.get("replay_work",0)))
                    board = r["settled"]
                states = [[r[k] for k in ("public","settled","played")] for r in turns]
                compare(baseline.setdefault(name,states),states)
                reports[name] = dict(turns=records,commit_us=sum(r["commit_us"] for r in records),
                                    work=sum(r["work"] for r in records))
            results[batch+"/"+arm] = reports
    return dict(games=results,forecasts=replay(godot,out,lines.values()),states=sha(baseline))


def sources():
    compare(read(TIMED)["sources"],timed_sources())
    paths = [TIMED,OPENING,ROOT/"guards.cpp",ROOT/"retained.patch",ROOT.parent/"limits/tick.patch",
             Path("tools/dupre_wraith_wins.py"),Path(__file__),Path("tools/run_dupre_wraith.py")]
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths}


def report(out):
    from dupre_wraith_cost import W, fingerprint
    from time_dupre_wraith_cost import LOCK
    scan = read(out/"diagnostic/scan.json")
    compare(read(LOCK)["prior"]["pair-risk"]["full"],scan["wraith"]["results"])
    control = read(COST)["builds"]["risk"]
    fast = read(out/"build.json")
    compare(fast["worker"],digest(out/"fast/worker.cpp"))
    compare(fast["source"],fingerprint(out/"fast/src"/W.parent))
    for arm,library,search in (("risk",control["library"],control["search"]),
                               ("fast",fast["library"],fast["compiler"]["binary"])):
        compare([library,search],[digest(out/arm/prior.LIB),digest(out/arm/"checks")])
    return dict(sources=sources(),control=control,candidate=fast,scan=scan,
                comparison=read(out/"comparison.json"),followups=read(out/"follow.json"),
                public=read(out/"public-checks.json"),cutoffs=read(out/"cutoffs.json"),
                recoveries=read(out/"recoveries.json"),guards=read(out/"guards.json"),
                lifecycle=read(out/"lifecycle.json"),**read(out/"analysis.json"))


def check_repeat(previous,current):
    # Clock observations, interrupted fifth plies and the set of forecasts
    # reached under the clock can vary. Require the same played transitions.
    for key in ("sources","control","candidate","cutoffs","recoveries","guards","lifecycle","states","followups"):
        compare(previous[key],current[key],key)
    compare(previous["public"]["seeds"],current["public"]["seeds"])
    for name in current["scan"]:
        for key in ("scan","comparison"):
            compare(previous[key][name],current[key][name],name)
        compare(previous["public"]["fixed"][name],current["public"]["fixed"][name],name)


def run_trial(godot,worker,cost,public,out):
    lock = sources()
    scan = diagnostic(godot,worker,cost,public,out/"diagnostic")
    sets = panels(worker,public)
    stage(cost,out/"risk","risk")
    save(out/"build.json",build(godot,worker,cost,out/"fast"))
    collect(godot,out,sets["wraith"])
    save(out/"analysis.json",evaluate(godot,out,sets["wraith"]))
    differential(out,sets,scan)
    save(out/"public-checks.json",public_checks(out,sets))
    save(out/"follow.json",followups(godot,out))
    save(out/"recoveries.json",recoveries(godot,out))
    save(out/"cutoffs.json",cutoffs(out))
    save(out/"guards.json",guards(out))
    save(out/"lifecycle.json",lifecycle(out,sets))
    data = report(out)
    compare(lock,data["sources"])
    save(out/"trials.json",data)
    if ARCHIVE.exists(): check_repeat(read(ARCHIVE),data)
    for key,games in data["games"].items():
        print(key,{k:g["commit_us"] for k,g in games.items()})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","cost","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--public",type=Path,help="Optional hash-locked public snapshots from the first review")
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a new external directory")
    out.mkdir()
    run_trial(str(args.godot.resolve()),args.worker.resolve(),args.cost.resolve(),args.public,out)

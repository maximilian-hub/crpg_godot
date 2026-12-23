"""Check Wraith defenses, the six earlier kings and both worker dispatch designs."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import play_request, run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_cost import WORKER, WORKER_LOCK, build, prior
from dupre_wraith_horizon import earlier, cases, expensive_bait
from dupre_wraith_worker import PAIR, boards_for_play, tasks, interruptions
from run_dupre_challenger import stable
from run_dupre_native_worker import run
from run_dupre_wraith_horizon import MAIN
from run_dupre_wraith_limits import selected
from run_dupre_wraith_targets import integers
from run_dupre_wraith_worker import check_row, faults, handoff, replay, route, safety
from time_dupre_wraith_cost import BASE, LOCK, ROOT, panel as earlier_panel

ARMS = ("pair","risk","split")
ARCHIVE = ROOT/"checks.json"


def collect(godot,folder,panel,extra,reverse=False):
    groups = tasks(panel,extra)
    for group,batch in groups.items():
        if reverse: batch.reverse()
        run(godot,folder,folder,group,str(folder/"player.gd"),batch)
        print(folder.name,group,len(batch),flush=True)
    run(godot,folder,folder,"interrupt",str(folder/"interrupt.gd"),interruptions(panel,extra))
    missing = [dict(t,follow=False) for t in groups["fixed"] if t["work"]==840]
    run(godot,folder,folder,"missing",str(folder/"player.gd"),missing,"missing")


def defenses(godot,folder):
    prior.substitute(ROOT/"rounds.gd",folder/"rounds.gd",
                     [("res://"+str(WORKER/"player.gd"),str(folder/"player.gd"))])
    boards = cases()
    boards = {**{k:boards[k] for k in MAIN},**expensive_bait()}
    jobs = [dict(play_request(request(k,p,work=840,ms=7000)),rounds=int(k[0])//2)
            for k,p in boards.items()]
    return run(godot,folder,folder,"rounds",str(folder/"rounds.gd"),jobs)


def ordinary_jobs(worker):
    from dupre_mixed import positions, overlapping
    boards = {k.split(".")[0]:r["position"] for k,r in zip(read(BASE)["boards"],earlier_panel(worker))}
    boards.update(positions())
    boards.update(overlapping())
    return [play_request(request(k+"/"+str(w),p,work=w,ms=7000))
            for k,p in boards.items() for w in (840,-1)]


def ordinary(godot,folder,worker):
    # Observe Quarterly's grant owner along with promotions and reactions.
    prior.substitute(folder/"player.gd",folder/"ordinary.gd",[
        ("board.primary_action_committed.connect(primary)",
         "var grant := func(king, _target, _options): prompts.append(king.color)\n"
         "\tboard.movement_type_selection_requested.connect(grant)\n"
         "\tboard.primary_action_committed.connect(primary)"),
        ("board.primary_action_committed.disconnect(primary)",
         "board.movement_type_selection_requested.disconnect(grant)\n"
         "\tboard.primary_action_committed.disconnect(primary)")])
    run(godot,folder,folder,"ordinary_play",str(folder/"ordinary.gd"),ordinary_jobs(worker))


def check_games(folder,worker,horizon):
    # The full prior play-through is pinned, including depths and work at
    # each move. Reconstruct each game from the actual worker decisions.
    previous = read(horizon/"rounds.json")
    compare(read(LOCK)["play"]["transcript"],sha(previous))
    baseline = "pair" if folder.name=="pair" else "pair-risk"
    rows = integers(stable(read(folder/"rounds/out.json")))
    inputs = {**cases(),**expensive_bait()}
    compare([*MAIN,*expensive_bait()],[r["id"] for r in rows])
    played = {}
    for row in rows:
        key = row["id"]
        board = inputs[key]
        moves,depth,work = [],[],[]
        for turn in row["turns"]:
            expected, = run_search(folder/"checks",[request(turn["id"],turn["public"],work=840)])
            check_row(turn,board,expected)
            moves.append(notation(route(turn)))
            depth.append(expected["depth"])
            work.append(expected["resolutions"])
            board = turn["settled"]
            if "reply" in turn:
                moves.append(turn["reply"])
                board = turn["after"]
        played[key] = dict(moves=moves,depth=depth,work=work,result=board["battle"]["result"])
        compare(previous[baseline+"/"+key+"/840"],played[key],key)
    games = dict(played=played,transcript=sha(rows),turns=sum(len(r["turns"]) for r in rows))
    batch = ordinary_jobs(worker)
    rows = integers(stable(read(folder/"ordinary_play/out.json")))
    compare([t["id"] for t in batch],[r["id"] for r in rows])
    expected = run_search(folder/"checks",[request(r["id"],r["public"],work=t["work"])
                                          for t,r in zip(batch,rows)])
    compare(len(rows),len(expected))
    prompts = {}
    for t,r,s in zip(batch,rows,expected):
        check_row(r,t["position"],s)
        if r["played"]["choices"]:
            prompts[t["id"]] = [a["owner"]+"/"+a["kind"] for a in r["played"]["choices"]]
    return dict(defenses=games,ordinary=dict(inputs=sha(batch),count=len(rows),
                prompts=prompts,transcript=sha(rows)))


def check_panel(folder,boards,panel,extra,truth):
    from dupre_wraith_worker import CONTROL
    from run_dupre_wraith_limits import guard
    compare(read(CONTROL)["guard"],guard(folder/"checks",boards,truth))
    groups = tasks(panel,extra)
    rows,stats = replay(folder,groups)
    base = read(WORKER_LOCK)["arms"]["pair"]
    earlier_arm = "pair" if folder.name=="pair" else "pair-risk"
    if earlier_arm=="pair": compare(base["stats"],stats)
    else: compare(dict(base["stats"],transcript=stats["transcript"]),stats)
    observed = dict(faults=faults(folder,rows),execution=handoff(rows),
                    safety={n:safety(rows,panel,truth,n) for n in ("reserve","0","840")})
    for k,v in observed.items(): compare(base[k],v,k)
    windows = {}
    for k,v in read(PAIR)["risk"].items():
        windows[k] = [i for i in range(v["limits"])
                      if not selected(truth[k],route(rows[k+"/"+str(i)]))["safe"]]
    lock = read(LOCK)["prior"][earlier_arm]
    compare(lock["windows"],sha(windows))
    compare(lock["unsafe"],sum(map(len,windows.values())))
    return dict(**observed,stats=stats,windows=sha(windows),limits=len(groups["sweep"]),
                unsafe={k:len(w) for k,w in windows.items()})


def extended(godot,folder,panel,truth):
    """Cover the slower iteration's tail, including the rejected rook regression."""
    jobs = []
    sweep = read(PAIR)["risk"]
    for k,v in read(LOCK)["extra"].items():
        compare(sweep[k]["limits"],v["first"])
        for w in range(v["first"],v["last"]+1):
            jobs.append(play_request(request(k+"/"+str(w),panel[k],work=w,ms=7000)))
    rows,_ = run(godot,folder,folder,"extended",str(folder/"player.gd"),jobs)
    rows = integers(stable(rows))
    expected = run_search(folder/"checks",[request(r["id"],r["public"],work=t["work"])
                                          for t,r in zip(jobs,rows)])
    compare(len(jobs),len(expected))
    for t,r,s in zip(jobs,rows,expected):
        check_row(r,t["position"],s)
        require(selected(truth[t["id"].split("/")[0]],route(r))["safe"],"Lost "+t["id"])
    return dict(safe=len(jobs),transcript=sha(rows))


def sources():
    import run_dupre_wraith_worker as w
    import run_dupre_wraith_horizon as h
    for module in (w,h):
        compare(read(module.ARCHIVE)["sources"],module.sources())
    paths = [LOCK,BASE,WORKER_LOCK,ROOT/"dispatch.patch",ROOT/"rounds.gd"]
    paths += [Path("tools")/name for name in ("dupre_wraith_cost.py","run_dupre_wraith_cost.py",
              "time_dupre_wraith_cost.py","dupre_mixed.py","dupre_wraith_targets.py",
              "dupre_native_coverage.py","run_dupre_native_generator.py","check_dupre_native.py",
              "run_dupre_challenger.py","run_dupre_wraith_targets.py","time_dupre_wraith_pursuit.py")]
    return {str(p):digest(p) for p in paths}


def report(out):
    builds = {}
    arms = {}
    for arm in ARMS:
        folder = out/arm
        builds[arm] = read(folder/"build.json")
        arms[arm] = dict(**read(folder/"panel.json"),**read(folder/"games.json"),
                         extra=read(folder/"extra.json"),stress=read(folder/"stress.json"))
    compare(arms["risk"],arms["split"],"dispatch")
    for k in ("ordinary","faults","safety","execution","stress"):
        compare(arms["pair"][k],arms["risk"][k],k)
    return dict(sources=sources(),builds=builds,arms=arms)


def run_trial(godot,worker,mixed,horizon,out,reverse):
    from dupre_wraith_cost import stress
    before = sources()
    boards,_,truth = earlier(worker)
    panel,extra = boards_for_play(boards)
    compare(read(WORKER_LOCK)["inputs"],sha([panel,extra]))
    for arm in reversed(ARMS) if reverse else ARMS:
        folder = out/arm
        info = build(godot,worker,mixed,horizon,folder,arm)
        save(folder/"build.json",info)
        collect(godot,folder,panel,extra,reverse)
        defenses(godot,folder)
        ordinary(godot,folder,worker)
        save(folder/"extra.json",extended(godot,folder,panel,truth))
        save(folder/"games.json",check_games(folder,worker,horizon))
        save(folder/"panel.json",check_panel(folder,boards,panel,extra,truth))
        save(folder/"stress.json",stress(folder,worker,boards,panel))
    results = report(out)
    compare(before,results["sources"])
    save(out/"checks.json",results)
    if ARCHIVE.exists(): compare(read(ARCHIVE),results)
    for name,item in results["arms"].items():
        print(name,sum(item["unsafe"].values()),"unsafe limits out of",item["limits"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","mixed","horizon","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--reverse",action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a fresh directory outside the project")
    out.mkdir()
    run_trial(str(args.godot.resolve()),args.worker.resolve(),args.mixed.resolve(),
              args.horizon.resolve(),out,args.reverse)

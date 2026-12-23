"""Compare disposable Wraith workers with the two pinned standalone searches."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_limits import oracle, positions
from dupre_wraith_worker import (ARMS, CONTROL, LIMITS, PAIR, ROOT, W, boards_for_play,
                                 build, harness, interruptions, stress, tasks)
from probe_dupre_wraith_order import variations
from run_dupre_challenger import stable
from run_dupre_native_coverage import inventory
from run_dupre_native_worker import run
from run_dupre_wraith_limits import selected
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"checks.json"


def sources():
    paths = [CONTROL,PAIR,LIMITS/"order.json",ROOT/"player.gd",ROOT/"interrupt.gd"]
    paths += [W/f for f in ("worker.cpp","worker.hpp","stress.cpp","ticket.gd","cpu.gd","lifecycle.gd")]
    paths += [W.parent/f for f in ("slime/cpu.gd","handoff/cpu.gd","mixed/ticket.patch")]
    paths += [Path("tools")/f for f in ("dupre_wraith_worker.py","run_dupre_wraith_worker.py",
        "dupre_supplement.gd","run_dupre_native_worker.py","run_dupre_mixed.py",
        "run_dupre_wraith_limits.py","probe_dupre_wraith_order.py","probe_dupre_wraith_pair.py")]
    paths += [Path("scripts")/f for f in ("ai/chess_cpu_player.gd","core/chess_model.gd",
        "core/classic_core_live_bridge.gd","ai/dupre_classic_core_backend.gd","state/chess_position_codec.gd")]
    return {str(p):digest(p) for p in paths}


def reference(godot,out):
    boards = {r["id"]:r for r in inventory(godot,out)[0]}
    panel = positions(boards)
    truth = {r["id"]:r for r in oracle(godot,out,panel)}
    compare(read(CONTROL)["reference"]["oracle"],sha(truth))
    (out/"ordering").mkdir()
    extra = oracle(godot,out/"ordering",variations(panel))
    compare(read(LIMITS/"order.json")["extra"],sha(extra))
    truth.update({r["id"]:r for r in extra})
    return boards,truth


def collect(godot,folder,arm,panel,extra,reverse):
    folder.mkdir()
    info = build(godot,folder,arm)
    harness(folder)
    for group,batch in tasks(panel,extra).items():
        if reverse: batch.reverse()
        run(godot,folder,folder,group,str(folder/"player.gd"),batch)
        print(arm,group,len(batch),flush=True)
    run(godot,folder,folder,"interrupt",str(folder/"interrupt.gd"),interruptions(panel,extra))
    missing = [t for t in tasks(panel,extra)["fixed"] if t["work"]==840]
    run(godot,folder,folder,"missing",str(folder/"player.gd"),[dict(t,follow=False) for t in missing],"missing")
    return dict(build=info,stress=stress(folder,panel))


def route(row):
    return {k:v for k,v in row["selected"].items() if k not in ("color","piece_type")}


def check_row(row,board,expected,reason=""):
    """Check the submitted action independently of its forecast and grading."""
    name = row["id"]
    compare(dict(board,random_states=row["public"]["random_states"]),row["public"],name)
    played = row["played"]
    move = route(row)
    compare(board["current_turn"],played["color"],name)
    compare(played["color"],row["selected"]["color"],name)
    compare({k:v for k,v in move.items() if k!="promotion"},
            {k:v for k,v in played.items() if k not in ("color","choices","winner","next")},name)
    compare([played["next"],played["winner"]],[row["settled"]["current_turn"],row["settled"]["battle"]["result"]],name)
    if "promotion" in move:
        compare(dict(owner=played["color"],kind="promotion",option=move["promotion"]),played["choices"][0],name)
    elif played["choices"] and played["choices"][0]["kind"]=="promotion":
        compare("queen",played["choices"][0]["option"],name)
    if reason:
        compare(["emergency",reason,int(reason!="deadline")],[row["actual"],row["reason"],row["calls"]],name)
        compare({"status":"unsupported"} if reason=="unsupported" else {},row["forecast"],name)
        if reason=="unsupported": compare(row["forecast"],expected,name)
        return
    status = expected["status"]
    fallback = status if status in ("unverified_fallback","all_refuted") else ""
    compare(["worker",fallback,1],[row["actual"],row["reason"],row["calls"]],name)
    compare(expected["line"][0],move,name)
    # The worker omits earlier root tables and adds the live legal count.
    # Keep every other field, including the attempted iteration and bounds.
    actual = dict(row["forecast"])
    legal = actual.pop("legal")
    require(legal>0 and expected["stop"] in ("","work"),"Unexpected stop "+name)
    if expected["depth"]: compare(len(expected["tables"][0]),legal,name)
    compare(integers({k:v for k,v in expected.items() if k!="tables"}),actual,name)


def replay(folder,groups):
    """Re-run the actual public requests without wall deadlines, in bounded batches."""
    jobs = []
    rows = {}
    for group,batch in groups.items():
        raw = read(folder/group/"out.json")
        by_id = {r["id"]:r for r in raw}
        compare(len(raw),len(by_id))
        compare(sorted(t["id"] for t in batch),sorted(by_id))
        for t in batch:
            name = t["id"]
            require(name not in rows,"Repeated decision "+name)
            r = integers(stable(by_id[name]))
            rows[name] = r
            if group=="reserve":
                check_row(r,t["position"],None,"deadline")
                continue
            k = name.split("/")[0]
            reject = k in ("charge48","win44") or k.startswith("boundary.") and t["work"]>=3
            jobs.append((r,t["position"],t["work"],"unsupported" if reject else ""))
            compare(t["follow"],"follow" in r,name)
            if "follow" in r:
                compare(r["played"]["color"],r["played"]["next"],name)
                compare(name+".follow",r["follow"]["id"])
                jobs.append((r["follow"],r["settled"],t["work"],""))
    for i in range(0,len(jobs),64):
        part = jobs[i:i+64]
        results = run_search(folder/"checks",[request(r["id"],r["public"],work=w) for r,_,w,_ in part])
        for (r,p,w,reason),s in zip(part,results):
            check_row(r,p,s,reason)
            if s.get("stop")=="work": compare(w,s["resolutions"])
            if reason:
                reserve = rows[r["id"].split("/")[0]+"/reserve"]
                compare(reserve["selected"],r["selected"])
                compare(reserve["settled"],r["settled"])
    return rows,dict(executed=len(rows),follow=len(jobs)-len(rows)+len(groups["reserve"]),
                     comparisons=len(jobs),rejected=sum(bool(j[-1]) for j in jobs),transcript=sha(rows))


def safety(rows,panel,truth,limit):
    unsafe,missed = {},{}
    wins = 0
    for key in panel:
        row = rows[key+"/"+limit]
        plan = selected(truth[key],route(row))
        if not plan["safe"]: unsafe[key] = notation(plan["move"])
        if plan["direct"]:
            compare(row["played"]["color"],row["played"]["winner"],key)
            wins += 1
        elif any(p["direct"] for p in truth[key]["plans"]):
            missed[key] = notation(plan["move"])
    return dict(boards=len(panel),unsafe=unsafe,direct=wins,missed=missed)


def sweep(rows,truth,arm):
    unsafe = {}
    for k,v in read(PAIR)["risk"].items():
        failures = []
        for i in range(v["limits"]):
            r = rows[k+"/"+str(i)]
            if not selected(truth[k],route(r))["safe"]: failures.append(i)
        compare(v["before" if arm=="control" else "after"],len(failures),k)
        if failures:
            compare(list(range(failures[0],failures[-1]+1)),failures,k)
            unsafe[k] = [failures[0],failures[-1]]
    return unsafe


def verify_chase(row):
    move = route(row)
    compare("knight",move["promotion"])
    follow = row["follow"]
    target = route(follow)["piece_id"]
    require(target!=move["piece_id"],"Promotion retained pawn ID")
    entity, = row["settled"]["autonomous_entities"]
    compare(target,entity["target_piece_id"])
    compare([route(follow)],row["forecast"]["line"][1:])
    compare("won",follow["forecast"]["verification"])
    compare(row["played"]["color"],follow["played"]["winner"])
    return dict(first=notation(move),target=target,win=notation(route(follow)))


def handoff(rows):
    orders = {}
    for k in ("impact.insertion","impact.sorted"):
        row = rows[k+"/840"]
        c = row["played"]["choices"]
        compare([["split","white"]]*2+[["raise_dead","black"]]*2,[[a["kind"],a["owner"]] for a in c])
        orders[k] = dict(value=row["forecast"]["value"],last=c[-1]["option"])
    compare([0,-10],[p["value"] for p in orders.values()])
    require(orders["impact.insertion"]["last"]!=orders["impact.sorted"]["last"],"Lost impact order")
    chase = {}
    for side in ("white","black"):
        chase[side] = verify_chase(rows["chase."+side+"/840"])
        for work in (0,1,4,5):
            row = rows["promotion."+side+"/"+str(work)]
            compare("queen" if work==5 else None,route(row).get("promotion"))
            compare([dict(owner=side,kind="promotion",option="queen")],row["played"]["choices"])
        compare(["none","won"],[rows["contact."+side+"/"+str(i)]["forecast"]["verification"] for i in (19,20)])
        compare(["last_completed","last_completed","unsupported"],
                [rows["boundary."+side+"/"+str(i)]["forecast"]["status"] for i in (1,2,3)])
    return dict(orders=orders,chase=chase)


def faults(folder,rows):
    missing = integers(stable(read(folder/"missing/out.json")))
    expired = {r["id"].split("/")[0]:r for r in rows.values() if r["reason"]=="deadline"}
    compare(sorted(expired),sorted(r["id"].split("/")[0] for r in missing))
    for r in missing:
        original = expired[r["id"].split("/")[0]]
        compare(dict(original,id=r["id"],calls=1,reason="missing"),r,r["id"])
    logs = integers(stable(read(folder/"interrupt/out.json")))
    coverage = Counter()
    for r in logs:
        fault,name = r["id"].split(".",1)
        coverage[fault] += 1
        if fault=="ready_expire":
            compare(["emergency","deadline",expired[name]["selected"]],[r["player"],r["fallback"],r["move"]])
        if fault in ("cancel_prompt","disable_prompt"):
            compare([0,"rook",1,1],[r["stale_answers"],r["target"],r["actions"],r["choices"]])
        if fault in ("split_first","split_second","raise"):
            compare([int(fault=="split_second"),1,1 if fault=="raise" else 2],
                    [r["before"],r["actions"],r["choices"]])
        if fault not in ("auto","replace","ready_expire","cancel_prompt","disable_prompt","split_first","split_second","raise"):
            compare([0,0],[r["actions"],r["choices"]])
    return dict(cases=len(logs),coverage=dict(coverage),missing=len(missing),transcript=sha(logs))


def evaluate(folder,arm,panel,extra,truth):
    groups = tasks(panel,extra)
    rows,stats = replay(folder,groups)
    compare(len(groups["sweep"]),sum(v["limits"] for v in read(PAIR)["risk"].values()))
    statuses = Counter()
    prompts = Counter()
    for r in rows.values():
        for row in ([r,r["follow"]] if "follow" in r else [r]):
            label = row["forecast"]["status"] if row["actual"]=="worker" else "emergency."+row["reason"]
            statuses[label] += 1
            for answer in row["played"]["choices"]: prompts[answer["owner"]+"/"+answer["kind"]] += 1
    examples = {}
    for k,limits in (("delay.white",[138,139,153,156,157]),("engulf_loss.white",[9,10,32,33]),
                     ("engulf_loss.black",[9,10,32,33])):
        examples[k] = []
        for work in limits:
            row = rows[k+"/"+str(work)]
            move = route(row)
            f = row["forecast"]
            examples[k].append([work,notation(move),f["depth"],f["status"],selected(truth[k],move)["safe"]])
    return dict(stats=stats,statuses=dict(statuses),prompts=dict(prompts),faults=faults(folder,rows),
                execution=handoff(rows),limits=len(groups["sweep"]),unsafe=sweep(rows,truth,arm),examples=examples,
                safety={n:safety(rows,panel,truth,n) for n in ("reserve","0","840")})


def changes(before,after):
    saved = {}
    risk = read(PAIR)["risk"]
    for k,v in risk.items():
        def losses(data):
            interval = data["unsafe"].get(k)
            return set(range(interval[0],interval[1]+1)) if interval else set()
        old,new = losses(before),losses(after)
        compare(v["saves"],sorted(old-new),k)
        compare([],sorted(new-old),k)
        if old-new: saved[k] = len(old-new)
    for key in ("faults","safety","execution"): compare(before[key],after[key],key)
    return saved


def run_trial(godot,out,reverse):
    files = sources()
    boards,truth = reference(godot,out)
    panel,extra = boards_for_play(boards)
    arms = {}
    for arm in (reversed(ARMS) if reverse else ARMS):
        folder = out/arm
        info = collect(godot,folder,arm,panel,extra,reverse)
        arms[arm] = dict(**info,**evaluate(folder,arm,panel,extra,truth))
        print(arm,arms[arm]["stats"],flush=True)
    results = dict(sources=files,inputs=sha([panel,extra]),arms=arms,
                   saved=changes(arms["control"],arms["pair"]))
    compare(files,sources())
    save(out/"checks.json",results)
    if ARCHIVE.exists(): compare(read(ARCHIVE),results)
    print("Newly safe work limits",results["saved"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--reverse",action="store_true")
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a fresh directory outside the project")
    out.mkdir()
    run_trial(str(args.godot.resolve()),out,args.reverse)

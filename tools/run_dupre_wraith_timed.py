"""Two counterbalanced batches of actual Wraith decisions under the seven-second clock."""
import argparse
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import play_request, run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_cost import WORKER, ordered_player, prior
from dupre_wraith_horizon import cases, earlier, expensive_bait
from run_dupre_challenger import stable
from run_dupre_native_worker import run
from run_dupre_wraith_cost import ARCHIVE as COST, ROOT as PREVIOUS, sources as cost_sources
from run_dupre_wraith_horizon import MAIN, PACKED
from run_dupre_wraith_limits import selected
from run_dupre_wraith_targets import integers
from run_dupre_wraith_worker import check_row, route

ROOT = PREVIOUS.parent/"timed"
ARCHIVE = ROOT/"trials.json"
STRESS = ("pass_raise.white","pass_raise.black")
ARMS = ("pair","risk")
BATCHES = ("forward","reverse")
SUPPLEMENT = Path("tools/dupre_supplement.gd")


def jobs(panel,reverse=False):
    def job(key,pos,**options):
        return dict(play_request(request(key,pos,work=-1,ms=7000)),**options)
    # Rotate the packed boards so that each starts a block once.
    packed = [job(k+"/"+str(i),panel[k],respond=k=="wraith42")
              for i in range(3) for k in PACKED[i:]+PACKED[:i]]
    positions = cases()
    traps = {**{k:positions[k] for k in MAIN},**expensive_bait()}
    games = [job(k,p,rounds=int(k[0])//2) for k,p in traps.items()]
    stress = [job(k,panel[k]) for k in STRESS]
    if reverse:
        for group in (packed,games,stress): group.reverse()
    return packed+games+stress


def stage(cost,folder,arm):
    lock = read(COST)
    compare(lock["sources"],cost_sources())
    source = cost/arm
    info = lock["builds"][arm]
    folder.mkdir()
    for name,expected in ((prior.LIB,info["library"]),("checks",info["search"]),
                          (prior.CONFIG,read(prior.OPENING/"worker.json")["worker"]["config"])):
        shutil.copyfile(source/name,folder/name)
        compare(expected,digest(folder/name))
    (folder/"checks").chmod(0o755)
    ordered_player(folder)
    # Preserve the verified worker and the existing replay assertions.
    # Add timestamps only to the outer test harness.
    prior.substitute(SUPPLEMENT,folder/"base.gd",[
        ('"elapsed_us":elapsed, "score"', '"begin_us":began, "elapsed_us":elapsed, "score"')])
    prior.substitute(WORKER/"player.gd",folder/"player.gd",[
        ("res://"+str(SUPPLEMENT),str(folder/"base.gd")),
        ("res://tools/dupre_native/handoff/cpu.gd",str(folder/"ordered/guard.gd")),
        ('"public":job.position,','"begin_us":row.begin_us, "think_us":row.elapsed_us, "public":job.position,'),
        ('board.primary_action_committed.connect(primary)',
         'var grant := func(king, _target, _options): prompts.append(king.color)\n'
         '\tboard.movement_type_selection_requested.connect(grant)\n'
         '\tboard.primary_action_committed.connect(primary)'),
        ('board.primary_action_committed.disconnect(primary)',
         'board.movement_type_selection_requested.disconnect(grant)\n'
         '\tboard.primary_action_committed.disconnect(primary)')])
    prior.substitute(ROOT/"observer.gd",folder/"observer.gd",[
        ("res://"+str(WORKER/"player.gd"),str(folder/"player.gd"))])
    prior.substitute(PREVIOUS/"rounds.gd",folder/"rounds.gd",[
        ("res://"+str(WORKER/"player.gd"),str(folder/"observer.gd"))])


def turns(row):
    if "turns" in row: return row["turns"]
    return [row,row["response"]] if "response" in row else [row]


def collect(godot,out,panel):
    for batch in BATCHES:
        reverse = batch=="reverse"
        for arm in ARMS[::-1] if reverse else ARMS:
            folder = out/arm
            records,_ = run(godot,folder,folder,batch,str(folder/"rounds.gd"),jobs(panel,reverse))
            rows = [r for record in records for r in turns(record)]
            print(batch,arm,len(rows),"primaries",sum(r["actual"]=="emergency" for r in rows),
                  "emergencies",[(r["id"],r["forecast"].get("depth"),round(r["commit_us"]/1000))
                  for r in rows if r["id"] in STRESS or r["id"].endswith("/0")],flush=True)


def follow(godot,out,panel):
    # Separate from both paired batches. Can the candidate actually finish
    # its projected win if asked to think again after every forced pass?
    folder = out/"risk"
    prior.substitute(ROOT/"retained.gd",folder/"retained.gd",[
        ("res://"+str(ROOT/"observer.gd"),str(folder/"observer.gd"))])
    trials = [t for t in jobs(panel) if t["id"] in STRESS]
    rows,_ = run(godot,folder,folder,"retained",str(folder/"retained.gd"),trials)
    for game in rows:
        print(game["id"],[(notation(route(r)),round(r["commit_us"]/1000),r["played"]["winner"])
                           for r in integers(game["turns"])],flush=True)


def adjacent(godot,out,panel):
    """Cross-check latency drift with short, adjacent pairs, without the stress tests."""
    from itertools import permutations
    from time_dupre_wraith_pursuit import child_seconds
    packed = jobs(panel)[:3]
    for i,order in enumerate(permutations(packed)):
        name = "latency"+str(i)
        for arm in ARMS[::-1] if i%2 else ARMS:
            folder = out/arm
            start = child_seconds()
            rows,_ = run(godot,folder,folder,name,str(folder/"rounds.gd"),list(order))
            cpu = round((child_seconds()-start)*1e6)
            require(cpu>0,"Missing process CPU")
            save(folder/name/"cpu.json",cpu)
            print(name,arm,cpu,sum(r["commit_us"] for r in rows),flush=True)


def sources():
    compare(read(COST)["sources"],cost_sources())
    paths = [COST,ROOT/"observer.gd",ROOT/"retained.gd",Path(__file__),
             Path("tools/dupre_supplement.py"),Path("tools/run_dupre_native_search.py")]
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths}


def verify(row,board,arm,ref):
    """Compare every finished iteration. Never count unfinished nodes as another ply."""
    f = row["forecast"]
    if row["actual"]=="emergency":
        compare(dict(board,random_states=row["public"]["random_states"]),row["public"])
        compare(row["selected"]["color"],board["current_turn"])
        require(row["reason"] and f in ({},{"status":"unsupported"}),"Incorrect emergency label")
        return
    compare(["worker",1],[row["actual"],row["calls"]])
    key = sha([arm,row["public"],f["depth"] if f["stop"]=="clock" else 5])
    expected = ref[key]
    if f["stop"]!="clock":
        compare("",f["stop"])
        check_row(row,board,expected)
        return
    # A time stop can occur between any two polls, even within one resolution.
    # Replay just the completed depth and compare its result and full root table.
    compare(dict(board,random_states=row["public"]["random_states"]),row["public"])
    compare(["last_completed",""],[f["status"],row["reason"]])
    compare(expected["line"][0],route(row))
    for field in ("depth","iterations","root_rows","line","value"):
        compare(integers(expected[field]),f[field],field)
    compare(len(f["root_rows"]),f["legal"])
    require(0<f["depth"]<5 and f["depth"]<=f["attempted"]<=f["depth"]+1,"Unexpected depth")
    for k in ("resolutions","nodes","leaves","cutoffs"):
        require(f[k]>=expected[k],"Counter fell at handoff "+k)


def record(r):
    f = r["forecast"]
    iterations = f.get("iterations",[])
    times = [r[k] for k in ("ticket_us","submit_us","think_us","commit_us")]
    require(times==sorted(times) and times[0]>=0,"Out of order timestamps")
    if r["actual"]=="worker":
        require(0<f["call_us"]<=r["think_us"],"Missing worker timing")
    return dict(id=r["id"],public=sha(r["public"]),settled=sha(r["settled"]),
                player=r["actual"],reason=r["reason"],calls=r["calls"],move=notation(route(r)),
                actor=r["played"]["color"],winner=r["played"]["winner"],
                status=f.get("status",""),stop=f.get("stop",""),depth=f.get("depth",0),
                attempted=f.get("attempted",0),work=f.get("resolutions",0),cutoffs=f.get("cutoffs",0),
                value=f.get("value"),forecast=[notation(m) for m in f.get("line",[])],
                think_us=r["think_us"],commit_us=r["commit_us"],submit_us=r["submit_us"],
                ticket_us=r["ticket_us"],call_us=f.get("call_us",0),
                iterations=[[i["resolutions"],i["elapsed_us"],i["score"]] for i in iterations])


def load_rows(out,panel):
    data = {}
    for arm in ARMS:
        for batch in (*BATCHES,*(["retained"] if arm=="risk" else [])):
            folder = out/arm/batch
            tasks = jobs(panel,batch=="reverse")
            if batch=="retained": tasks = [t for t in tasks if t["id"] in STRESS]
            compare(tasks,read(folder/"in.json"))
            raw = integers(read(folder/"out.json"))
            compare([t["id"] for t in tasks],[r["id"] for r in raw])
            data[arm,batch] = list(zip(tasks,raw))
    return data


def reference(out,data):
    ref = {}
    for arm in ARMS:
        tasks = {}
        for (name,_),group in data.items():
            if name!=arm: continue
            for _,game in group:
                for r in turns(game):
                    if r["actual"]!="worker": continue
                    f = r["forecast"]
                    depth = f["depth"] if f["stop"]=="clock" else 5
                    key = sha([arm,r["public"],depth])
                    tasks[key] = request(key,r["public"],depth=depth)
        compare(read(COST)["builds"][arm]["search"],digest(out/arm/"checks"))
        raw = run_search(out/arm/"checks",list(tasks.values()))
        compare(len(tasks),len(raw))
        ref.update(zip(tasks,raw))
    return ref


def queen(godot,out,examples):
    """Independently enumerate replies and every outcome for the played primary."""
    from run_dupre_native_search import group
    from run_dupre_wraith_play import ORACLE
    jobs = [dict(id=k,position=r["public"],reply=route(r)) for k,r in examples.items()]
    results = group(godot,out/"queen",jobs,ORACLE)
    report = {}
    for result in results:
        key = result["id"]
        r = examples[key]
        q, = [u["id"] for u in r["public"]["pieces"] if u["type"]=="queen" and u["color"]=="black"]
        def alive(turn): return any(u["id"]==q for u in turn["settled"]["pieces"])
        compare(result["queen"],alive(r))
        replies = result["replies"]
        require(replies and all(t["answers"]>0 for t in replies),"Unresolved reply")
        report[key] = dict(queen=alive(r),legal=len(replies),outcomes=sum(t["answers"] for t in replies),
                           losses=sum(t["losses"] for t in replies),
                           captures=[notation(t["move"]) for t in replies if t["captures"]],
                           transcript=sha(result))
    return report


def latency(out,panel,baseline):
    from itertools import permutations
    observations = []
    for i,tasks in enumerate(permutations(jobs(panel)[:3])):
        item = {}
        for arm in ARMS[::-1] if i%2 else ARMS:
            folder = out/arm/("latency"+str(i))
            compare(list(tasks),read(folder/"in.json"))
            raw = integers(read(folder/"out.json"))
            compare([t["id"] for t in tasks],[g["id"] for g in raw])
            roots,replies = {},[]
            for game in raw:
                compare(stable(baseline[arm,game["id"]]),stable(game))
                roots[game["id"].split("/")[0]] = game["commit_us"]
                if "response" in game: replies.append(game["response"]["commit_us"])
            item[arm] = dict(roots=roots,replies=replies,cpu_us=read(folder/"cpu.json"))
        observations.append(item)
    return observations


def evaluate(godot,out,panel,truth,data,ref):
    from run_dupre_wraith_horizon import replay
    reports = {}
    lines,examples,baseline = {},{},{}
    for (arm,batch),items in data.items():
        rows = []
        for t,game in items:
            key = game["id"].split("/")[0]
            if batch=="forward" and key in PACKED: baseline[arm,game["id"]] = game
            board = t["position"]
            for i,r in enumerate(turns(game)):
                verify(stable(r),board,arm,ref)
                for it in r["forecast"].get("iterations",[]):
                    cost = 50 if arm=="risk" else 0
                    label = sha([r["public"],it["line"],it["score"],cost])
                    lines[label] = (label,r["public"],it,cost)
                item = record(r)
                item["case"] = "reply" if key=="wraith42" and i else key
                if not i and key in (*PACKED,*STRESS):
                    item["safe"] = selected(truth[key],route(r))["safe"]
                if key=="wraith42":
                    queen_id, = [u["id"] for u in t["position"]["pieces"]
                                 if u["color"]=="black" and u["type"]=="queen"]
                    item["queen"] = any(u["id"]==queen_id for u in r["settled"]["pieces"])
                    if not i:
                        h = sha([r["public"],route(r)])
                        examples[h] = r
                        item["safety_check"] = h
                if "reply" in r: item["shuffle"] = r["reply"]
                board = r.get("after",r["settled"])
                item["result"] = board["battle"]["result"]
                rows.append(item)
        reports[batch+"/"+arm] = dict(inputs=sha([t for t,_ in items]),
                                      transcript=sha([g for _,g in items]),rows=rows)
    return dict(sources=sources(),builds={k:read(COST)["builds"][k] for k in ARMS},
                requests=len(ref),standalone=sha(ref),batches=reports,
                latency=latency(out,panel,baseline),queen=queen(godot,out,examples),
                replay=replay(godot,out,list(lines.values())))


def run_trial(godot,worker,cost,out):
    lock = sources()
    _,panel,truth = earlier(worker)
    for arm in ARMS: stage(cost,out/arm,arm)
    collect(godot,out,panel)
    follow(godot,out,panel)
    adjacent(godot,out,panel)
    data = load_rows(out,panel)
    ref = reference(out,data)
    save(out/"reference.json",ref)
    results = evaluate(godot,out,panel,truth,data,ref)
    compare(lock,results["sources"])
    save(out/"trials.json",results)
    print(results["replay"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","cost","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a new external directory")
    out.mkdir()
    run_trial(str(args.godot.resolve()),args.worker.resolve(),args.cost.resolve(),out)

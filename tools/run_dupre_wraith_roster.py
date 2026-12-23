"""Seven-second worker trials for the six earlier kings, with separate reaction controls."""
import argparse
from pathlib import Path
import shutil
from statistics import geometric_mean, median

from check_dupre_native import compare
from check_dupre_slime_planning import ARCHIVE as PLANNING, CHALLENGES
from dupre_native_coverage import notation, request
from dupre_native_depth import play_request, run_search
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_mixed import ARCHIVE as MIXED
from run_dupre_native_worker import run
from run_dupre_wraith_cost import ordinary_jobs
from run_dupre_wraith_targets import integers
from run_dupre_wraith_timed import (ARCHIVE as TIMED, COST, ROOT as CLOCK, prior, record,
                                   sources as timed_sources, stage)
from run_dupre_wraith_worker import check_row, route
from time_dupre_wraith_pursuit import child_seconds

ROOT = CLOCK.parent/"roster"
ARCHIVE = ROOT/"trials.json"
ARMS = ("six","risk","split","mixed")
BATCHES = ("forward","reverse")
PLANS = ("cannon158","cannon34","promotion","race","quarterly100")


def prepare(out,cost,handoff,mixed):
    compare(read(TIMED)["sources"],timed_sources())
    for arm in ("risk","split"):
        stage(cost,out/arm,arm)
    # Keep the original six-king ticket for the preview reference. The other
    # three builds use the ordered ticket already checked with simultaneous hits.
    for name,source,b in (("six",handoff,read(prior.MATERIAL)["build"]["control"]),
                          ("mixed",mixed,read(MIXED)["build"])):
        folder = out/name
        folder.mkdir()
        for f,lock in ((prior.LIB,b["library"]),("checks",b["compiler"]["binary"]),
                       (prior.CONFIG,read(prior.OPENING/"worker.json")["worker"]["config"])):
            shutil.copyfile(source/f,folder/f)
            compare(lock,digest(folder/f))
        (folder/"checks").chmod(0o755)
        src = out/"risk"
        if name=="six":
            prior.substitute(src/"player.gd",folder/"player.gd",[
                (str(src/"ordered/guard.gd"),"res://tools/dupre_native/handoff/cpu.gd")])
        else:
            shutil.copyfile(src/"player.gd",folder/"player.gd")
        prior.substitute(src/"observer.gd",folder/"observer.gd",[
            (str(src/"player.gd"),str(folder/"player.gd"))])


def positions(worker):
    tasks = [dict(t,id=t["id"].split("/")[0]) for t in ordinary_jobs(worker) if t["work"]==-1]
    compare(read(prior.SLIME/"checks.json")["regression"]["accepted"],sorted(t["id"] for t in tasks[:19]))
    compare(36,len({t["id"] for t in tasks}))
    return tasks[:19],tasks[19:]


def batch(boards,arm,reverse):
    ordinary,reactions = boards
    tasks = ordinary[::-1] if reverse else list(ordinary)
    # Three visits per planning root per batch, including its first visit.
    plans = [t for t in tasks if t["id"] in PLANS]
    for i in (1,2):
        tasks += [dict(t,id=t["id"]+"/"+str(i)) for t in plans[i:]+plans[:i]]
    if arm!="six": tasks += reactions[::-1] if reverse else reactions
    return tasks


def play(godot,out,arm,name,tasks):
    folder = out/arm
    start = child_seconds()
    rows,rss = run(godot,folder,folder,name,str(folder/"observer.gd"),tasks)
    cpu = round((child_seconds()-start)*1e6)
    save(folder/name/"process.json",dict(cpu_us=cpu,rss=rss))
    print(name,arm,len(rows),"moves",sum(r["actual"]!="worker" for r in rows),"emergency",
          sum(r["commit_us"] for r in rows)//1000,"ms total",max(r["commit_us"] for r in rows)//1000,
          "ms peak",flush=True)


def collect(godot,out,boards):
    manifest = {}
    for i,name in enumerate(BATCHES):
        for arm in ARMS[::-1] if i else ARMS:
            play(godot,out,arm,name,batch(boards,arm,bool(i)))
            manifest[name+"/"+arm] = digest(out/arm/name/"out.json")
    save(out/"committed.json",manifest)


def schedule(tasks):
    from time_dupre_wraith_cost import schedule as balanced
    # Each board sees every build twice per slot and every ordered pair
    # twice as neighbors. Reverse traversal in the second block.
    orders = balanced(list(ARMS))
    # Keep each board's original index even when visiting it in reverse.
    # Rotate within the four distinct orders before mirroring the block.
    indexed = list(enumerate(tasks))
    for i in range(8):
        offset = i if i<4 else 7-i
        for j,t in (indexed if i<4 else indexed[::-1]):
            yield i,dict(t,id=t["id"]+"/"+str(i)),orders[(offset+j)%4]


def orders_played(out):
    """Recover the actual build slots from worker inputs and completed handoffs."""
    events = {}
    for arm in ARMS:
        for t in read(out/arm/"paired/in.json"):
            index = t["index"]
            require(index not in events,"Two workers scheduled at the same time")
            compare(t["id"],(out/"markers"/("turn."+str(index+1))).read_text())
            events[index] = (t["id"],arm)
    compare(list(range(612)),sorted(events))
    played = {}
    for i in range(4,len(events),4):
        names,order = zip(*(events[i+j] for j in range(4)))
        compare([names[0]]*4,list(names))
        key,iteration = names[0].split("/")
        slots = played.setdefault(key,[])
        compare(int(iteration),len(slots))
        slots.append(list(order))
    return played


def check_orders(played):
    from collections import Counter
    compare(19,len(played))
    for key,rows in played.items():
        compare(8,len(rows),key)
        for column in zip(*rows):
            compare({a:2 for a in ARMS},dict(Counter(column)),key)
        adjacent = Counter((a,b) for row in rows for a,b in zip(row,row[1:]))
        require(adjacent=={(a,b):2 for a in ARMS for b in ARMS if a!=b},"Build order drift "+key)


def paired(godot,out,boards):
    from concurrent.futures import ThreadPoolExecutor
    markers = out/"markers"
    markers.mkdir()
    gate = str(markers/"turn.")
    (markers/"turn.0").write_text("start")
    tasks = {arm:[] for arm in ARMS}
    index = 0
    # One unmeasured warmup apiece followed by the balanced blocks.
    rounds = [(-1,dict(boards[0][0],id="warmup"),ARMS),*schedule(boards[0])]
    for _,task,order in rounds:
        for arm in order:
            tasks[arm].append(dict(task,index=index,gate=gate))
            index += 1
    def process(arm):
        folder = out/arm
        prior.substitute(ROOT/"paired.gd",folder/"paired.gd",
                         [("res://"+str(CLOCK/"observer.gd"),str(folder/"observer.gd"))])
        return run(godot,folder,folder,"paired",str(folder/"paired.gd"),tasks[arm])[1]
    with ThreadPoolExecutor(max_workers=4) as pool:
        peaks = dict(zip(ARMS,pool.map(process,ARMS)))
    check_orders(orders_played(out))
    save(out/"paired.json",dict(steps=index,peaks=peaks))


def branch(godot,folder,name,position,prefix,**options):
    from grade_dupre_m4 import helper
    save(folder/(name+".json"),dict(position=position))
    save(folder/"prefix.json",dict(prefix=prefix,**options))
    return helper(godot,folder,"dupre_m4_branch.gd","BRANCH ",folder/(name+".json"),folder/"prefix.json")


def challenges(godot,out,boards):
    # First freeze all eight sets of decisions. Only then materialize a
    # different legal reply in Godot. The worker receives the resulting board.
    files = read(out/"committed.json")
    panel = {t["id"]:t["position"] for t in boards[0] if t["id"] in PLANS}
    compare(read(PLANNING)["boards"],sha(panel))
    lines = {}
    for batch_id in BATCHES:
        for arm in ARMS:
            src = out/arm/batch_id/"out.json"
            compare(files[batch_id+"/"+arm],digest(src))
            for r in integers(read(src)):
                k = r["id"].split("/")[0]
                if k in PLANS:
                    line = r["forecast"]["line"]
                    compare(lines.setdefault(k,line),line)
    starts,prefixes = {},{}
    for k,name in CHALLENGES.items():
        first = lines[k][:1]
        child = branch(godot,out,k,panel[k],first,challenge=name)
        require(child["challenge"] and child["position"]["current_turn"]==panel[k]["current_turn"],k)
        prefixes[k] = first+[child["challenge"]]
        starts[k] = child["position"]
    tasks = [play_request(request(k+"/"+str(i),p,ms=7000)) for i in range(2) for k,p in starts.items()]
    for arm in ARMS: play(godot,out,arm,"answers",tasks)
    return dict(inputs=tasks,lines=lines,prefixes=prefixes,boards=panel)


def prove(godot,out,challenge):
    from check_dupre_slime_planning import alternatives
    from dupre_native_coverage import route_key
    from dupre_native_quarterly import Q
    proof = read(Q/"checks.json")["proof"]
    frozen = proof_rows(godot,out,challenge["boards"])
    goals = {r["id"]:[t["action"] for t in r["rows"] if t["proofs"]==[True]]
             for r in frozen if r["id"] in PLANS}
    for k in PLANS:
        played = challenge["lines"][k][0]
        require(route_key(played) in {route_key(a) for a in goals[k]},"Missed goal "+k)
        if k=="quarterly100":
            require(route_key(played) in {route_key(r["action"]) for r in proof["impact"]
                    if r["survive_to_impact"]==1},"Impact loss")
    report = read(PLANNING)
    results = {}
    for k in CHALLENGES:
        answers = [r for arm in ARMS for r in integers(read(out/arm/"answers/out.json"))
                   if r["id"].split("/")[0]==k]
        compare(len(ARMS)*2,len(answers))
        move = route(answers[0])
        expected = report["challenges"][k]
        for r in answers:
            compare(move,route(r))
            compare(expected["answer"],notation(route(r)))
        pos = challenge["boards"][k]
        prefix = challenge["prefixes"][k]
        compare(expected["expected"],notation(challenge["lines"][k][1]))
        compare(expected["challenge"],notation(prefix[-1]))
        after = branch(godot,out,k,pos,prefix+[move],immediate=True)
        compare("holds",after["immediate"]["status"])
        if k=="promotion":
            compare("queen",move["promotion"])
            compare("queen",after["facts"][-1]["type_at_target"])
        shallow, = run_search(out/"split/checks",[request(k,answers[0]["public"],depth=3)])
        compare(expected["remaining"],[notation(m) for m in shallow["line"]])
        compare(move,shallow["line"][0])
        results[k] = dict(forecast=expected["expected"],challenge=notation(prefix[-1]),
                          answer=notation(move),shallow=expected["remaining"],held=len(answers))
    scores = alternatives(godot,out,out/"split/checks",challenge["boards"],challenge["lines"],
                          challenge["prefixes"])
    compare(report["alternatives"],scores)
    return dict(answers=results,alternatives=scores,goals=sha(goals))


def sources():
    import check_dupre_slime_planning as planning
    from dupre_native_quarterly import Q
    compare(read(PLANNING)["sources"],planning.inputs())
    compare(read(TIMED)["sources"],timed_sources())
    files = [Path(__file__),ROOT/"paired.gd",TIMED,COST,PLANNING,MIXED,prior.MATERIAL,
             Path("tools/time_dupre_wraith_cost.py"),Path("tools/dupre_native/depth/proof.gd"),
             Q/"checks.json",Path("tools/run_dupre_cargo.py"),Path("tools/dupre_native/cargo/replay.gd")]
    return {str(f.resolve().relative_to(Path.cwd())):digest(f) for f in files}


def times(r):
    m = record(r)
    require(m["player"]=="worker" and not m["stop"] and m["commit_us"]<=7000000,
            "Review missed deadline or fallback "+r["id"])
    return [m[k] for k in ("commit_us","think_us","call_us","submit_us")]


def trial_rows(folder,name,tasks):
    compare(tasks,read(folder/name/"in.json"))
    rows = integers(read(folder/name/"out.json"))
    compare([t["id"] for t in tasks],[r["id"] for r in rows])
    return rows


def inspect(out,boards,challenge):
    """Check every timing-independent field against the shared positions.
    The four builds must reproduce the actual commands, policies and states.
    """
    from dupre_native_coverage import complete, early_win
    reference,inputs,observations = {},{},{}
    for arm in ARMS:
        for name in (*BATCHES,"answers"):
            tasks = challenge["inputs"] if name=="answers" else batch(boards,arm,name=="reverse")
            folder = out/arm
            rows = trial_rows(folder,name,tasks)
            measures = {}
            for t,r in zip(tasks,rows):
                k = r["id"].split("/")[0]
                if name=="answers": k += ".answer"
                inputs[k] = t["position"]
                f = r["forecast"]
                require(early_win(f) if k=="race" else complete(f,5),"Incomplete "+k)
                measures[r["id"]] = times(r)
                result = dict(stable(r),id=k)
                compare(reference.setdefault(k,result),result,k)
            observations[name+"/"+arm] = dict(times=measures,transcript=sha(rows))
    paired = {arm:[] for arm in ARMS}
    for arm in ARMS:
        folder = out/arm
        tasks = read(folder/"paired/in.json")
        rows = integers(read(folder/"paired/out.json"))
        compare(153,len(rows))
        compare(153,len(tasks))
        compare("warmup",rows[0]["id"])
        compare(reference[boards[0][0]["id"]],dict(stable(rows[0]),id=boards[0][0]["id"]))
        for j,(i,t,order) in enumerate(schedule(boards[0]),1):
            k = t["id"].split("/")[0]
            compare(dict(t,gate=str(out/"markers"/"turn."),index=j*4+order.index(arm)),tasks[j])
            r = rows[j]
            compare(t["id"],r["id"])
            compare(reference[k],dict(stable(r),id=k),arm+"/"+k)
            if len(paired[arm])==i: paired[arm].append({})
            paired[arm][i][k] = times(r)
    return reference,inputs,observations,paired


def search_checks(godot,out,boards,reference,inputs):
    """Replay the public snapshots in each standalone engine, then verify
    each distinct scored forecast, including earlier iterations, in Godot."""
    from run_dupre_wraith_horizon import replay
    from dupre_native_quarterly import Q
    accepted = {t["id"] for t in boards[0]}|{k+".answer" for k in CHALLENGES}
    previous = read(Q/"timing.json")["cases"]
    all_rows,lines = {},[]
    for arm in ARMS:
        keys = [k for k in reference if arm!="six" or k in accepted]
        tasks = [request(k,reference[k]["public"]) for k in keys]
        raw = run_search(out/arm/"checks",tasks)
        compare(len(keys),len(raw))
        compare(raw,run_search(out/arm/"checks",tasks[::-1])[::-1],"repeat "+arm)
        for k,r in zip(keys,raw):
            check_row(reference[k],inputs[k],r)
            compare(all_rows.setdefault(k,r),r,k)
    summary = {}
    for k,r in all_rows.items():
        item = reference[k]
        moves = [notation(m) for m in r["line"]]
        if k in PLANS:
            old = read(PLANNING)["roots"][k]
            compare([old["line"],old["value"],old["work"]],[moves,int(r["value"]),r["resolutions"]])
        for it in r["iterations"]:
            if k in PLANS and it["depth"]>=3:
                compare(previous[k][str(it["depth"])]["line"],[notation(a) for a in it["line"]])
            lines.append((k+"/"+str(it["depth"]),item["public"],it,0))
        summary[k] = dict(depth=r["depth"],verification=r["verification"],line=moves,
                          value=int(r["value"]),work=r["resolutions"],played=item["played"],
                          search=sha(r),execution=sha(item))
    return dict(decisions=summary,replay=replay(godot,out,lines))


def compare_times(pairs):
    def compute(arm,base,skip=None):
        keys = [k for k in pairs[arm][0] if k!=skip]
        def per_board(k):
            return median(row[k][0] for row in pairs[base])/median(row[k][0] for row in pairs[arm])
        values = []
        for a,b in zip(pairs[arm],pairs[base]):
            def total(row): return sum(row[k][0] for k in keys)
            values.append((total(a),total(b)))
        return dict(ratio=round(median(a/b for a,b in values),6),
                    board_speed=round(geometric_mean(map(per_board,keys)),6),
                    planning_speed=round(geometric_mean(map(per_board,PLANS)),6),
                    change_us=median(a-b for a,b in values),faster=sum(a<b for a,b in values))
    return dict(shared_vs_six=compute("risk","six"),split_vs_shared=compute("split","risk"),
                split_vs_six=compute("split","six"),split_vs_mixed=compute("split","mixed"),
                without_mortar119=compute("split","risk","mortar119"))


def evaluate(godot,out,boards,challenge,proof):
    ref,inputs,obs,pairs = inspect(out,boards,challenge)
    report = search_checks(godot,out,boards,ref,inputs)
    builds = {a:dict(search=digest(out/a/"checks"),library=digest(out/a/prior.LIB),
                     size=(out/a/prior.LIB).stat().st_size) for a in ARMS}
    return dict(sources=sources(),builds=builds,planning=proof,orders=orders_played(out),**report,
                time_fields=["commit_us","think_us","call_us","submit_us"],
                batches=obs,paired=pairs,comparisons=compare_times(pairs))


def rebuild(godot,worker,out):
    """Recreate the six-king and ordered baselines from the same frozen sources."""
    from dupre_wraith_cost import W, library, references
    out.mkdir()
    references(out)
    shutil.copytree(worker/"pair/abi",out/"abi")
    shutil.copyfile(W/"worker.cpp",out/"worker.cpp")
    for arm,info in (("six",read(prior.MATERIAL)["build"]["control"]),("mixed",read(MIXED)["build"])):
        folder = out/arm
        lib = library(godot,out,folder,folder/"src"/W.parent,[])
        compare(info["library"],digest(lib))
        shutil.copyfile(worker/"pair"/prior.CONFIG,folder/prior.CONFIG)


def proof_rows(godot,out,panel):
    from dupre_native_coverage import objective
    from dupre_native_depth import PROOF
    from dupre_native_quarterly import Q
    from run_dupre_native_search import group
    tasks = [objective(k,p) for k,p in panel.items()]
    for item in tasks:
        if item["id"]=="quarterly100": item["horizons"] = [5]
    rows = group(godot,out/"proofs",tasks,PROOF)
    locked = read(Q/"checks.json")["proof"]["roots"]
    compare({k:locked[k] for k in PLANS},{r["id"]:sha(r) for r in rows})
    return rows


def run_trial(godot,worker,cost,out):
    lock = sources()
    boards = positions(worker)
    rebuild(godot,worker,out/"ref")
    prepare(out,cost,out/"ref/six",out/"ref/mixed")
    collect(godot,out,boards)
    paired(godot,out,boards)
    challenge = challenges(godot,out,boards)
    save(out/"challenges.json",challenge)
    proof = prove(godot,out,challenge)
    save(out/"proof.json",proof)
    report = evaluate(godot,out,boards,challenge,proof)
    compare(lock,report["sources"])
    save(out/"trials.json",report)
    if ARCHIVE.exists():
        old = read(ARCHIVE)
        for key in ("sources","builds","planning","decisions","replay","orders"):
            compare(old[key],report[key],key)
    print(report["comparisons"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","cost","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a new external directory")
    out.mkdir()
    run_trial(str(args.godot.resolve()),args.worker.resolve(),args.cost.resolve(),out)

"""Compare the depth ceilings in three rotated runs with the seven-second worker."""
import argparse
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_deeper_timed import (BATCHES, CAPS, COST, PACKED, PROOF, ROOT, SUPPLEMENT, TIMING,
                                 TRAPS, UNSUPPORTED, WORKER, build, collect, jobs, load, schedule, turns)
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_native_search import group
from run_dupre_wraith_horizon import replay
from run_dupre_wraith_targets import integers
from run_dupre_wraith_timed import queen, record
from run_dupre_wraith_worker import check_row, route

PANEL = Path("tools/dupre_supplement_v1.json")
MIDDLE = tuple(row["id"] for row in read(PANEL)["cases"] if row["depth"])
M4 = Path("tools/dupre_m4_protocol.json")
ORACLE = "res://"+str(ROOT/"replies.gd")


def sources():
    return {str(p):digest(p) for p in (PROOF,PANEL,M4,Path("tools/dupre_deeper_timed.py"),
        Path("tools/run_dupre_deeper_timed.py"),ROOT/"replies.gd",SUPPLEMENT,WORKER/"player.gd",
        TIMING/"observer.gd",COST/"rounds.gd",Path("tools/run_dupre_wraith_timed.py"),
        Path("tools/run_dupre_native_worker.py"),Path("tools/run_dupre_wraith_worker.py"))}


def original(out,boards):
    data = {}
    for batch,d in schedule():
        p = out/str(d)/batch
        tasks = read(p/"in.json")
        compare(jobs(boards,d,batch),tasks)
        rows = integers(read(p/"out.json"))
        compare([t["id"] for t in tasks],[r["id"] for r in rows])
        data[batch,d] = list(zip(tasks,rows))
    return data


def seal(out,data):
    """Freeze every decision and reply before deriving any new challenge."""
    stamp = {batch+"/"+str(d):dict(inputs=sha([t for t,_ in v]),actual=sha([r for _,r in v]))
             for (batch,d),v in data.items()}
    path = out/"original.json"
    if path.exists(): compare(read(path),stamp)
    else: save(path,stamp)
    return stamp


def fixed(r,d):
    f = r["forecast"]
    if r["actual"]=="emergency" and r["reason"]!="unsupported": return None
    work = f["resolutions"] if f.get("stop")=="clock" else -1
    return request(sha([r["public"],d,work]),r["public"],d,work)


def reference(proof,out,data):
    """Recompute the same work on the CLI, allowing a clock cut inside a
    resolution. Keep each piece independently reusable in the scratch folder."""
    builds = read(out/"builds.json")
    result = {}
    for d in CAPS:
        exe = proof/("five" if d==5 else "seven")/"checks"
        compare(builds[str(d)]["search"],digest(exe))
        queue = {}
        for (_,cap),items in data.items():
            if cap!=d: continue
            for _,game in items:
                for r in turns(game):
                    t = fixed(r,d)
                    if t: queue[t["id"]] = t
        folder = out/str(d)/"reference"
        folder.mkdir(exist_ok=True)
        tasks = list(queue.values())
        for offset in range(0,len(tasks),6):
            part = tasks[offset:offset+6]
            path = folder/(sha(part)+".json")
            if not path.exists():
                rows = run_search(exe,part)
                save(path,rows)
            else: rows = read(path)
            compare(len(part),len(rows))
            result.update({t["id"]:r for t,r in zip(part,rows)})
        print("Recomputed",d,len(tasks),"distinct requests",flush=True)
    return result


def committed(r,board):
    """Check a primary even if no forecast exists or a timeout intervened."""
    compare(dict(board,random_states=r["public"]["random_states"]),r["public"],r["id"])
    move = route(r)
    play = r["played"]
    compare(board["current_turn"],play["color"])
    compare(play["color"],r["selected"]["color"])
    compare({k:v for k,v in move.items() if k!="promotion"},
            {k:v for k,v in play.items() if k not in ("color","choices","winner","next")})
    compare([play["next"],play["winner"]],[r["settled"]["current_turn"],r["settled"]["battle"]["result"]])
    if "promotion" in move:
        compare(dict(owner=play["color"],kind="promotion",option=move["promotion"]),play["choices"][0])


def check_clock(r,d,expected):
    f = r["forecast"]
    require(0<f["depth"]<d and f["depth"]<=f["attempted"]<=f["depth"]+1,"Clock depth")
    compare(["clock",1,"",len(f["root_rows"])],[f["stop"],r["calls"],r["reason"],f["legal"]])
    compare(f["depth"],len(f["iterations"]))
    compare(expected["resolutions"],f["resolutions"])
    require(expected["stop"]=="work","Unexpected fixed stop")
    # A poll may interrupt a node between resolutions. The full iterations,
    # chosen command, any partial comparison and credited work must agree.
    for key in ("depth","iterations","root_rows","line","value","status","verification","pair"):
        compare(integers(expected.get(key)),f.get(key),r["id"]+"."+key)
    compare(f["line"][0],route(r))
    for field in ("resolutions","nodes","leaves","cutoffs"):
        require(f[field]>=f["iterations"][-1][field],"Counter decreased at clock stop")
    if f["status"]=="partial_comparison":
        pair = f["pair"]
        old,new = pair["prior"],pair["alternative"]
        compare(["exact","exact",f["depth"]+1,None],[old["bound"],new["bound"],pair["depth"],f["value"]])
        compare([old["action"],new["action"]],[f["iterations"][-1]["line"][0],route(r)])
        require(new["value"]>old["value"] and len(f["line"])==1,"Unproved comparison")
    else:
        compare("last_completed",f["status"])
        compare([f["iterations"][-1][k] for k in ("line","score")],[f["line"],f["value"]])


def verify(r,board,d,ref):
    committed(r,board)
    task = fixed(r,d)
    if task is None:
        compare(["emergency","deadline",{}],[r["actual"],r["reason"],r["forecast"]])
        require(r["calls"] in (0,1),"Repeated deadline call")
        return
    expected = ref[task["id"]]
    if r["actual"]=="emergency":
        check_row(r,board,expected,"unsupported")
    elif r["forecast"]["stop"]=="clock":
        check_clock(r,d,expected)
    else:
        check_row(r,board,expected)
        f = r["forecast"]
        require(f["status"]=="completed" and (f["depth"]==d or f["verification"] in ("won","retained_win")),
                "Incomplete result without a clock stop")


def immediate(godot,out,checks):
    replies = group(godot,out/"replies",list(checks.values()),ORACLE)
    result = {}
    for reply in replies:
        key = reply["id"]
        actor = checks[key]["actor"]
        moves = reply["attacks"]
        if reply["terminal"]: status = "terminal"
        elif reply["next"]==actor: status = "retained"
        else:
            require(moves and all(r["answers"]>0 for r in moves),"Missing reply "+key)
            status = "exposed" if any(r["losses"] for r in moves) else "holds"
        result[key] = dict(status=status,winner=reply["winner"],legal=len(moves),
                           outcomes=sum(r["answers"] for r in moves),losses=sum(r["losses"] for r in moves),
                           threats=[notation(r["move"]) for r in moves if r["losses"]],proof=sha(reply))
    compare(set(checks),set(result))
    return result


def check_bait(game,key,d):
    expected = read(PROOF)["long"]["follow"][key+"/"+str(d)]
    moves = []
    for r in game["turns"]:
        moves.append(notation(route(r)))
        if "reply" in r: moves.append(r["reply"])
    last = game["turns"][-1]
    compare(expected["moves"],moves,key)
    compare(expected["winner"],last.get("after",last["settled"])["battle"]["result"],key)


def evaluate(godot,out,data,ref):
    reports,lines,examples,checks = {},{},{},{}
    for (batch,d),items in data.items():
        summary = []
        for task,game in items:
            key = game["id"]
            board = task["position"]
            if key in TRAPS: check_bait(game,key,d)
            for i,r in enumerate(turns(game)):
                verify(stable(r),board,d,ref)
                f = r["forecast"]
                for it in f.get("iterations",[]):
                    label = sha([r["public"],it["line"],it["score"]])
                    lines[label] = (label,r["public"],it,50)
                item = record(r)
                item.update(case=key,index=i,verification=f.get("verification",""),
                            partial=f.get("pair"),choices=r["played"]["choices"],
                            legal=f.get("legal"),started=len(f.get("last_iteration_started",[])),
                            last=notation(f["iterations"][-1]["line"][0]) if f.get("iterations") else "")
                if "reply" in r: item["shuffle"] = r["reply"]
                board = r.get("after",r["settled"])
                item["result"] = board["battle"]["result"]
                if key=="wraith42" and not i:
                    h = sha([r["public"],route(r)])
                    examples[h] = r
                    item["queen_check"] = h
                if key in PACKED:
                    h = sha([item["actor"],r["settled"]])
                    checks[h] = dict(id=h,position=r["settled"],actor=item["actor"])
                    item["immediate"] = h
                summary.append(item)
        reports[batch+"/"+str(d)] = dict(runtime=read(out/str(d)/batch/"runtime.json"),rows=summary)
    return dict(batches=reports,requests=len(ref),standalone=sha(ref),
                immediate=immediate(godot,out,checks),queen=queen(godot,out,examples),
                replay=replay(godot,out,list(lines.values())))


def stats(rows):
    times = sorted(r["commit_us"] for r in rows)
    middle = [r for r in rows if r["case"] in MIDDLE]
    def total(d):
        return [r for r in rows if r["depth"]>=d and r["commit_us"]<=7000000]
    def counts(d): return sum(r["case"] in MIDDLE for r in total(d))
    return dict(n=len(rows),middle=len(middle),completed={str(d):len(total(d)) for d in CAPS},
                depth={str(d):counts(d) for d in CAPS},
                median_us=median(times),p95_us=times[ceil(.95*len(times))-1],p99_us=times[ceil(.99*len(times))-1],
                cumulative_us=sum(times),middle_us=sum(r["commit_us"] for r in middle),
                work=sum(r["work"] for r in rows),
                emergency=sum(r["player"]=="emergency" for r in rows),
                late=sum(t>7000000 for t in times),
                partial=sum(bool(r.get("partial")) for r in rows),
                unfinished=sum(r["work"]-r["iterations"][-1][0] for r in rows
                               if r["stop"]=="clock" and r["iterations"]),
                statuses=dict(Counter(r["status"] or r["reason"] for r in rows)))


def summarize(data):
    results = {}
    for d in CAPS:
        cohorts = [data["batches"][batch+"/"+str(d)]["rows"] for batch in BATCHES]
        packed = [[r for r in rows if r["case"] in PACKED and not r["index"]] for rows in cohorts]
        for group_rows in packed: compare(sorted(PACKED),sorted(r["case"] for r in group_rows))
        original = sum(packed,[])
        majority = {}
        for depth in CAPS:
            counts = Counter(r["case"] for r in original if r["depth"]>=depth and r["commit_us"]<=7000000)
            majority[str(depth)] = sorted(k for k in MIDDLE if counts[k]>=2)
        results[str(d)] = dict(packed=stats(original),by_batch=[stats(group_rows) for group_rows in packed],
                               middle=stats([r for r in original if r["case"] in MIDDLE]),
                               majority=majority,all=stats(sum(cohorts,[])))
    return results


def score(godot,proof,out):
    data = original(out,load(proof))
    stamp = seal(out,data)
    ref = reference(proof,out,data)
    # All first decisions have been archived before assessing any reply.
    result = dict(sources=sources(),builds=read(out/"builds.json"),originals=stamp,
                  missing=list(UNSUPPORTED),middle=list(MIDDLE))
    result.update(evaluate(godot,out,data,ref))
    result["stats"] = summarize(result)
    save(out/"trials.json",result)
    for d,r in result["stats"].items(): print(d,r["packed"],r["majority"],flush=True)
    print("Replay",result["replay"])
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","out"):
        parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    godot,proof,out = (p.resolve() for p in (args.godot,args.proof,args.out))
    build(godot,proof,out)
    collect(godot,proof,out)
    score(godot,proof,out)

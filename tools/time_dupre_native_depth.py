"""Serial, paired CPU timing at three, four and five plies after native depth parity."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from statistics import median

from check_dupre_native import compare, frozen
from dupre_native_depth import (ARMS, DEPTH, PLAYER, canonical, panel, play_request, requests, run_search)
from dupre_supplement import digest, move, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_native_generator import output
from run_dupre_native_search import decision, group
from run_dupre_native_depth import REPORT, protocol

TRIALS = [("work",840,-1)]*2 + [("seven",-1,7000)]*3 + [("full",-1,-1)]


def schedule(data):
    boards = panel(data)
    names = list(boards)
    batch = []
    for i,(kind,work,ms) in enumerate(TRIALS):
        for name in names[i:]+names[:i]:
            offset = (i+names.index(name))%3
            horizons = [3,4,5]
            for depth in horizons[offset:]+horizons[:offset]:
                pair = requests({name:boards[name]},depth)
                if (i+names.index(name)+depth)%2:
                    pair.reverse()
                for task in pair:
                    batch.append(play_request(dict(task,id=f"{task['id']}.{depth}.{kind}.{i}",work=work,ms=ms)))
    return batch


def freeze(godot,folder,batch,data):
    build = read(folder/"checks.json")
    archived = read(REPORT)
    for key in ("protocol","evidence","checks"):
        compare(archived[key],build[key],key)
    compare(protocol(data),build["protocol"],"parity sources")
    current = build["builds"]["extension"]
    for key,value in archived["builds"]["extension"].items():
        if key!="library": compare(value,current[key],key)
    require(output(godot,"--version")==current["godot"] and
            digest(folder/"ext/libdupre_search.dylib")==current["library"] and
            digest(folder/"checks")==build["builds"]["release"]["binary"],"Changed build")
    return dict(head=output("git","rev-parse","HEAD"),parity=digest(REPORT),driver=digest(Path(__file__)),
        config=digest(folder/"ext/search.gdextension"),library=current["library"],batch=sha(batch),
        trials=[list(t) for t in TRIALS],book=False,seed=90210,
        policy="Same leaf score. Witness on or off at iteration frontiers from three plies onward.",
        budget="Clock includes CPU setup. Count deadlines against outer CPU think through playable thought.",
        grade="Independently proven first move. Survive four on Cannon and blast, longest tested survival on nets, "
              "convert retained promotions, force a win in five on block. Italian checks two-ply safety only.")


def route(a):
    result = {k:a[k] for k in ("piece_id","kind","from","target","path")}
    for pick in a["choices"]:
        if pick["kind"]=="promotion":
            result["promotion"] = pick["option"]
    return result


def raw(s):
    # Forecast replay through the core annotates raw plans and promotions.
    result = stable(s)
    del result["execution_matches"],result["legal"]
    for part in [result]+result["iterations"]:
        require(all(not a["sampled"] for a in part["line"]),"Unexpected stochastic result")
        part["line"] = [route(a) for a in part["line"]]
    return result


def objectives(cases):
    return {name:next(v for _,v in sorted(c["moves"].items(),reverse=True) if v)
            for name,c in cases.items()}


def check_play(row,task,expected,data):
    name,arm,depth,_,_ = row["id"].split(".")
    s = row["search"]
    compare(task["position"],row["public"],name+".public")
    require(s["execution_matches"] and s["stop"] in ("","work","clock") and
            s["legal"]==len(expected["tables"][0]) and s["depth"]<=int(depth),"Invalid execution")
    require(row["elapsed_us"]>=s["setup_us"]+s["elapsed_us"] and
            s["elapsed_us"]==s["call_us"]+s["prepare_us"]+s["return_us"],"Invalid spans")
    if s["stop"]=="clock":
        require(task["ms"]>=0 and s["depth"]<int(depth),"Unexpected clock stop")
        compare(expected["iterations"][:s["depth"]],raw(s)["iterations"])
    else:
        compare({k:v for k,v in expected.items() if k!="tables"},raw(s),row["id"])
        if s["stop"]=="work":
            require(task["work"]==s["resolutions"],"Uncharged work")
        else:
            require(s["depth"]==int(depth),"Incomplete depth")
    if depth=="3" and arm=="witness" and not s["stop"] and name in data["search"]:
        actual = decision(row)
        actual["search"] = canonical(actual["search"])
        compare(data["search"][name],actual,name+".control")
    if name.startswith("knight_") and not s["stop"]:
        follow = row["follow"]["search"]
        require(follow["verification"]=="won" and follow["depth"]==1 and
                follow["execution_matches"] and s["line"][1:]==follow["line"],"Retained win failed")


def compare_batch(rows,batch,data,exe):
    # Replay deterministic caps separately. The clock, policy switch, work,
    # depth and public position are the only values supplied to native search.
    unique = {}
    for task in batch:
        key = (task["id"].split(".")[0],task["witness"],task["depth"],task["work"])
        unique[key] = dict(position=task["position"],witness=key[1],depth=key[2],work=key[3],ms=-1)
    expected = dict(zip(unique,run_search(exe,list(unique.values()))))
    compare([t["id"] for t in batch],[r["id"] for r in rows])
    for row,t in zip(rows,batch):
        name = t["id"].split(".")[0]
        check_play(row,t,expected[name,t["witness"],t["depth"],t["work"]],data)


def summarize(rows,cases):
    goals = objectives(cases)
    result = {}
    for row in rows:
        name,arm,depth,kind,_ = row["id"].split(".")
        runs = result.setdefault(name,{}).setdefault(arm,{}).setdefault(depth,{})
        runs.setdefault(kind,[]).append(row)
    totals = {}
    for name,arms in result.items():
        for arm,depths in arms.items():
            for depth,runs in depths.items():
                work,seven,full = (runs[k] for k in ("work","seven","full"))
                require((len(work),len(seven),len(full))==(2,3,1),"Missing repeats")
                compare(decision(work[0]),decision(work[1]),name+".work")
                completed = full[0]["search"]
                require(not completed["stop"],"Missing uncapped result")
                for r in seven:
                    if not r["search"]["stop"]:
                        compare(decision(full[0]),decision(r),name+".clock")
                selected = move(full[0]["played"])
                ms = [r["elapsed_us"] for r in seven]
                summary = dict(move=selected,objective=selected in goals[name],score=completed["value"],
                    forecast=[move(a) for a in completed["line"]],work=completed["resolutions"],
                    nodes=completed["nodes"],leaves=completed["leaves"],cutoffs=completed["cutoffs"],
                    policy=completed["policy_choices"],witness=completed["extension"]["resolutions"],
                    iteration_work=[i["resolutions"] for i in completed["iterations"]],
                    iteration_witness=[i["witness_work"] for i in completed["iterations"]],
                    fixed=dict(work=work[0]["search"]["resolutions"],depth=work[0]["search"]["depth"],
                               status=work[0]["search"]["status"],move=move(work[0]["played"])),
                    full_us=full[0]["elapsed_us"],seven_us=ms,median_us=median(ms),
                    seven_depth=[r["search"]["depth"] for r in seven],signature=sha(decision(full[0])))
                total = totals.setdefault(arm+"."+depth,Counter())
                for r in seven:
                    s = r["search"]
                    on_time = r["elapsed_us"]<=7000000
                    total["attempts"] += 1
                    total["on_time"] += on_time
                    total["completed"] += on_time and s["depth"]==int(depth)
                    total["passed"] += on_time and move(r["played"]) in goals[name]
                    total["fallbacks"] += s["status"] in ("unverified_fallback","all_refuted")
                    total["interruptions"] += bool(s["stop"])
                depths[depth] = summary
    require(result.keys()==goals.keys() and len(totals)==6,"Missing boards or arms")
    return dict(totals=totals,boards=result)


def run(godot,folder,out):
    data = frozen()
    batch = schedule(data)
    out.mkdir(parents=True)
    spec = freeze(godot,folder,batch,data)
    save(out/"protocol.json",spec)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(folder/"ext/search.gdextension")
    rows = group(godot,out/"cpu",batch,PLAYER,"play")
    compare_batch(rows,batch,data,folder/"checks")
    summary = summarize(rows,read(REPORT)["evidence"]["cases"])
    compare(spec,freeze(godot,folder,batch,data),"changed while timing")
    save(out/"timing.json",dict(protocol=spec,raw=sha(rows),**summary))
    print(summary["totals"])
    for n in ("italian","cannon158"):
        print(n,[(a,d,r["median_us"],r["move"],r["score"]) for a,depths in summary["boards"][n].items()
                 for d,r in depths.items()])


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--verified",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    run(args.godot,args.verified.resolve(),args.out.resolve())

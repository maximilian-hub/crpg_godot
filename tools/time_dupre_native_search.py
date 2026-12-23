"""Paired headless CPU decisions at equal depth on the six public native pilot boards."""
import argparse
import json
import math
import os
from pathlib import Path
from statistics import median

from check_dupre_native import ROOT, REFERENCE, frozen, compare
from dupre_supplement import digest, read, require, runtime, save, sha
from run_dupre_native_generator import output
from run_dupre_native_search import FILES, PLAYER, decision, group, play_tasks

# Compare adjacent pairs in the same Godot process. Each turn uses a fresh
# board and CPU. Rotate the lead board and reverse order across repetitions.
TRIALS = [("work",840,-1)]*2 + [("seven",-1,7000)]*3 + [("full",-1,-1)]*3
ARMS = ("gdscript","native")
REPORT = ROOT/"search.json"


def schedule(data):
    positions = [t for t in play_tasks(data) if t["id"] in data["search"]]
    batch = []
    for i,(kind,work,ms) in enumerate(TRIALS):
        offset = i % len(positions)
        for t in positions[offset:] + positions[:offset]:
            first = (i+positions.index(t))%2
            for arm in (first,1-first):
                batch.append(dict(t,id=f"{t['id']}.{kind}.{i}.{ARMS[arm]}",work=work,ms=ms,native=bool(arm)))
    return batch


def protocol(godot, folder, batch):
    evidence = read(folder/"search.json")
    archived = read(REPORT)
    for key in ("checks","protocol"):
        compare(archived[key],evidence[key],"search evidence")
    for key in ("compiler","flags","godot","adapter","cjson","abi","host","archs"):
        compare(archived["builds"]["extension"][key],evidence["builds"]["extension"][key],key)
    source = {str(p):digest(p) for p in FILES}
    compare(evidence["protocol"]["sources"],source,"player changed")
    build = evidence["builds"]["extension"]
    require(output(godot,"--version")==build["godot"] and
            digest(folder/"ext/libdupre_search.dylib")==build["library"] and
            digest(folder/"ext/adapter.cpp")==build["adapter"],"Changed build")
    head = output("git","rev-parse","HEAD")
    old = read(REFERENCE)["protocol"]["reference"]["build"]
    require(head==old["head"] and runtime()==evidence["protocol"]["runtime"]==old["runtime"],"Changed game")
    return dict(head=head,runtime=old["runtime"],host=build["host"],library=build["library"],
        config=digest(folder/"ext/search.gdextension"),parity=digest(REPORT),driver=digest(Path(__file__)),
        requests=sha(batch),limits=[list(t) for t in TRIALS],seed=90210,depth=3,book=False,
        method="Serial headless CPU think through playable plan. Live execution and forecast checks afterwards.",
        goal="Same public input and full frozen decision at three plies. At least 5x on both Italian and Cannon.",
        ratio="Ratio of median uncapped CPU wall times per board. Geometric mean over common solves.",
        timed="Count a solve only if the complete decision returns within 7000000 us.")


def sample(row, task, expected):
    s = row["search"]
    require(s["execution_matches"] and s["stop"] in ("","clock","work") and s["legal"]==expected["search"]["legal"],
            "Invalid execution")
    compare(task["position"],row["public"],row["id"]+".public")
    completed = s["stop"]==""
    if completed:
        compare(expected,decision(row),row["id"])
    elif task["ms"]<0:
        require(s["stop"]=="work" and s["resolutions"]==task["work"],"Unexpected work stop")
    else:
        require(s["stop"]=="clock" and s["depth"]<3,"Unexpected clock stop")
    total = row["elapsed_us"]
    require(total>=s["elapsed_us"]+s["setup_us"]>0,"Invalid timing")
    data = dict(us=total,setup_us=s["setup_us"],search_us=s["elapsed_us"],depth=s["depth"],stop=s["stop"],
                status=s["status"],work=s["resolutions"],nodes=s["nodes"],leaves=s["leaves"],
                cutoffs=s["cutoffs"],iteration_work=[it["resolutions"] for it in s["iterations"]],
                completed_roots=len(s["root_rows"]),started=len(s["last_iteration_started"]),
                selected=row["played"]==expected["played"],signature=sha(decision(row)),
                solve=completed and (task["ms"]<0 or total<=task["ms"]*1000))
    if task["native"]:
        for key in ("prepare_us","call_us","return_us"):
            data[key] = s[key]
        require(s["prepare_us"]+s["call_us"]+s["return_us"]==s["elapsed_us"],"Timing gap")
    return data


def grade(data, batch, rows):
    require([r["id"] for r in rows]==[t["id"] for t in batch],"Missing decisions")
    cases = {}
    for row,task in zip(rows,batch):
        name,kind,rep,arm = task["id"].split(".")
        result = sample(row,task,data["search"][name])
        cases.setdefault(name,{arm_name:dict(work=[],seven=[],full=[]) for arm_name in ARMS})[arm][kind].append(result)
    ratios = []
    for name,c in cases.items():
        require(len({s["signature"] for a in ARMS for s in c[a]["work"]})==1,name+" changed at fixed work")
        for arm in ARMS:
            require(all(s["solve"] for s in c[arm]["full"]),"Missing complete solve")
            c[arm]["median_us"] = median(s["us"] for s in c[arm]["full"])
            c[arm]["timed_solves"] = sum(s["solve"] for s in c[arm]["seven"])
        ratio = c["gdscript"]["median_us"]/c["native"]["median_us"]
        ratios.append(ratio)
        c["ratio"] = round(ratio,2)
    require(set(cases)==set(data["search"]),"Missing case")
    passed = all(cases[name]["gdscript"]["median_us"]>=5*cases[name]["native"]["median_us"]
                 for name in ("italian","cannon158"))
    return dict(cases=cases,common=len(ratios),geomean=round(math.exp(sum(map(math.log,ratios))/len(ratios)),2),
                pilot_pass=passed,timed={a:sum(c[a]["timed_solves"] for c in cases.values()) for a in ARMS})


def run(godot, folder, out):
    data = frozen()
    batch = schedule(data)
    out.mkdir()
    spec = protocol(godot,folder,batch)
    save(out/"protocol.json",spec)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(folder/"ext/search.gdextension")
    rows = group(godot,out/"pairs",batch,PLAYER,"play")
    result = grade(data,batch,rows)
    compare(spec,protocol(godot,folder,batch),"changed during trial")
    report = dict(protocol=spec,raw=sha(rows),**result)
    save(out/"timing.json",report)
    for n,c in result["cases"].items():
        print(n,c["gdscript"]["median_us"],c["native"]["median_us"],c["ratio"])
    print("Timed solves",result["timed"],"median ratios, geometric mean",result["geomean"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parity",type=Path,required=True,help="Completed run_dupre_native_search.py directory")
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    run(args.godot,args.parity.resolve(),args.out.resolve())

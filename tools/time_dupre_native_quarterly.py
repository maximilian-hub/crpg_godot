"""Time the verified Quarterly player on the reachable packed boards and replay the M4 challenges."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import time

from check_dupre_native import compare
from dupre_native_coverage import COVERAGE
from dupre_native_quarterly import FAMILY, PLAYER, check_grant, reference_inputs
from dupre_supplement import digest, move, read, require, save, sha
from run_dupre_native_generator import output
from run_dupre_native_quarterly import ARCHIVE, protocol
from run_dupre_native_search import group
from time_dupre_native_coverage import M4, challenge, schedule, summarize
from time_dupre_native_depth import TRIALS


def freeze(godot,previous,folder):
    checks = read(ARCHIVE)
    compare(checks,read(folder/"checks.json"))
    compare(checks["protocol"],protocol(*reference_inputs(previous)))
    boards = read(folder/"boards.json")
    inventory = read(COVERAGE/"checks.json")["inventory"]
    compare({k:inventory[k]["public"] for k in checks["prior"]["accepted"]},{k:sha(v) for k,v in boards.items()})
    compare(checks["proof"]["roots"],{r["id"]:sha(r) for r in read(folder/"proofs/grade.out")})
    builds = read(folder/"builds.json")
    ext = builds["extension"]
    require(digest(folder/"checks")==builds["checks"]["binary"] and
            digest(folder/"ext/libdupre_search.dylib")==ext["library"] and
            output(godot,"--version")==ext["godot"],"Changed build")
    batch = schedule(boards)
    files = [Path(__file__).resolve().relative_to(Path.cwd()),M4,Path("tools/time_dupre_native_coverage.py"),
             Path("tools/dupre_m4_branch.gd"),Path("tools/grade_dupre_m4.py")]
    locked = dict(sources={str(p):digest(p) for p in files},checks=digest(ARCHIVE),build=ext,
                  extension=digest(folder/"ext/search.gdextension"),batch=sha(batch),trials=list(map(list,TRIALS)))
    return boards,batch,locked


def measure(godot,previous,folder,out):
    out.mkdir(parents=True)
    boards,batch,locked = freeze(godot,previous,folder)
    save(out/"protocol.json",locked)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(folder/"ext/search.gdextension")
    start = time.time()
    rows = group(godot,out/"play",batch,PLAYER,"play")
    seconds = round(time.time()-start,3)
    save(out/"commit.json",dict(batch=sha(batch),results=sha(rows)))
    print("Saved",len(rows),"decisions in",seconds,"seconds",flush=True)
    cases = summarize(folder,boards,batch,rows)
    # The inherited grader scores the primary route. Check the actual
    # grant answer and the fresh retained win separately on every trial.
    grant_wins = {}
    proofs = read(ARCHIVE)["proof"]
    for proof in proofs["grants"]:
        name = proof["id"]
        moves = {r["move"] for r in proof["rows"] if r["wins"]==["knight"]}
        runs = [r for r in rows if r["id"].startswith(name+".")]
        require(len(runs)==18,"Missing grant requests")
        for r in runs:
            check_grant(r)
            a = r["played"]
            require(move({k:v for k,v in a.items() if k!="choices"}) in moves,"Unproven grant")
        grant_wins[name] = len(runs)
    m4 = challenge(godot,folder,out,boards,rows)
    holds = [move(r["action"]) for r in proofs["impact"] if r["survive_to_impact"]==1]
    for d,trial in cases[FAMILY[2]].items():
        m4["answers"][FAMILY[2]+"."+d] = dict(survives=sum(m in holds for m in trial["moves"]))
    compare(locked,freeze(godot,previous,folder)[2],"changed during timing")
    evidence = dict(protocol=locked,results=sha(rows),batch_seconds=seconds,cases=cases,
                    retained_grant_wins=grant_wins,m4=m4)
    (out/"timing.json").write_text(json.dumps(evidence,indent=2)+"\n")
    for name,v in cases.items():
        s = v["5"]
        print(name,s["completed"],"complete",s["wins"],"early",median(s["times_us"])/1000,"ms",s["line"])


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    for flag in ("coverage","verified","out"):
        ap.add_argument("--"+flag,required=True,type=Path)
    args = ap.parse_args()
    path = args.out.resolve()
    require(Path.cwd() not in path.parents and path!=Path.cwd(),"Use a temporary directory")
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),path)

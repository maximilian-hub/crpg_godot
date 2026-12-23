"""Rebuild and compare background decisions and lifecycle on the public development fixtures."""
import argparse
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import time

from check_dupre_native import compare
from dupre_native_coverage import check_play, early_win, request
from dupre_native_depth import play_request, run_search
from dupre_native_quarterly import KING, Q, check_grant, reference_inputs
from dupre_native_worker import W, WORKER, build, controls, stress
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_native_mirror import CLASSIC, PLIES
from run_dupre_challenger import stable
from time_dupre_native_quarterly import freeze

ORDER = ["sync","worker","worker","sync"]
LIMIT = 7000
ARCHIVE = W/"checks.json"


def sources():
    files = [Q/"checks.json",Q/"mirror.json",Path("tools/dupre_native_worker.py"),
             Path("tools/run_dupre_native_worker.py"),Path("tools/time_dupre_native_quarterly.py"),
             Path("tools/probe_dupre_native_mirror.py"),Path("tools/dupre_native_extension.py")]
    for path,h in read(Q/"mirror.json")["sources"].items():
        require(digest(Path(path))==h,"Changed mirror input "+path)
    files.extend(sorted(p for p in W.iterdir() if p.suffix in {".cpp",".hpp",".gd",".patch"}))
    return {str(p):digest(p) for p in files}


def batch(boards):
    return [request(k+"."+str(w),p,5,w,LIMIT) for w in (-1,840) for k,p in boards.items()]


def run(godot, verified, out, name, script, tasks, arm="worker"):
    folder = out/name
    folder.mkdir()
    src,dst = folder/"in.json",folder/"out.json"
    save(src,tasks)
    env = dict(os.environ,DUPRE_SEARCH_EXTENSION=str(verified/"ext/search.gdextension"),
               DUPRE_WORKER_EXTENSION="" if arm=="missing" else str(out/"worker.gdextension"),
               DUPRE_BACKGROUND=str(int(arm=="worker")))
    cmd = [godot,"--headless","--path",".","--log-file",str(folder/"godot.log"),"--script",script,
           "--","play",str(src),str(dst)]
    # Per-process high-water RSS on Darwin is in bytes. Capture stdout in a
    # file so an engine error cannot fill a pipe while the parent waits.
    log = folder/"combined.log"
    with log.open("w") as stream, subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT,env=env) as child:
        limit = time.monotonic()+300
        while True:
            pid,status,usage = os.wait4(child.pid,os.WNOHANG)
            if pid:
                child.returncode = os.waitstatus_to_exitcode(status)
                break
            if time.monotonic()>limit:
                child.terminate()
                raise TimeoutError(name)
            time.sleep(.05)
    errors = [s for s in log.read_text().splitlines() if ("ERROR" in s or "leaked" in s or "INVALID " in s)
              and 'Condition "ret != noErr"' not in s]
    require(child.returncode==0 and not errors and dst.exists(),str(errors[:8])+log.read_text()[-600:])
    rows = read(dst)
    compare([t["id"] for t in tasks],[r["id"] for r in rows],name)
    require(usage.ru_maxrss>0,"Missing RSS")
    return rows,usage.ru_maxrss


def summary(rows):
    # Include each retained decision once. Report it separately in the count.
    all_rows = rows+[r["follow"] for r in rows if "follow" in r]
    spans = []
    times = []
    for r in all_rows:
        gaps = r["gaps_us"]
        require(gaps and min(gaps)>=0 and 0<sum(gaps)<=r["elapsed_us"],"Missing main-loop samples")
        spans.extend(gaps)
        times.append(r["elapsed_us"])
    return dict(roots=len(rows),retained=len(all_rows)-len(rows),five=sum(r["search"]["depth"]==5 for r in rows),
                wins=sum(early_win(r["search"]) for r in rows),work=sum(r["search"]["resolutions"] for r in all_rows),
                ticks=len(spans)-len(times),over_16ms=sum(v>16667 for v in spans),
                over_33ms=sum(v>33333 for v in spans),over_50ms=sum(v>50000 for v in spans),
                max_gap_us=max(spans),median_us=median(times),max_us=max(times),
                total_us=sum(times),over_budget=sum(t>LIMIT*1000 for t in times))


def verify(tasks, rows, expected, arm):
    require(len(tasks)==len(rows)==len(expected)==34,"Missing comparisons")
    for t,row,s in zip(tasks,rows,expected):
        check_play(t,row,s)
        if t["id"].startswith("grant_"): check_grant(row)
        if "follow" in row:
            require(row["follow"]["search"]["execution_matches"],"Follow mismatch")
        require(row["search"]["stop"]!="clock","Review interrupted search "+t["id"])
    result = {}
    for work,label in ((-1,"clock"),(840,"capped")):
        part = [r for t,r in zip(tasks,rows) if t["work"]==work]
        stats = summary(part)
        require(stats["roots"]==17 and stats["retained"]==6 and not stats["over_budget"],label)
        if work==-1: require(stats["five"]==16 and stats["wins"]==1,"Depth changed")
        require((stats["ticks"]>0)==(arm=="worker"),"Missing frame contrast")
        result[label] = stats
    return result


def check_mirrors(games):
    archived = read(Q/"mirror.json")["games"]
    require(len(games)==2 and {g["id"] for g in games}=={CLASSIC,KING},"Missing opening")
    hashes = {}
    for game in games:
        rows = game["decisions"]
        require(len(rows)==PLIES and all(r["elapsed_us"]<=LIMIT*1000 for r in rows),"Opening deadline")
        hashes[game["id"]] = sha(stable(game))
    compare({k:v["game"] for k,v in archived.items()},hashes,"opening decisions and end states")
    return hashes


def measure(godot, previous, verified, out):
    boards,_,control = freeze(godot,previous,verified)
    tasks = batch(boards)
    interruptions,missing = controls(boards,reference_inputs(previous)[0],verified/"checks")
    protocol = dict(sources=sources(),batch=sha(tasks),interruptions=sha(interruptions+missing),
                    order=ORDER,ms=LIMIT,seed=90210,book=False)
    native = build(verified,control["build"],out)
    save(out/"protocol.json",protocol)
    checks = [stress(out,boards,sanitizer) for sanitizer in ("address,undefined","thread")]
    print("Passed both native stress runs",flush=True)
    reference = run_search(verified/"checks",[dict(t,ms=-1) for t in tasks])
    trials = []
    baseline = None
    for i,arm in enumerate(ORDER):
        rows,rss = run(godot,verified,out,str(i)+"_"+arm,WORKER,list(map(play_request,tasks)),arm)
        timing = verify(tasks,rows,reference,arm)
        if baseline is None: baseline = stable(rows)
        compare(baseline,stable(rows),"all moves, searches, prompts and follow-ups")
        trials.append(dict(arm=arm,peak_bytes=rss,raw=sha(rows),decisions=sha(stable(rows)),**timing))
        print(arm,rss,timing["clock"],flush=True)
    cases = [dict(id=king,plies=PLIES) for king in (CLASSIC,KING)]
    games,_ = run(godot,verified,out,"openings","res://"+str(W/"mirror.gd"),cases)
    openings = check_mirrors(games)
    life = "res://"+str(W/"lifecycle.gd")
    outcomes = []
    for i in range(2):
        observed,_ = run(godot,verified,out,"lifecycle"+str(i),life,interruptions)
        absent,_ = run(godot,verified,out,"missing"+str(i),life,missing,"missing")
        outcomes.append(observed+absent)
        print("Passed",len(outcomes[-1]),"lifecycle checks",flush=True)
    compare(protocol["sources"],sources(),"worker sources changed")
    compare(control,freeze(godot,previous,verified)[2],"comparison changed")
    require(digest(out/"libdupre_worker.dylib")==native["library"] and
            digest(out/"worker.gdextension")==native["config"],"Worker changed")
    report = dict(protocol=protocol,worker=native,control=control["build"],stress=checks,reference=sha(reference),
                  trials=trials,mirrors=openings,interruptions=outcomes)
    (out/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    for flag in ("coverage","verified","out"):
        ap.add_argument("--"+flag,required=True,type=Path)
    args = ap.parse_args()
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),args.out.resolve())

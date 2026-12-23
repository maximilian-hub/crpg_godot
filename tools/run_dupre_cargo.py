"""Isolated Slime evaluation experiment. No installation and no private recordings."""
import argparse
from collections import Counter
import os
from pathlib import Path
import shlex
import shutil
import subprocess

from check_dupre_native import compare, frozen
from dupre_cargo import (ARMS, CAP, ROOT, SLIME, children, comparisons, forecasts, freeze,
                         judge, panels, short_tasks, verdict)
from dupre_native_coverage import complete, early_win, notation, request, route_key
from dupre_native_depth import (DEPTH, canonical, check_counters, compare_bounds, compile_checks,
                               panel, play_request)
from dupre_native_exchange import search_chunks
from dupre_native_quarterly import Q
from dupre_native_slime import PACKED, check_execution, controls
from dupre_native_worker import CORE, W
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_native_generator import output
from run_dupre_native_search import group
from run_dupre_native_slime import LIB, OPENING, sources as slime_sources
from run_dupre_native_worker import run

ARCHIVE = ROOT/"checks.json"


def sources():
    paths = [Path("tools")/f for f in ("dupre_cargo.py","run_dupre_cargo.py","dupre_native_exchange.py",
             "dupre_depth_ladder.gd","dupre_danger_window.gd","dupre_challenger.gd","run_dupre_challenger.py",
             "run_dupre_native_worker.py","dupre_native_worker.py","check_dupre_native.py")]
    paths += [SLIME/"checks.json",DEPTH/"player.gd",DEPTH/"positions.json",
              DEPTH.parent/"search_oracle.gd",W/"worker.cpp"]
    paths += sorted(p for p in ROOT.iterdir() if p.suffix in (".gd",".patch",".json") and p!=ARCHIVE)
    return {str(p):digest(p) for p in paths}


def fingerprint(src):
    return sha({p.name:digest(p) for p in src.iterdir()})


def build(godot, verified, slime, out):
    """Build both players from the same verified source tree and toolchain."""
    lock = read(SLIME/"checks.json")
    compare(lock["sources"],slime_sources())
    original = slime/"src"/Q.parent
    compare(lock["build"]["staged"],fingerprint(original))
    info = read(OPENING/"worker.json")["worker"]
    abi = verified/"ext/abi"
    compare(info["abi"],digest(abi/"gdextension_interface.h"))
    compare(info["godot"],output(godot,"--version"))
    compare(info["config"],digest(slime/"worker.gdextension"))
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    compare(info["archive"],digest(archive))
    flags = shlex.split(output("pkg-config","--cflags","libcjson"))
    builds = {}
    for arm in ARMS:
        folder = out/arm
        folder.mkdir()
        src = folder/"src"
        shutil.copytree(original,src)
        if arm == "trial":
            subprocess.run(["patch","-f","-F","0","-p1","-i",(ROOT/"material.patch").resolve()],
                           cwd=src,check=True,timeout=20)
        _,compiler = compile_checks(folder,src)
        if arm == "trial":
            compile_checks(folder,src,True)
        subprocess.run([os.environ.get("CXX","clang++"),*info["flags"],"-I",abi,"-I",src,"-I",W,
                        *flags,src/"bridge.cpp",W/"worker.cpp",*(src/f.name for f in CORE),
                        archive,"-o",folder/LIB],check=True,timeout=180)
        compare(info["deps"],[s.strip() for s in output("otool","-L",folder/LIB).splitlines()[2:]])
        shutil.copyfile(slime/"worker.gdextension",folder/"worker.gdextension")
        builds[arm] = dict(source=fingerprint(src),compiler=compiler,library=digest(folder/LIB))
        print("Built",arm,flush=True)
    return builds


def analyze(exe, boards, work=-1, exact=False):
    tasks = [request(k,p,work=work) for k,p in boards.items()]
    if exact:
        tasks = [dict(t,exact=True) for t in tasks]
    rows = search_chunks(exe,tasks,6)
    compare(len(boards),len(rows))
    return dict(zip(boards,rows))


def collect(out, boards, arm):
    exe = out/arm/"checks"
    results = {}
    for label,work,exact in (("short",CAP,False),("normal",-1,False),("exact",-1,True)):
        rows = analyze(exe,boards,work,exact)
        require(all("line" in row and row["line"] for row in rows.values()),"Missing "+label)
        if not exact:
            compare(rows,analyze(exe,boards,work),arm+" repeat "+label)
        print(arm,label,len(rows),sum(r["resolutions"] for r in rows.values()),flush=True)
        save(out/arm/(label+".json"),rows)
        results[label] = rows
    for name,s in results["normal"].items():
        require(complete(s,5) or early_win(s),"Incomplete "+name)
        if complete(s,5):
            check_counters(s,True)
        compare_bounds(s,results["exact"][name])
    return results


def replay(godot,out,name,tasks):
    return group(godot,out/name,tasks,"res://"+str(ROOT/"replay.gd"))


def check_lines(godot,out,name,boards,answers):
    tasks = []
    for k,p in boards.items():
        lines = []
        for arm in ARMS:
            r = answers[arm][k]
            require(complete(r,5) or early_win(r),"Incomplete "+name)
            lines.append(dict(label=arm,moves=r["line"],trial=arm=="trial",value=r["value"]))
        tasks.append(dict(id=k,position=p,lines=lines))
    return replay(godot,out,name,tasks) if tasks else []


def clock(godot,verified,out,groups,results):
    # Restart Godot for each arm. Rotate the order of the two positions.
    timings = []
    for batch in range(2):
        measured = []
        for trial in range(3):
            order = ARMS if (trial+batch)%2==0 else ARMS[::-1]
            keys = PACKED if (trial+batch)%2==0 else PACKED[::-1]
            tasks = [request(k,groups["packed"][k],ms=7000) for k in keys]
            for arm in order:
                script = (SLIME if arm=="control" else ROOT)/"player.gd"
                folder = "timed"+str(batch)+"_"+str(trial)
                rows,rss = run(godot,verified,out/arm,folder,"res://"+str(script),list(map(play_request,tasks)))
                for t,r in zip(tasks,rows):
                    name = t["id"]
                    expected = results[arm]["normal"][name]
                    check_execution(t,r,expected)
                    s = r["search"]
                    require(s["depth"]==5 and s["status"]=="completed","Timing miss")
                    measured.append(dict(arm=arm,id=name,trial=trial,move=notation(r["played"]),rss=rss,
                                         us=r["elapsed_us"],setup=s["setup_us"],call=s["call_us"],
                                         work=s["resolutions"],first=s["iterations"][0]["ready_us"],
                                         gap=max(r["gaps_us"]),choices=r["played"]["choices"]))
            print("Clock",batch,trial,flush=True)
        timings.append(measured)
    return timings


def reference(godot,out,name,boards):
    return group(godot,out/name,short_tasks(boards),"res://"+str(ROOT/"search.gd"))


def check_reference(boards,short,refs):
    compare([t["id"] for t in short_tasks(boards)],[r["id"] for r in refs])
    for t in refs:
        arm,k = t["id"].split(".",1)
        compare(stable(t["search"]),canonical(short[arm][k]),t["id"])
    return sha(stable(refs))


def regressions(godot,out):
    # Both Slimes can have a stored piece at once. Compare the whole trace
    # with Godot, including leaves that do not make the final forecast.
    double = {t["id"]:t["position"] for t in controls() if t["id"].startswith("two_")}
    answers = {a:analyze(out/a/"checks",double,CAP) for a in ARMS}
    trace = check_reference(double,answers,reference(godot,out,"carriers",double))
    wins = dict(knight_white="b7b8=knight",knight_black="b2b1=knight",
                block_2_white="a1b2",block_2_black="a8b7")
    old = panel(frozen())
    boards = {k:old[k] for k in wins}
    a,b = (analyze(out/arm/"checks",boards) for arm in ARMS)
    compare(a,b,"solved positions")
    for k,r in a.items():
        compare(wins[k],notation(r["line"][0]))
        compare(999998 if k.startswith("knight") else 999995,int(r["value"]))
    return dict(moves=wins,prior=sha(a),both=trace)


def diff(first,second):
    compare(list(first),list(second))
    return dict(positions=len(first),moves=sum(first[k]["line"][0]!=s["line"][0] for k,s in second.items()),
                lines=sum(first[k]["line"]!=s["line"] for k,s in second.items()),
                scores=sum(first[k]["value"]!=s["value"] for k,s in second.items()))


def margins(control,trial):
    """Compare exact values for alternatives, including moves neither player took."""
    changes = {str(d):{} for d in range(1,6)}
    for k,r in control.items():
        other = trial[k]["tables"]
        compare(len(r["tables"]),len(other))
        for d,(first,second) in enumerate(zip(r["tables"],other),1):
            a,b = ({route_key(t["action"]):t["value"] for t in table} for table in (first,second))
            require(len(first)==len(a)==len(b)==len(second) and a.keys()==b.keys(),"Changed roots "+k)
            count = sum(v!=b[route] for route,v in a.items())
            if count:
                changes[str(d)][k] = count
    return changes


def tallies(groups,results):
    old = read(SLIME/"checks.json")["search"]
    for k,v in old["full"].items():
        compare(v["result"],sha(results["control"]["normal"][k]))
        compare(v["exact"],sha(results["control"]["exact"][k]))
    for k,v in old["queen"].items():
        compare(v["output"],sha(results["control"]["exact"][k]))
    data = {}
    for arm,observed in results.items():
        work = {mode:{g:sum(rows[k]["resolutions"] for k in boards) for g,boards in groups.items()}
                for mode,rows in observed.items()}
        queens = {k:[int(t[1]["value"]-t[0]["value"]) for t in observed["exact"][k]["tables"]]
                  for k in groups["queens"]}
        kills = [k for k,r in observed["normal"].items() if early_win(r)]
        compare(sorted(kills),sorted(["shield.lethal.white","shield.lethal.black","lethal_white","lethal_black"]))
        data[arm] = dict(outputs={k:sha(v) for k,v in observed.items()},work=work,queen_margin=queens,
                         immediate=kills,full=sum(complete(s,5) for s in observed["normal"].values()),
                         short_depths=dict(Counter(str(s["depth"]) for s in observed["short"].values())))
    return data


def summarize(groups,results,refs,lines,defenses,replies,extra,descendants,guards):
    boards = {k:p for g in groups.values() for k,p in g.items()}
    proofs = check_reference(boards,{a:results[a]["short"] for a in ARMS},refs)
    compare(list(boards),[r["id"] for r in lines])
    compare([len(t["lines"]) for t in forecasts(boards,results)],[len(t["lines"]) for t in lines])
    pairs,starts,safety = comparisons(groups,results,lines)
    compare(2*len(boards),len(safety))
    keys = [k for k,p in starts.items() if not p["battle"]["over"]]
    compare(keys,[r["id"] for r in replies])
    for arm in ARMS:
        compare(keys,list(defenses[arm]))
    judged = judge(pairs,starts,defenses)
    summary = {k:diff(*(results[a][k] for a in ARMS)) for k in ("normal","short")}
    safety_count = {a:sum(v[i] for v in safety.values()) for i,a in enumerate(ARMS)}
    compare(list(extra["control"]),[r["id"] for r in descendants])
    deeper = diff(*[extra[a] for a in ARMS])
    require(deeper["moves"]==0,"A changed child needs full root windows and fresh defenses")
    return dict(groups={k:len(b) for k,b in groups.items()},search=tallies(groups,results),
                rescored=margins(*(results[a]["exact"] for a in ARMS)),
                reference=proofs,guards=guards,summary=summary,roots=sum(len(r["roots"]) for r in lines),
                lines=sum(len(r["lines"]) for r in lines),proofs=sha(lines),
                safety=dict(tests=len(safety),passed=safety_count,results=sha(safety)),
                responses=dict(positions=len(keys),results=sha(defenses),proofs=sha(replies)),
                changed=judged,reject=verdict(judged,safety),
                children=dict(deeper,results=sha(extra),proofs=sha(descendants),
                              work={a:sum(r["resolutions"] for r in extra[a].values()) for a in ARMS}))


def verify(report,archive):
    for k in ("sources","evidence"):
        compare(archive[k],report[k],k)
    for arm in ARMS:
        compare(archive["build"][arm]["source"],report["build"][arm]["source"])
    # Runtime, peak memory and binary hashes are observations, not replay keys.
    def decisions(record):
        return [[{k:r[k] for k in ("arm","id","trial","move","work","choices")} for r in batch]
                for batch in record["timings"]]
    compare(decisions(archive),decisions(report))
    for batch in report["timings"]:
        require(all(0<r["us"]<=7000000 for r in batch),"CPU exceeded seven seconds")


def measure(godot,verified,slime,out):
    require(out!=Path.cwd() and Path.cwd() not in out.parents,"Use a fresh temporary directory")
    out.mkdir(parents=True)
    files = sources()
    groups = panels(slime)
    compare(read(ROOT/"freeze.json"),freeze(groups))
    boards = {k:p for g in groups.values() for k,p in g.items()}
    save(out/"boards.json",boards)
    builds = build(godot,verified,slime,out)
    results = {a:collect(out,boards,a) for a in ARMS}
    for label,cap in (("short",CAP),("normal",-1)):
        compare(results["trial"][label],analyze(out/"trial"/"sanitized",boards,cap),"sanitizers")
    guards = regressions(godot,out)
    refs = reference(godot,out,"shorts",boards)
    lines = replay(godot,out,"lines",forecasts(boards,results))
    pairs,starts,_ = comparisons(groups,results,lines)
    # Give each evaluator only the settled public state after the first action.
    settled = {k:p for k,p in starts.items() if not p["battle"]["over"]}
    print(len(pairs),"disagreements,",len(settled),"distinct replies to search",flush=True)
    answers = {a:analyze(out/a/"checks",settled) for a in ARMS}
    save(out/"defenses.json",answers)
    replies = check_lines(godot,out,"replies",settled,answers)
    starts = children(slime)
    compare(read(ROOT/"children.json")["inputs"],sha(starts))
    later = {k:v["position"] for k,v in starts.items()}
    extra = {a:analyze(out/a/"checks",later) for a in ARMS}
    for arm in ARMS:
        save(out/arm/"children.json",extra[arm])
    descendants = check_lines(godot,out,"descendants",later,extra)
    evidence = summarize(groups,results,refs,lines,answers,replies,extra,descendants,guards)
    timings = clock(godot,verified,out,groups,results)
    compare(files,sources(),"inputs changed")
    report = dict(sources=files,build=builds,evidence=evidence,timings=timings)
    save(out/"checks.json",report)
    verify(report,read(ARCHIVE))
    print("Slime material checks passed. Reasons to keep the control:",evidence["reject"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    for field in ("verified","slime","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.verified.resolve(),args.slime.resolve(),args.out.resolve())

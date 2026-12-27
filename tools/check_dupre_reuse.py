"""Qualify cheaper seven-ply searches before measuring player wait."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_engine import CORE, build, checked, compile_driver
from build_dupre_reuse import ROOT, trials
from check_dupre_deeper_order import DEPTH, SUPPLEMENT, cases, clock_boards, diffs, expensive_bait, safety
from check_dupre_horizon import clocks, inputs
from check_dupre_native import compare
from check_dupre_root_order import inspect
from check_dupre_table import inspect as memory
from compare_dupre_responses import inspect as decision
from compare_dupre_reuse import ARCHIVE as WORK, signature
from dupre_combined import prove
from dupre_deeper import apply
from dupre_deeper_order import run
from dupre_engine_baseline import verified
from dupre_grants import name, replay
from dupre_lab_play import replay as certificates
from dupre_match_safety import first
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds, run_search
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_wraith_order import intervals
from run_dupre_deeper import checked as sanitized_results
from time_dupre_extended_depth import positions

PLAN = ROOT/"qualification.json"
ARCHIVE = ROOT/"limits.json"


def exercise(folder,src):
    # Two original Wraith contacts now end by proof at six. Use the
    # later arrivals for clock cuts and retain the originals in sanitized().
    tests = {**clocks(),**{k:p for k,p in expensive_bait().items() if k.startswith("8.")}}
    shutil.copytree(src,folder)
    guard,ticks = DEPTH/"guard.cpp",DEPTH/"ticks.patch"
    apply(folder,ticks)
    shutil.copyfile(guard,folder/"guard.cpp")
    units = [folder/f for f in CORE if f not in ("search.cpp","resolve.cpp")]
    exe,info = compile_driver(folder,True,sources=[*units,folder/"guard.cpp"],name="guard")
    proc = subprocess.run([exe],input=json.dumps(list(tests.values())),text=True,capture_output=True,timeout=180)
    require(not proc.returncode and not proc.stderr,str((proc.returncode,proc.stderr[-900:])))
    counts = json.loads(proc.stdout)
    for field in ("deadlines","work","cancel"): compare(10*len(tests),counts[field])
    compare(0,counts["late"])
    return dict(compiler=info["compiler"],flags=info["flags"],inputs=sha(tests),
                guard=digest(guard),ticks=digest(ticks),checks=counts)


def sanitized(folder,src,exe,boards,prior):
    info = build(folder,src,sanitize=True)["drivers"]["checks"]
    del info["binary"]
    panel = {**clock_boards(),**cases(),**expensive_bait(),**{k:boards[k] for k in SUPPLEMENT}}
    tasks = [request(k,p,7,2_000_000) for k,p in panel.items()]
    limited = sanitized_results(exe,folder/"checks",tasks)
    compare([35,2],[len(limited),sum(r["verification"]=="strategy_win" for r in limited)])
    tests = [dict(t,exact=True) for t in tasks if t["id"] not in SUPPLEMENT]
    opened = sanitized_results(exe,folder/"checks",tests)
    compare(24,len(opened))
    compare([r["tables"] for r in run_search(prior,tests)],[r["tables"] for r in opened])
    for q,r in zip(tasks,limited):
        compare("completed",r["status"])
        memory(r)
        decision(q,r,{},{},{})
    ties = 0
    for a,b in zip(limited,opened):
        compare(["completed",7],[b["status"],b["depth"]])
        memory(b)
        ties += compare_bounds(a,dict(b,tables=b["tables"][:a["depth"]]))
    return dict(compiler=info,bounded=len(limited),exact=len(opened),ties=ties,checks=sha([limited,opened]))


def selected(book,builds):
    lock = read(WORK)
    compare(trials(book,builds),lock["source"])
    compare(lock["source"]["arms"]["passage"]["source"],read(ROOT/"history.json")["source"])
    arms = {k:builds/k/"engine" for k,v in lock["result"].items() if v["summary"]["save"]>0}
    return dict(prior=players(book)[0],**arms)


def shared(k,x,y):
    for r in (x,y):
        memory(r)
        legal = [inspect(tab,it) for tab,it in zip(r["tables"],r["iterations"])]
        require(all(a==legal[0] for a in legal),"Missing legal choices "+k)
    for d,(a,b) in enumerate(zip(x["iterations"],y["iterations"])):
        label = k+"/"+str(d+1)
        compare([a["score"],a["line"][0]],[b["score"],b["line"][0]],label)
        compare([signature(row) for row in x["tables"][d]],
                [signature(row) for row in y["tables"][d]],label)
    if not min(x["depth"],y["depth"]): compare(x["line"],y["line"],k)


def examine(godot,out,engines,jobs):
    compare(587,len(jobs))
    checks = {},{},{}
    subs = {}
    data = {k:dict(outputs=[],counts=Counter(),changes=[]) for k in engines}
    for start in range(0,len(jobs),16):
        batch = jobs[start:start+16]
        for arm,folder in engines.items():
            answers = run_search(folder/"checks",batch)
            compare(len(batch),len(answers))
            info = data[arm]
            info["outputs"].append(sha(answers))
            if arm=="prior": base = answers
            for i,(q,x,y) in enumerate(zip(batch,base,answers),start):
                label = q["id"]+"/"+str(q["work"])
                if y["status"]=="unsupported":
                    compare(x,y,label)
                    info["counts"]["unsupported"] += 1
                    continue
                require(y["resolutions"]<=q["work"],"Excess effort "+label)
                info["counts"][y["stop"] or "complete"] += 1
                if arm=="prior" or x!=y:
                    proofs,short = {},{}
                    decision(q,y,checks[0],proofs,short)
                    for target,extra in zip(checks[1:],(proofs,short)):
                        for p,r in extra.values(): target[sha([p,r])] = p,r
                if arm=="prior":
                    memory(y)
                    continue
                if x==y: continue
                shared(label,x,y)
                info["counts"]["affected"] += 1
                for field in ("status","depth","stop","verification","value"):
                    if x[field]!=y[field]: info["counts"]["different_"+field] += 1
                if x["line"][:1]!=y["line"][:1] or x["depth"]!=y["depth"] or x["stop"]!=y["stop"]:
                    info["changes"].append(dict(index=i,label=label,depth=[x["depth"],y["depth"]],
                        values=[x["value"],y["value"]],stops=[x["stop"],y["stop"]],
                        moves=[name(r["line"][0]) for r in (x,y)]))
                if x["line"][:1]!=y["line"][:1]:
                    info["counts"]["changed_action"] += 1
                    for key,r in (("prior",x),(arm,y)):
                        mark = str(i)+"/"+key
                        subs[mark] = dict(id=mark,position=q["position"],moves=r["line"][:1],cost=50)
        if start%96==0: print("Fixed requests",start+len(batch),flush=True)
    for stats in data.values(): stats["outputs"] = sha(stats["outputs"])
    lines,trees,quick = checks
    print("Cross-check",len(lines),"lines",len(subs),"submissions",flush=True)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        tactics = prove(godot,folder/"proofs",trees)
        prior = certificates(godot,folder,quick,{})
        review = replay(godot,folder,lines)
        risks,coverage,positions = first(godot,folder,subs)
    save(out/"positions.json",positions)
    return dict(inputs=sha(jobs),cases=data,lines=review,trees=sha(tactics),quick=prior,
                safety=coverage,submissions=list(subs),risks=risks,positions=sha(positions))


def limits(exe,boards,counts,truth):
    unsafe = {}
    for k,size in counts.items():
        ref, = run_search(exe,[request(k,boards[k])])
        safe = intervals(exe,k,boards[k],ref,truth[k],size-1)
        compare(size,len(safe))
        unsafe[k] = [i for i,item in enumerate(safe) if not item]
    return unsafe


def boundaries(arm,folder,boards):
    # Keep every original root and response in a completed iteration,
    # even at the first allocation or a stop mid-retry.
    lock = read(WORK)
    keys = [k for k,v in lock["kinds"].items() if v=="packed"]
    tasks = [request(k,boards[k],7,work=lock["work"]) for k in keys]
    full = dict(zip(keys,run(folder,tasks)))
    jobs = []
    for k,r in full.items():
        compare(lock["players"][arm][k]["output"],sha(r))
        memory(r)
        n = r["resolutions"]
        samples = {4095,4096,4097,5000,14000,80000}
        end = r["iterations"][-1]["resolutions"]
        samples.update([end-1,end,end+1])
        jobs.extend(request(k,boards[k],7,w) for w in sorted(samples) if 0<w<n)
    counts = Counter()
    outputs = []
    sentinel = request("promotion",boards["promotion"],7)
    for start in range(0,len(jobs),16):
        batch = jobs[start:start+16]
        answers = run_search(folder/"checks",[sentinel,*batch,sentinel])
        compare(full["promotion"],answers[0])
        compare(answers[0],answers[-1])
        outputs.append(sha(answers))
        for q,r in zip(batch,answers[1:-1]):
            ref = full[q["id"]]
            d = r["depth"]
            compare(["work",q["work"]],[r["stop"],r["resolutions"]])
            compare(ref["iterations"][:d],r["iterations"])
            compare(ref["tables"][:d],r["tables"][:d])
            if len(r["tables"])>d:
                table = r["tables"][d]
                compare(ref["tables"][d][:len(table)],table)
            decision(q,r,{},{},{})
            counts["allocated"] += int(memory(r)["bytes"]>0)
            counts[r["status"]] += 1
    require(0<counts["allocated"]<len(jobs),"Missing allocation boundary")
    return dict(samples=len(jobs),inputs=sha(jobs),outputs=sha(outputs),counts=counts)


def worker(godot,builds,folder,arm):
    src = builds/arm/"src"
    dest = folder/"worker"
    if not dest.exists(): build(dest,src,drivers=(),godot=godot)
    info = checked(dest,src)
    compare(checked(builds/arm/"engine",src)["source"],info["source"])
    return info


def check(godot,baseline,book,direct,games,builds,out):
    verified(baseline)
    engines = selected(book,builds)
    out.mkdir(exist_ok=True)
    boards = read(baseline/"boards.json")
    kinds,packed = positions(baseline,book,direct,games)
    compare(read(WORK)["kinds"],kinds)
    with TemporaryDirectory(dir=out) as tmp:
        counts,truth = safety(godot,boards,Path(tmp))
    data = dict(source=digest(WORK),script=digest(Path(__file__)),plan=digest(PLAN),limits=counts,
                truth=sha(truth),history=digest(ROOT/"history.json"),arms={})
    for arm,engine in engines.items():
        folder = out/arm
        folder.mkdir(exist_ok=True)
        print("Checking",arm,flush=True)
        record = data["arms"][arm] = dict(unsafe=limits(engine/"checks",boards,counts,truth))
        if arm=="prior": continue
        diff = record["differences"] = diffs(data["arms"]["prior"]["unsafe"],record["unsafe"])
        print(arm,"risks",diff,flush=True)
        src = builds/arm/"src"
        with TemporaryDirectory(dir=folder) as tmp:
            record["guard"] = exercise(Path(tmp)/"guard",src)
            print(arm,record["guard"]["checks"],flush=True)
            record["open"] = sanitized(Path(tmp)/"sanitized",src,engine/"checks",boards,engines["prior"]/"checks")
        record["boundary"] = boundaries(arm,engine,packed)
        record["worker"] = worker(godot,builds,folder,arm)
        print(arm,record["boundary"]["counts"],flush=True)
    data["regression"] = examine(godot,out,engines,list(inputs(boards,direct)))
    save(out/ARCHIVE.name,data)
    for k,v in data["regression"]["cases"].items(): print(k,v["counts"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","direct","games","builds","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

"""Test long Wraith pursuits with Godot, diagnostic depth and a leaf evaluation experiment."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_horizon import ROOT, build, cases, earlier, expensive_bait, proofs
from dupre_wraith_worker import CONTROL, LIMITS, PAIR, ROOT as WORKER
from probe_dupre_wraith_order import intervals
from run_dupre_native_search import group
from run_dupre_wraith_limits import grade, guard, selected
from run_dupre_wraith_play import bare, pair, scores

ARCHIVE = ROOT/"checks.json"
LINES = "res://"+str(ROOT/"lines.gd")
COST = {"control":0,"pair":0,"control-risk":50,"pair-risk":50,"pair-strong":100}
MAIN = ("6.white","6.black","8.white","8.black")
PACKED = ("wraith43","fork14","wraith42")


def sources():
    paths = [Path("tools")/s for s in ("dupre_wraith_horizon.py","run_dupre_wraith_horizon.py",
             "dupre_wraith_play.py","dupre_native_depth.py","dupre_wraith_worker.py",
             "run_dupre_wraith_limits.py","probe_dupre_wraith_order.py","run_dupre_wraith_play.py",
             "dupre_native/depth/proof.gd","dupre_depth_ladder.gd")]
    paths += [Path("scripts/core/pure")/s for s in ("wraith_core_rules.gd","classic_chess_core.gd")]
    paths += [ROOT/f for f in ("proof.gd","urgency.patch","lines.gd")]
    paths += [CONTROL,PAIR,WORKER/"checks.json",LIMITS/"oracle.gd",ROOT.parent/"play/oracle.gd"]
    return {str(p):digest(p) for p in paths}


def proof_summary(rows):
    report = {}
    for k in (*MAIN,*expensive_bait()):
        r = rows[k]
        compare(0,r["prompts"])
        safe = sorted(notation(p["move"]) for p in r["plans"] if p["safe"])
        rank = "1" if ".white" in k else "8"
        compare(sorted(["h"+rank+"g"+rank,"h"+rank+"g"+("2" if rank=="1" else "7")]),safe,k)
        compare(6,len(r["plans"]))
        report[k] = dict(safe=safe,work=r["work"])
        if k in MAIN:
            proof = rows[k+".capture"]
            require(rows[k+".prior"]["survives"] and not proof["survives"],"Wrong loss horizon "+k)
            require(rows[k+".clear"]["survives"],"Mark-free loss "+k)
            compare(k.startswith("8."),rows[k+".shift"]["survives"],k)
            require(proof["deaths"].get(k[0],0)>0,"No scheduled kill "+k)
            report[k].update(deaths=proof["deaths"],shuffle_steps=proof["steps"],
                             shifted=rows[k+".shift"]["survives"],clear=rows[k+".clear"]["survives"])
    return dict(cases=report,transcript=sha(rows))


def prior(folder,panel,truth):
    exe = folder/"checks"
    data = dict(zip(panel,run_search(exe,[request(k,p) for k,p in panel.items()])))
    for k,r in data.items():
        require(grade(r,r,truth[k])["safe"],"Lost completed decision "+k)
    unsafe = {}
    for k,v in read(PAIR)["risk"].items():
        safe = intervals(exe,k,panel[k],data[k],truth[k],v["limits"]-1)
        unsafe[k] = [i for i,b in enumerate(safe) if not b]
    save(folder/"prior.json",data)
    save(folder/"limits.json",unsafe)


def sum_work(data,keys):
    return sum(data[k]["resolutions"] for k in keys)


def prior_report(folder,arm,panel,boards,truth):
    base = arm.split("-")[0]
    before = read(folder.parent/base/"prior.json")
    expected = read(PAIR)["after"] if base=="pair" else read(LIMITS/"order.json")["before"]
    compare(expected,sha(before))
    data = read(folder/"prior.json")
    compare(sorted(panel),sorted(data))
    compare(read(CONTROL)["guard"],guard(folder/"checks",boards,truth))
    risk = read(PAIR)["risk"]
    new = read(folder/"limits.json")
    old = read(folder.parent/base/"limits.json")
    diffs = {}
    for k,v in risk.items():
        compare(v["after" if base=="pair" else "before"],len(old[k]),k)
        saved,lost = sorted(set(old[k])-set(new[k])),sorted(set(new[k])-set(old[k]))
        if saved or lost:
            diffs[k] = dict(saved=len(saved),lost=lost)
    fixed = run_search(folder/"checks",[request(k,p,work=840) for k,p in panel.items()])
    fixed_losses = [k for k,r in zip(panel,fixed) if not grade(r,data[k],truth[k])["safe"]]
    direct = sum(selected(truth[k],data[k]["line"][0])["direct"] for k in panel)
    compare(34,direct)
    unchanged = [k for k in panel if before[k]["line"][0]==data[k]["line"][0]]
    stress = ("pass_raise.white","pass_raise.black")
    require(not fixed_losses,"Lost an 840-unit defense")
    compare(len(panel),len(unchanged),"changed completed moves")
    return dict(boards=len(data),direct=direct,full=sha(data),fixed=sha(fixed),fixed_losses=fixed_losses,
                changed=sorted(set(panel)-set(unchanged)),windows=sha(new),differences=diffs,
                unsafe=sum(map(len,new.values())),work=dict(packed=sum_work(data,PACKED),
                stress=sum_work(data,stress),other=sum_work(data,set(panel)-set(PACKED)-set(stress))))


def summarize(result,proof=None):
    iterations = result["iterations"]
    safe = [i["depth"] for i in iterations if proof and selected(proof,i["line"][0])["safe"]]
    return dict(first=min(safe,default=None),safe=safe,work=[i["resolutions"] for i in iterations],
                moves=[notation(i["line"][0]) for i in iterations],scores=[int(i["score"]) for i in iterations])


def compare_depth(out,arm,inputs,truth):
    tasks = [request(k,p) for k,p in inputs.items()]
    shallow,exact,_ = pair(out/arm/"checks",tasks)
    report = {}
    lines = []
    def include(k,r,tag,proof):
        report.setdefault(k,{})[tag] = summarize(r,proof)
        for it in r["iterations"]:
            lines.append((f"{arm}/{k}/{tag}/{it['depth']}",inputs[k],it,COST[arm]))

    for k,s,e in zip(inputs,shallow,exact):
        include(k,s,"normal",truth[k] if k in MAIN or k.endswith(".queen") else None)
        compare(s["line"],e["line"])
    if not COST[arm]:
        keys = list(MAIN)+list(expensive_bait())
        deep = [dict(request(k,inputs[k],int(k[0])),witness=w) for w in (True,False) for k in keys]
        results,full,_ = pair(out/(arm+"-deep")/"checks",deep)
        for t,r,e in zip(deep,results,full):
            k,h = t["id"],t["depth"]
            if t["witness"]:
                compare(shallow[list(inputs).index(k)]["iterations"],r["iterations"][:5],k)
            tag = "extended" if t["witness"] else "plain"
            include(k,r,tag,truth[k])
            # At depth h-1 the final opponent action can be checked for
            # an immediate win. At h without this check we search it fully.
            values = scores(e["tables"][h-1-int(t["witness"])])
            compare(len(truth[k]["plans"]),len(values))
            for p in truth[k]["plans"]:
                compare(p["safe"],values[sha(bare(p["move"]))]>h-1000000,k)
    return report,lines,shallow


def replay(godot,out,lines):
    batch = [dict(id=k,position=p,cost=cost,moves=it["line"]) for k,p,it,cost in lines]
    rows = group(godot,out/"lines",batch,LINES)
    for r,(_,_,it,_) in zip(rows,lines):
        compare(int(it["score"]),r["score"],r["id"])
        compare(len(it["line"]),len(r["turns"]))
    return dict(lines=len(rows),actions=sum(len(r["turns"]) for r in rows),transcript=sha(rows))


def play(godot,out,inputs):
    """Re-search after every defensive move. Godot plays out both primaries."""
    pending = {}
    report = {}
    for arm in ("pair","pair-risk","pair-strong","pair-deep"):
        for k in (*MAIN,*expensive_bait()):
            for limit in ([-1] if arm=="pair-deep" else [840,-1]):
                name = arm+"/"+k+"/"+str(limit)
                pending[name] = (arm,k,limit,inputs[k])
                report[name] = dict(moves=[],depth=[],work=[],result="")
    for i in range(4):
        batch = []
        for name,(arm,k,limit,p) in pending.items():
            side = inputs[k]["current_turn"]
            compare(side,p["current_turn"])
            depth = int(k[0])-1 if arm=="pair-deep" else 5
            r, = run_search(out/arm/"checks",[request(k,p,depth,limit)])
            require(r["status"]!="unsupported" and r["stop"] in ("","work"),name)
            report[name]["depth"].append(r["depth"])
            report[name]["work"].append(r["resolutions"])
            reply = ("e8d8" if side=="white" else "e1d1") if i%2==0 else ("d8e8" if side=="white" else "d1e1")
            batch.append(dict(id=name,position=p,play=r["line"][0],reply=reply))
        finished = group(godot,out/("round"+str(i+1)),batch,LINES)
        for r in finished:
            name = r["id"]
            arm,k,limit,_ = pending.pop(name)
            report[name]["moves"].extend(r["moves"])
            report[name]["result"] = r["winner"]
            if not r["winner"] and 2*(i+1)<int(k[0]):
                pending[name] = (arm,k,limit,r["position"])
    require(not pending,"Incomplete sequence")
    return report


def timings(out,panel,inputs):
    """Fresh observations only. Rotate build order and reverse the positions."""
    import itertools
    import resource
    import statistics
    from run_dupre_native_settlement import native
    builds = ("pair","pair-risk","pair-strong")
    result = {}
    def cpu():
        t = resource.getrusage(resource.RUSAGE_CHILDREN)
        return t.ru_utime+t.ru_stime

    for label,keys,repeat in (("traps",MAIN,12),("packed",PACKED,1)):
        batch = []
        for k in keys:
            t = request(k,(panel if k in PACKED else inputs)[k])
            del t["id"]
            batch.append(t)
        trials = {arm:[] for arm in builds}
        for arm in builds:
            native(out/arm/"checks","search",batch)
        for i,order in enumerate(itertools.permutations(builds)):
            payload = (batch if i%2==0 else batch[::-1])*repeat
            for arm in order:
                start = cpu()
                rows = native(out/arm/"checks","search",payload)
                cpu_us = round((cpu()-start)*1000000/repeat)
                require(all(r["depth"]==5 and r["status"]=="completed" for r in rows),"Incomplete benchmark")
                elapsed = sum(r["iterations"][-1]["elapsed_us"] for r in rows)
                work = sum(r["resolutions"] for r in rows)
                trials[arm].append(dict(cpu_us=cpu_us,search_us=round(elapsed/repeat),work=work//repeat))
        medians = {}
        for arm,samples in trials.items():
            medians[arm] = {k:statistics.median(x[k] for x in samples) for k in samples[0]}
        result[label] = dict(repeat=repeat,medians=medians,samples=trials)
        print(label,medians,flush=True)
    save(out/"timings.json",result)


def edges(out,full,truth,inputs):
    """Use identical work around all iteration boundaries, even if costs shift."""
    names = ("pair","pair-risk","pair-strong")
    checks = {}
    for k in (*MAIN,*expensive_bait()):
        limits = sorted({0,1,840} | {it["resolutions"]+delta for arm in names
                        for it in full[arm][k]["iterations"] for delta in (-1,0,1)})
        tests = [request(k,inputs[k],work=n) for n in limits]
        outcomes = {}
        for arm in names:
            results = run_search(out/arm/"checks",tests)
            outcomes[arm] = set()
            for n,s in zip(limits,results):
                compare(min(n,full[arm][k]["resolutions"]),s["resolutions"])
                if not grade(s,full[arm][k],truth[k])["safe"]: outcomes[arm].add(n)
        old = outcomes["pair"]
        checks[k] = dict(limits=limits,unsafe=sorted(old),
            saved={arm:sorted(old-outcomes[arm]) for arm in names[1:]},
            lost={arm:sorted(outcomes[arm]-old) for arm in names[1:]})
    return checks


def additional_limits(out,panel,truth):
    """A costlier iteration can finish outside the original common sweep."""
    results = {arm:read(out/arm/"prior.json") for arm in COST}
    extra = {}
    for k,old in read(PAIR)["risk"].items():
        h = 3 if k.startswith("delay.") else 2
        end = max(r[k]["iterations"][min(h,r[k]["depth"])-1]["resolutions"]
                  for r in results.values())+1
        limits = list(range(old["limits"],end+1))
        if not limits: continue
        tests = [request(k,panel[k],work=n) for n in limits]
        failures = {}
        for arm,r in results.items():
            batch = run_search(out/arm/"checks",tests)
            losses = []
            for n,answer in zip(limits,batch):
                compare(min(n,r[k]["resolutions"]),answer["resolutions"])
                if not grade(answer,r[k],truth[k])["safe"]: losses.append(n)
            if losses: failures[arm] = losses
        extra[k] = dict(first=limits[0],last=limits[-1],unsafe=failures)
    return extra


def validate(out,godot,builds,boards,panel,prior_truth,proof):
    files = sources()
    inputs = {**cases(),**expensive_bait()}
    data = dict(sources=files,build=builds,inputs=sha(inputs),proof=proof_summary(proof),prior={},search={})
    all_lines = []
    full = {}
    for arm,cost in COST.items():
        folder = out/arm
        data["prior"][arm] = prior_report(folder,arm,panel,boards,prior_truth)
        report,lines,shallow = compare_depth(out,arm,inputs,proof)
        data["search"][arm] = report
        full[arm] = dict(zip(inputs,shallow))
        all_lines.extend(lines)
        for k,old in read(folder/"prior.json").items():
            for it in old["iterations"]:
                all_lines.append((f"{arm}/{k}/{it['depth']}",panel[k],it,cost))
        if arm in ("pair-risk","pair-strong"):
            tasks = [request(k,p) for k,p in inputs.items()]
            sanitizer = out/(arm+"-asan")/"sanitized"
            compare(shallow,run_search(sanitizer,tasks))
            compare(read(CONTROL)["guard"],guard(sanitizer,boards,prior_truth))
    data["extra"] = additional_limits(out,panel,prior_truth)
    data["edges"] = edges(out,full,proof,inputs)
    data["lines"] = replay(godot,out,all_lines)
    rounds = play(godot,out,inputs)
    save(out/"rounds.json",rounds)
    data["play"] = dict(transcript=sha(rounds),outcomes={k:v["result"] for k,v in rounds.items()},
                        examples={k:v for k,v in rounds.items() if k.startswith(("pair-risk/8.white/","pair/8.white/"))})
    compare(files,sources())
    save(out/"checks.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    return data


def run_trial(godot,out,worker):
    boards,panel,truth = earlier(worker)
    proof = proofs(godot,out,cases())
    extra = [dict(id=k,position=p,horizon=int(k[0])) for k,p in expensive_bait().items()]
    proof.update({r["id"]:r for r in group(godot,out/"expensive",extra,"res://"+str(LIMITS/"oracle.gd"))})
    proof_summary(proof)
    print("Independent defenses reproduced",flush=True)
    builds = {}
    for arm in COST:
        base,_,patch = arm.partition("-")
        _,builds[arm] = build(out/arm,base,patch=patch)
        if not patch:
            _,builds[arm+"-deep"] = build(out/(arm+"-deep"),base,deep=True)
        elif base=="pair":
            _,builds[arm+"-asan"] = build(out/(arm+"-asan"),base,patch=patch,sanitize=True)
        prior(out/arm,panel,truth)
        print(arm,"prior checks finished",flush=True)
    results = validate(out,godot,builds,boards,panel,truth,proof)
    print("Verified forecasts",results["lines"],flush=True)
    timings(out,panel,cases())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--worker",type=Path,required=True,help="Completed Wraith worker experiment directory")
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd()!=folder and Path.cwd() not in folder.parents,"Use a new temporary directory")
    folder.mkdir()
    run_trial(str(args.godot.resolve()),folder,args.worker.resolve())

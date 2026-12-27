"""Rebuild sealed trials, match every response to the CLI, verify outcomes with the pure game."""
from collections import Counter
from pathlib import Path

from build_dupre_combined import ROOT, engines
import check_dupre_grant_clock as grants
from check_dupre_combined import ARCHIVE as OFFLINE
from check_dupre_combined_owner import ARCHIVE as OWNERS
from check_dupre_native import compare
import check_dupre_root_clock as order
from check_dupre_strategy_clock import clock
from check_dupre_transfer import assess, played, summary
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import extra, name, replay
from dupre_lab_play import inspect, replay as short
from dupre_pace import TARGETS, estimate
from dupre_strategy import LABEL
from dupre_supplement import digest, read, require, save, sha
from dupre_transfer_defense import boards_after
from review_dupre_combined import relevant, review
from run_dupre_challenger import stable
from run_dupre_deeper_timed import committed, immediate, record, stats
from run_dupre_wraith_worker import check_row
from time_dupre_combined import (ARCHIVE, BATCHES, PROFILES, args_of, arguments, panel, start)
from time_dupre_pace import extra_request
from time_dupre_transfer import follow, seal


def match(p,r,target,expected,proofs):
    s = grants.submitted(r)
    f = s["forecast"]
    extra(f)
    if f.get("verification")==LABEL:
        committed(s,p)
        require("strategy" not in f and f["depth"]<7,"Worker exposed a strategy or exceeded the limit")
        compare(LABEL,expected["verification"])
        check_row(s,p,{k:v for k,v in expected.items() if k!="strategy"})
    elif f.get("stop")=="target" and f.get("strategy_work"):
        # The verifier is charged after publishing an iteration. Failed
        # proofs, including a rejected reply certificate, still cost work.
        committed(s,p)
        used = f["resolutions"]
        costs = [it["resolutions"] for it in f["iterations"]]
        spent = used-costs[-1]
        require(target and f["depth"] in (5,6) and f["depth"]==f["attempted"] and
                f["verification"]=="none" and f["status"]=="completed","Invalid soft stop")
        require(0<=spent<=f["strategy_work"]+f.get("replay_work",0),"Unexplained verification work")
        costs[-1] = used
        prediction = used if used>=target else min(estimate(costs),2**53-1)
        compare([prediction,"target"],[f["estimated_work"],expected["stop"]])
        require(prediction>target or used==target,"Stopped early")
        check_row(dict(s,forecast=dict(f,stop="")),p,dict(expected,stop=""))
    else:
        inspect(s,p,target,expected,proofs)


def search(godot,engine,out,parts):
    todo,lines,certs,attempts = {},{},{},Counter()
    for p,r,limit in parts:
        q = extra_request(stable(r),limit)
        if q: todo[q["id"]] = q
    results = dict(zip(todo,run(engine,list(todo.values()))))
    compare(len(todo),len(results))
    times,failures = [],[]
    for p,r,limit in parts:
        s = stable(r)
        q = extra_request(s,limit)
        match(p,r,limit,results[q["id"]] if q else None,certs)
        t = grants.step(r)
        times.append(t)
        if not t["timely"] or any(a>7_000_000 for a in t["prompt_us"]): failures.append(t)
        f = s["forecast"]
        for it in f.get("iterations",[]):
            key = sha([s["public"],it["line"],it["score"]])
            lines[key] = s["public"],it,False
        if f.get("strategy_work"):
            key = "confirmed" if f["verification"]==LABEL else "declined"
            attempts[key] += 1
            attempts[key+"_work"] += f["strategy_work"]
    checked = {k:(todo[k]["position"],v) for k,v in results.items() if v.get("depth")}
    judgments = prove(godot,out/"claims",checked)
    early = short(godot,out,certs,{})
    verified = replay(godot,out,lines)
    delays = [t["prompt_us"][0]-t["time"] for t in times
              if t["choices"] and t["choices"][0]["kind"]=="movement_type_grant"]
    return dict(queries=len(todo),results=sha(results),records=clock([played(r) for _,r,_ in parts]),
                prompt_count=sum(len(t["choices"]) for t in times),late_or_fallback=failures,
                grant_lag_us=delays,attempts=dict(attempts),strategies=len(judgments),proofs=sha(judgments),
                short=early,replay=verified)


def samples(boards,pack):
    checks,rows,parts = {},{},[]
    for (mode,batch),games in pack.items():
        inputs,cases = order.samples(boards,mode,games)
        parts.extend(inputs)
        trial = []
        for (case,i),(_,r,_) in zip(cases,inputs):
            t = record(r)
            f = r["forecast"]
            key = sha([r["settled"],t["actor"]])
            checks[key] = dict(id=key,position=r["settled"],actor=t["actor"])
            t.update(case=case,batch=batch,index=i,partial=f.get("pair"),after=key,
                     actual=grants.step(r)["move"],verification=f.get("verification",""))
            trial.append(t)
        rows[mode+"/"+batch] = trial
    return rows,checks,parts


def packed(godot,out,boards,pack):
    rows,jobs,parts = samples(boards,pack)
    safety = immediate(godot,out,jobs)
    issues = order.problems(rows,safety)
    # The pursuit controls involve only Classic and Wraith. They
    # contain no Quarterly choices, including in the forced replies.
    trials = {("combined",batch,mode):v for (mode,batch),v in pack.items()}
    paths = order.escapes(godot,out,trials,boards)
    for k,v in paths.items():
        if not v["survived"]: issues.append(dict(trial=k,flags=["pursuit"],moves=v["moves"]))
    profiles = {}
    for mode in PROFILES:
        all_rows = [r for batch in BATCHES for r in rows[mode+"/"+batch]]
        roots = [r for r in all_rows if r["case"] in order.PACK and not r["index"]]
        compare(72,len(roots))
        profiles[mode] = dict(order.panel(roots),all=stats(all_rows),
                             rook=[r["move"] for r in all_rows if r["case"]=="summon"],
                             batches_us=[sum(t["commit_us"] for t in roots if t["batch"]==b) for b in BATCHES])
    return dict(profiles=profiles,issues=issues,checks=safety,escapes=paths,rows=rows),parts


def add(parts,start,trail):
    p = start
    for r in trail:
        require(p and not p["battle"]["over"],"Unexpected continuation")
        parts.append((p,r,0))
        p = r["settled"]


def studies(exam,tests,lines,items,defense,replays,alt):
    proofs = {**read(grants.ARCHIVE)["proofs"],**read(grants.PRIOR)["trees"]}
    starts = boards_after(defense)
    primary,grant,plans,parts,paths = {},{},{},[],{}
    for (mode,batch),games in exam.items():
        key = batch+"/"+mode
        grant[key] = {}
        primary[key] = clock([played(r) for r in games.values()])
        if mode=="maximum": plans[batch] = {}
        for k,r in games.items():
            item = tests[k]
            p = item["position"]
            parts.append((p,r,TARGETS[mode]))
            real = lines[batch].get(k,[]) if mode=="maximum" else None
            if k in STUDIES: grant[key][k] = grants.assess(k,item,r,real,proofs)
            if mode!="maximum": continue
            add(parts,r["settled"],real)
            if k not in items: continue
            tag = defense["lookup"][batch][k]
            answer = defense["decisions"][tag]
            changed = alt[batch].get(k,[])
            add(parts,starts[batch].get(k),changed)
            result = assess(items[k],r,real,changed,answer,tag,replays)
            result["line"] = [name(x) for x in r["forecast"].get("line",[])]
            result["initial"]["move"] = grants.step(r)["move"]
            for label,continuation in (("actual",real),("alternative",changed)):
                for t,row in zip(result[label],continuation): t["move"] = grants.step(row)["move"]
            plans[batch][k] = result
    for mode in PROFILES:
        data = [r for b in BATCHES for r in grant[b+"/"+mode].values()]
        paths[mode] = {aim:grants.stats([r for r in data if r["aim"]==aim]) for aim in ("win","survive")}
    results = summary(items,plans)
    test = [plans[b][k]["initial"] for b in BATCHES for k in items]
    report = dict(grants=grant,answers=paths,attempts=primary,plans=plans,first=clock(test),summary=results,
                  resistance=digest(Path("tools/review_dupre_combined.py")),cases=defense["decisions"])
    return report,parts


STUDIES = set(panel())


def check(godot,base,package,folder,baseline,corner,out,finder,grade):
    grade.mkdir()
    _,engine,_ = engines(folder)
    boards,tests,pack,exam,lines,meta = start(godot,base,package,folder,baseline,corner,out,rebuild=grade/"rebuild")
    compare(read(OWNERS)["controllers"],meta["builds"])
    compare(read(OFFLINE)["index"]["version"],meta["worker"])
    items,_ = relevant(exam)
    defense,trace = review(godot,finder,exam,grade/"decisions")
    seal(out,"resistance",defense,False)
    alt = follow(out,meta["builds"]["maximum"],items,boards_after(defense),"spoiler",2)
    studies_report,plans = studies(exam,tests,lines,items,defense,trace,alt)
    print("Study panel",studies_report["first"],studies_report["answers"],flush=True)
    packed_report,positions = packed(godot,grade,boards,pack)
    print("Packed",packed_report["issues"],{k:v["pack"] for k,v in packed_report["profiles"].items()},flush=True)
    checked = search(godot,engine,grade,positions+plans)
    pack_path = ROOT.parent/"root-order/timed.json"
    data = dict(script=digest(Path(__file__)),prior=digest(pack_path),inputs=meta,
                sealed={k:digest(out/(k+".json")) for k in ("initial","ordinary","resistance","spoiler")},
                studies=studies_report,packed=packed_report,verified=checked)
    save(grade/ARCHIVE.name,data)
    print(checked["records"],len(checked["late_or_fallback"]),checked["replay"])


if __name__=="__main__":
    parser = arguments(__doc__)
    for key in ("grade","finder"): parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    check(*args_of(args),args.finder.resolve(),args.grade.resolve())

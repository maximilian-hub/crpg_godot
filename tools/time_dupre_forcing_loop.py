"""Test whether either unchanged desktop preview selects the verified routes under its normal clock."""
import argparse
from collections import defaultdict
from pathlib import Path

from check_dupre_advanced_trials import inputs
from check_dupre_native import compare
from dupre_advanced_arena import batch,prepare,VERSIONS
import dupre_advanced_live as live
from dupre_advanced_scores import move
from dupre_grants import primary
from dupre_supplement import digest,read,require,sha
import review_dupre_forcing_loop as loop
from time_dupre_advanced import solo
from dupre_report_stamp import stamp


def schedule(cases):
    plan = read(loop.PLAN)
    compare([77,83],plan["entries"])
    for i in range(plan["rounds"]):
        keys = sorted(cases,reverse=i==1)
        yield from solo([(k,cases[k]["board"],False) for k in keys],i,1,plan["seed"],"attempt"+str(i+1))


def play(args,mode):
    out = args.root/"loop-options"
    cases = loop.positions(args.root)
    jobs = dict(schedule(cases))
    compare(12,len(jobs))
    cfg = prepare(args.godot,args.book,args.table,args.build,args.package,out)
    version = dict(schedule=sha(jobs),inputs=sha(cases),arena=sha(cfg),
                   games=digest(loop.SOURCE),plan=digest(loop.PLAN),setup=digest(Path(loop.__file__)))
    stamp(out/"schedule.json",version,mode!="check")
    if mode=="prepare": return
    marks,records = {},{}
    for tag,block in jobs.items():
        marks[tag],records[tag] = batch(out,tag,block,godot=args.godot if mode=="play" else None)
    report = dict(version=version,marks=marks)
    stamp(out/"complete.json",report,mode=="play")
    if mode=="check": check(args,out,cases,report,jobs,records,cfg)


def check(args,out,cases,report,jobs,records,cfg):
    baseline = read(loop.ROOT/"loop-checked.json")
    compare([digest(loop.SOURCE),sha(cases),digest(loop.PLAN),digest(Path(loop.__file__))],
            [baseline[k] for k in ("games","inputs","protocol","study")])
    folder = args.root/"pawns"
    compare(digest(loop.ROOT/"loop-checked.json"),digest(folder/"loop-checked.json"))
    header = loop.pawns.checked(args.godot,folder)
    compare(header,{k:baseline[k] for k in header})
    main = read(loop.SOURCE)
    review = out/"review"
    review.mkdir(exist_ok=True)
    answers,extra,checks = {},{},{}
    pending = {v:{} for v in VERSIONS}
    for tag,block in jobs.items():
        compare(len(block),len(records[tag]))
        profile = cfg["profile"]
        for i,(job,record) in enumerate(zip(block,records[tag])):
            k = job["id"]
            idx = tag+"/"+k
            case = cases[k]
            (b,t,q), = inputs(job,record["turns"],profile["caps"],bool(profile["memory"]))
            compare([case["board"],False,[]],[b,any(job["book"].values()),t["played"]["choices"]])
            require(not q or not set(q).intersection(("tried","opening")),"Unexpected advice")
            r = answers[idx] = move(job,t,i==0)
            pending[r["player"]][idx] = b,t,q
            position = loop.base.clean(t["settled"])
            proof = main["proofs"][sha(b)]
            if primary(t["played"]) == primary(proof["action"]):
                r.update(test="attack",after="won")
            elif position == case["child"]:
                r.update(test="recorded",after=baseline["after"][k]["proof"]["status"])
            elif position["battle"]["over"]:
                r.update(test="terminal",after="won" if position["battle"]["result"]=="white" else "survives")
            else:
                code = sha([position,case["steps"]-1])
                if code not in extra:
                    question = loop.base.goal(position,"white",True,case["steps"]-1,limit=read(loop.base.PLAN)["work"])
                    a = loop.base.attempt(folder,header,question,code)
                    if a["status"] in loop.base.EXACT:
                        extra[code] = loop.solve(args.godot,folder,header,code,position,case["steps"]-1)
                    else:
                        extra[code] = dict(trial=loop.base.costs(a),proof=dict(status="open"))
                r.update(test=code,after=extra[code]["proof"]["status"])
    for who,items in pending.items():
        old = who=="openings"
        info,facts,_ = live.audit(args.godot,args.book if old else args.build,args.table,review,items,control=old,arena=True)
        checks[who] = dict(info,order=sha(list(items)))
        for idx,(_,t,_) in items.items():
            if idx in facts:
                compare(facts[idx]["winner"],t["settled"]["battle"]["result"])
                answers[idx].update(facts[idx])
            else: require(t["reason"],"Missing review")
    groups = defaultdict(list)
    for r in answers.values():
        earned = r["timely"] and r["actual"]=="worker" and not r["reason"] and r["after"]=="won"
        r["verified_win"] = earned
        groups["/".join([r["case"],r["player"],r["pace"]])].append(r)
    compare(8,len(groups))
    totals = {}
    for key,group in sorted(groups.items()):
        compare(3,len(group))
        totals[key] = sum(v["verified_win"] for v in group)
        print(key,totals[key],[(r["move"],r["depth"],r["after"],r["us"]) for r in group],flush=True)
    gaps = {k:v["gap_us"] for k,v in report["marks"].items() if abs(v["gap_us"])>15000000}
    final = dict(controls=digest(folder/"loop-checked.json"),method=digest(Path(__file__)),schedule=report["version"],
                 inputs=sha(report),checks=checks,totals=totals,answers=answers,extra=extra,gaps=gaps)
    stamp(out/"loop-clock.json",final,True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("prepare","play","check"))
    for k in ("godot","build","table","root","book","package"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    options = cli.parse_args()
    play(options,options.mode)

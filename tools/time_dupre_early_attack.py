"""Paired manual-step trials for verifying positive forecasts before deepening."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_early_attack as early
from check_dupre_advanced import calculate
from check_dupre_advanced_trials import inputs
from check_dupre_continuation import driver
from check_dupre_native import compare
import dupre_advanced_arena as arena
import dupre_advanced_live as live
from dupre_grants import primary
from dupre_report_stamp import stamp
from dupre_supplement import digest,read,require,sha
from run_dupre_challenger import stable
import time_dupre_tactical_trial as trial

ARMS = ("late","early")
VERIFIED = ("won","retained_win","reply_win","strategy_win","extended_win")


def orders(cases,repeats):
    require(set(repeats)<=set(cases) and len(repeats)==len(set(repeats)),"Invalid repeats")
    for cycle,names in enumerate((sorted(cases),sorted(repeats),sorted(repeats))):
        for i,key in enumerate(names):
            q = arena.task(key+"/"+str(cycle),cases[key]["position"],"advanced","maximum",71837)
            for arm in ARMS[::1 if (i+cycle)%2==0 else -1]:
                yield arm,key,cycle,q


def versions(args,folder):
    active = {}
    for side,worker,path in (("late",trial.build,args.lab),("early",early,args.out)):
        temp = folder/side
        info = worker.stage(args.godot,path,temp/"worker")
        active[side] = dict(info,driver=arena.driver(temp,"advanced",{"advanced":temp/"worker"}))
    return dict(versions=active,profile=read(early.prior.previous.TESTED)["version"],
                grader=digest(Path(trial.__file__)),script=digest(Path(__file__)),
                replay=digest(Path(live.__file__)),arena=digest(Path(arena.__file__)),
                judge=digest(trial.JUDGE),baseline=digest(args.build/"engine/checks"))


def controls(args,cases):
    # Known short attack with a compound answer. Test the stop paths
    # on a real board that can also finish all nine ordinary iterations.
    key = "games.balanced-cannon-slime-black.83"
    b = cases[key]["position"]
    q = dict(read(early.PLAN)["pace"],position=b,work=-1,ms=60000,witness=True)
    batch = [q]+[dict(q,fault=f) for f in range(1,5)]
    batch += [dict(q,ms=-1),dict(q,pace_from=5),dict(q,work=100000),
              dict(q,carry=[]),dict(q,ms=0)]
    new = early.build(args.godot,args.out)
    previous = trial.build.build(args.godot,args.lab)
    output = []
    for kind in ("checks","sanitized"):
        rows = stable(driver(args.out,"search",batch,kind))
        hit,expired,before,after,off = rows[:5]
        ordinary = hit["extension_win"]["ordinary"]
        require(ordinary["depth"] in (5,6),"Early proof did not run")
        info = expired.pop("early")
        compare([ordinary["depth"],0,0],[info["depth"],info["search"],info["audit"]])
        compare([dict(status="unsupported")]*2,[before,after])
        compare(expired,off)
        compare(off,rows[5])
        require(off["depth"]>ordinary["depth"],"Miss did not resume ordinary search")
        require(all("early" not in r for r in rows[5:]),"Unexpected early attempt")
        compare(stable(driver(args.lab,"search",batch[5:],kind)),rows[5:])
        # Drop only the duration of the intentionally expired check.
        output.append([rows,dict(info,us=0)])
    compare(*output)
    result = dict(phase="3d.3n.7s",key=key,script=digest(Path(__file__)),new=new,prior=previous,
                  jobs=sha(batch),answers=sha(output[0]),tests=len(batch),kinds=["checks","sanitized"],
                  verified=output[0][0][0]["extension_win"]["ordinary"]["depth"],
                  resumed=output[0][0][4]["depth"])
    stamp(args.out/"early-controls.json",result,True)
    print(result,flush=True)


def attempt(arm,turn,row):
    f = turn["forecast"]
    miss = f.get("early")
    win = f.get("extension_win",{}).get("ordinary")
    if win and win["depth"]<7:
        compare(["early",None,1000000-len(win["line"])],[arm,miss,win["value"]])
        return dict(depth=win["depth"],success=True,search=row["extra"],audit=row["audit"])
    if not miss: return None
    compare(["early",None],[arm,win])
    require(miss["depth"] in (5,6) and 0<=miss["us"]<=row["us"] and
            0<=miss["audit"]<=63488 and 0<=miss["search"]<=63488,"Invalid early miss")
    hits = [i["depth"] for i in f["iterations"] if 5<=i["depth"]<7 and i["line"] and
            i["score"]==1000000-len(i["line"])]
    require(hits and hits[0]==miss["depth"],"No matching positive forecast")
    return dict(miss,success=False)


def measure(q,t,arm):
    row,evidence = trial.validate(q,t)
    f = t["forecast"]
    info = attempt(arm,t,row)
    if info: row["early"] = info
    row.update(command=sha(primary(t["selected"])),decision=sha([primary(t["selected"]),t["played"]["choices"]]),
               win=f.get("verification") in VERIFIED or
                   (f.get("verification")=="tablebase" and f["tablebase"]["outcome"]=="win"))
    if row["win"] and "latest" not in row:
        row["latest"] = f.get("tablebase",{}).get("distance",1000000-f["value"])
    return row,evidence


def totals(rows):
    result = {}
    for key,pair in rows.items():
        repeated = key.rsplit("/",1)[1]!="0"
        group = result.setdefault("repeats" if repeated else "first",Counter())
        left,right = (pair[arm] for arm in ARMS)
        group["pairs"] += 1
        group["gains"] += int(right["win"] and not left["win"])
        group["losses"] += int(left["win"] and not right["win"])
        group["changed"] += int(left["decision"]!=right["decision"])
        if left["win"] and right["win"]:
            group["shorter"] += int(left["latest"]>right["latest"])
            group["longer"] += int(left["latest"]<right["latest"])
        group["early_attempts"] += int("early" in right)
        group["early_proved"] += int(right.get("early",{}).get("success",False))
        for arm,r in pair.items():
            group[arm+"_wins"] += int(r["win"])
            group[arm+"_extra"] += int("proof" in r)
            group[arm+"_us"] += r["us"]
            group[arm+"_late"] += int(r["us"]>7000000)
            group[arm+"_fallback"] += int(r["actor"]!="worker" or r["status"]=="unverified_fallback")
    return result


def check_bases(args,path,captured):
    # Replay each successful worker's own ordinary comparison, with
    # verification turned off by the work limit. The release engine has
    # no 7m or 7s extension at all. Do not credit incomplete iterations.
    questions,expected = {},{}
    for uid,(q,p) in captured.items():
        item = dict(q,work=p["work"],id="")
        key = sha(item)
        compare(item,questions.setdefault(key,item))
        expected[uid] = key,p
    path.mkdir()
    results = calculate(args.build/"engine/checks",list(questions.values()),path,"work")
    checked = dict(zip(questions,results))
    for uid,(key,p) in expected.items():
        r = checked[key]
        depth = p["depth"]
        compare([depth,p["work"]],[r["depth"],r["resolutions"]],uid)
        if depth<7:
            it = r["iterations"][depth-1]
            compare([p["value"],p["line"]],[int(it["score"]),it["line"]],uid)
            hits = [i["depth"] for i in r["iterations"] if i["depth"]>=5 and
                    i["line"] and i["score"]==1000000-len(i["line"])]
            compare(depth,hits[0],uid)
        else:
            compare([p["value"],p["line"]],[int(r["value"]),r["line"]],uid)
    return dict(requests=len(questions),answers=sha(checked),cases=sha(expected),n=len(expected))


def paired(args,tmp,cases,refs):
    name = "reset" if args.reset else "original"
    plan = read(early.PLAN)
    jobs = list(orders(cases,[] if args.reset else plan["again"]))
    root = args.out/("play-"+name)
    meta = dict(versions(args,tmp),series=name,order=sha(jobs),refs=refs)
    for arm in ARMS:
        path = root/arm
        if args.mode=="play": path.mkdir(parents=True,exist_ok=True)
        for dest in (tmp/arm,path):
            stamp(dest/"arena.json",dict(meta,arm=arm),dest!=path or args.mode=="play")
    grades,marks,claims,bases,originals,proofs = {},{},{},{},{},{}
    for arm,key,cycle,q in jobs:
        mark = str(cycle)+"."+key
        uid = arm+"/"+mark
        active,path = tmp/arm,root/arm
        if args.mode=="play" and not (path/mark).exists():
            arena.batch(active,mark,[q],godot=args.godot)
            (active/mark).rename(path/mark)
        marks[uid],(r,) = arena.batch(path,mark,[q])
        t, = r["turns"]
        row,proposal = measure(q,t,arm)
        pair = grades.setdefault(q["id"],{})
        require(arm not in pair,"Duplicate attempt")
        pair[arm] = row
        plain = {k:v for k,v in t["forecast"].items() if k!="early"}
        cfg = meta["profile"]
        (p,clean,request), = inputs(q,[dict(t,forecast=plain)],cfg["caps"],bool(cfg["memory"]))
        if proposal:
            compare(proposal,proofs.setdefault(row["proof"],proposal))
            claims[uid] = row
            bases[uid] = request,plain["extension_win"]["ordinary"]
        else:
            originals[uid] = p,clean,request
    compare(len(jobs),len(marks))
    summary = totals(grades)
    print(summary,flush=True)
    if args.mode=="play": return
    evidence = {}
    if originals:
        ordinary = tmp/"ordinary"
        ordinary.mkdir()
        evidence,_,_ = live.audit(args.godot,args.build,args.table,ordinary,originals,arena=True)
    check = check_bases(args,tmp/"comparisons",bases)
    validated = trial.evaluate(args.godot,tmp,proofs,claims)
    report = dict(meta,summary=summary,rows=grades,marks=marks,proofs=validated,
                  original=evidence,comparisons=check)
    stamp(args.out/("early-"+name+".json"),dict(report,check=sha(report)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("controls","play","grade"))
    for k in ("godot","root","lab","out","build","table"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--reset",action="store_true")
    args = cli.parse_args()
    boards,studies = trial.sources(args.root,args.reset)
    if args.mode=="controls":
        require(not args.reset,"Controls use a fixed original position")
        controls(args,boards)
    else:
        with TemporaryDirectory(dir=args.out) as folder:
            paired(args,Path(folder),boards,studies)

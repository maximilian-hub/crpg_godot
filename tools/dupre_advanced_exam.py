"""Transfer the original M4 safety and planning criteria to both packaged players."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from check_dupre_advanced import calculate
from check_dupre_advanced_trials import inputs
from check_dupre_native import compare
from check_dupre_planning import assess
from dupre_advanced_arena import MODES, ROOT, VERSIONS, batch, prepare, task
from dupre_advanced_live import audit as replay
import dupre_planning as judge
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_m4 import initialize
from run_dupre_native_coverage import CHECKS
from run_dupre_wraith_targets import integers
from time_dupre_planning import PANEL, PROTOCOL, positions

ARCHIVE = ROOT/"exam-checked.json"


def starts(godot,out):
    if not (out/"original").exists(): initialize(out/"original",str(godot))
    boards = positions(out)
    compare(PANEL,read("tools/dupre_m4_protocol.json")["panel"])
    for cycle in range(3):
        for pace in MODES[::1 if cycle%2==0 else -1]:
            for v in VERSIONS[::1 if (cycle+int(pace=="balanced"))%2==0 else -1]:
                tag = "-".join([v,pace,str(cycle)])
                yield tag,[task(k,boards[k],v,pace,90210) for k in PANEL[cycle:]+PANEL[:cycle]]


def save_once(out,name,data,play):
    path = out/name
    if play and not path.exists(): save(path,data)
    compare(read(path),data)


def conduct(godot,book,table,build,package,out,play):
    header = prepare(godot,book,table,build,package,out)
    cfg = header["profile"]
    original,followup = {},{}
    items = {v:{} for v in VERSIONS}
    inventory = read(CHECKS)["inventory"]

    def observe(tag,jobs,records,follow):
        dest = (followup if follow else original)[tag] = {}
        for q,record in zip(jobs,records):
            (p,t,s), = inputs(q,record["turns"],cfg["caps"],bool(cfg["memory"]))
            require(s is not None and t["actual"]=="worker" and not t["reason"],"Emergency requires review")
            if not follow: compare(inventory[q["id"]]["public"],sha(t["public"]))
            require("opening" not in s and "tried" not in s,"Unexpected advice")
            dest[q["id"]] = dict(t,id=q["id"])
            code = tag+"/"+q["id"]+("/reply" if follow else "")
            items[t["engine"]][code] = p,t,s

    initial = {}
    for tag,jobs in starts(godot,out):
        initial[tag],records = batch(out,tag,jobs,godot=godot if play else None)
        observe(tag,jobs,records,False)
    first = dict(arena=sha(header),protocol=digest(PROTOCOL),inputs=judge.sources(),
                 script=digest(Path(__file__)),original=initial)
    save_once(out,"starts.json",first,play)
    # No objective, challenge or historical move enters a worker request.
    path = out/"objectives.json"
    if play and not path.exists(): save(path,judge.audit(godot,out,original))
    findings = read(path)
    cases = judge.plans(godot,out,original,findings)
    second = {}
    for tag,branches in cases.items():
        v,pace,_ = tag.split("-")
        jobs = [task(k,b["position"],v,pace,90210) for k,b in branches.items()]
        if jobs:
            second[tag],records = batch(out,"fresh-"+tag,jobs,godot=godot if play else None)
            observe(tag,jobs,records,True)
        else: followup[tag] = {}
    seal = dict(first=sha(first),objectives=sha(findings),defenses=sha(cases),followup=second)
    save_once(out,"responses.json",seal,play)
    return header,original,followup,cases,findings,items,seal


def shorter(folder,root,items):
    jobs = {}
    expected = {}
    for p,t,q in items.values():
        steps = t["forecast"]["iterations"]
        if len(steps)<2: continue
        n = len(steps)-1
        request = dict(id="",position=q["position"],witness=True,depth=n,ms=-1,work=-1)
        k = sha(request)
        jobs[k] = dict(request,id=k)
        step = stable(steps[-2])
        compare(step,expected.setdefault(k,step))
    results = calculate(folder/"engine/checks",list(jobs.values()),root,"work")
    for k,r in zip(jobs,results):
        step = expected[k]
        compare(["completed","",step["depth"]],[r["status"],r["stop"],r["depth"]])
        compare(step,integers(r["iterations"][-1]))
        compare([step["score"],step["line"]],[int(r["value"]),r["line"]])
    return dict(n=len(results),queries=sha(jobs),decisions=sha(results))


def score(original,followup,cases,findings,godot,out):
    measures,records = {},{}
    for v in VERSIONS:
        for pace in MODES:
            key = v+"-"+pace
            rows = []
            for cycle in range(3):
                tag = key+"-"+str(cycle)
                for k,t in original[tag].items():
                    branch = cases[tag].get(k)
                    reply = followup[tag].get(k)
                    r = assess(godot,out,k,t,findings[k],branch,reply,None)
                    rows.append(r)
                    records[tag+"/"+k] = r
            follow = [r["follow"] for r in rows if r.get("follow")]
            compare({k:3 for k in PANEL},dict(Counter(t["id"] for t in rows)))
            def count(predicate):
                return {k:sum(bool(predicate(t)) for t in rows if t["id"]==k) for k in judge.MOTIFS}
            earned = count(lambda t:t["planning_credit"])
            motifs = [k for k,c in earned.items() if c>=2]
            safe = sum(r["safe"] for r in rows)
            all_rows = rows+follow
            measures[key] = dict(n=len(rows),safe=safe,fresh=len(follow),
                forecast_and_reply=count(lambda r:r["sound"] and r["forecast_ok"] and r["adapted"]),
                additional=earned,timely=sum(r["on_time"] for r in all_rows),
                threshold=safe==len(rows) and all(r["on_time"] for r in follow) and
                           len(motifs)>=2 and any(k.startswith("cannon") for k in motifs),
                median_us=median(r["commit_us"] for r in rows),max_us=max(r["commit_us"] for r in all_rows))
    return measures,records


def verify(godot,book,table,build,package,out,work):
    header,orig,replies,cases,objectives,items,seal = conduct(godot,book,table,build,package,out,False)
    work.mkdir(exist_ok=True)
    # Run the independent referee a second time, after all responses have been saved.
    compare(objectives,judge.audit(godot,out,orig))
    marks = {}
    for v,source in zip(VERSIONS,(book,build)):
        evidence,safety,_ = replay(godot,source,table,work,items[v],control=v=="openings",arena=True)
        short = shorter(source,work,items[v])
        marks[v] = dict(trace=evidence,safety=sha(safety),shallower=short)
    totals,rows = score(orig,replies,cases,objectives,godot,out)
    result = dict(versions=header["versions"],proof=marks,original=sha(seal),summary=totals,
                  judge=judge.sources(),grader=digest(Path("tools/check_dupre_planning.py")),
                  method=digest(Path(__file__)),tests=rows)
    save(work/ARCHIVE.name,result)
    print(totals)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","table","build","package","out")
    for key in keys: cli.add_argument("--"+key,type=Path,required=True)
    cli.add_argument("--review",type=Path,help="Verify sealed games into this directory")
    args = cli.parse_args()
    paths = [getattr(args,k).resolve() for k in keys]
    if args.review: verify(*paths,args.review.resolve())
    else: conduct(*paths,True)

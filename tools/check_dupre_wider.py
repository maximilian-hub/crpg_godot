"""Check through-commit latency, pure tactical replies and deeper comparisons."""
from collections import Counter
from pathlib import Path

from check_dupre_combined_clock import match
from check_dupre_grant_clock import submitted
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_gain_wide import ORACLE, aggregate, examine
from dupre_gain_wide import evaluation, score_arm
from dupre_grants import extra, name, replay
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_timed import check_clock, committed
from run_dupre_wraith_worker import check_row
from time_dupre_wider import ARMS, BATCHES, CAPS, ROOT, args_of, arguments, collect, engines

REPORT = ROOT/"wider-results.json"
HORIZONS = (3,4,5,6)


def tasks(items,games,history,boards):
    questions,fast,deep = {},{},{}
    for (arm,batch),samples in games.items():
        if arm=="live": continue
        cap = CAPS[arm]
        for k,r in samples.items():
            if r["actual"]=="emergency": continue
            f = r["forecast"]
            target = TARGETS.get(arm,0)
            work = f["resolutions"] if f["stop"]=="clock" else -1
            t = dict(request("",r["public"],cap,work),target=target)
            key = sha(t)
            questions[key] = dict(t,id=key)
            fast[arm,batch,k] = key
    for tag,p in boards.items():
        e = history["events"][tag]
        if p["battle"]["over"]:
            compare(e["winner"],p["battle"]["result"])
            continue
        require(p["current_turn"]!=e["actor"],"Unmodeled retained primary")
        for cap in HORIZONS:
            t = request("",p,cap)
            key = sha(t)
            questions[key] = dict(t,id=key)
            deep[tag,cap] = key
    return questions,fast,deep


def verify_games(items,games,mapping,results):
    certificates_by_key = {}
    for (arm,batch),rows in games.items():
        for k,r in rows.items():
            if arm=="live":
                require(r["performance"]["work_units_started"]<=4096,"Live budget")
                continue
            p = items[k]["position"]
            row = submitted(r)
            key = mapping.get((arm,batch,k))
            expected = results[key] if key else None
            f = row["forecast"]
            if CAPS[arm]==7 or not key or f.get("verification") in ("strategy_win","reply_win"):
                match(p,r,TARGETS.get(arm,0),expected,certificates_by_key)
                continue
            cap = CAPS[arm]
            committed(row,p)
            extra(f)
            if f["stop"]=="clock":
                check_clock(row,cap,expected)
            else:
                compare(["completed",""],[f["status"],f["stop"]])
                require(f["depth"]==cap or f["verification"] in ("won","retained_win"),"Unexplained stop")
                check_row(row,p,expected)
    return certificates_by_key


def referee(godot,engine,out,cases,items,games,boards):
    questions,fast,deep = tasks(items,games,cases,boards)
    results = dict(zip(questions,run(engine,list(questions.values()))))
    compare(len(questions),len(results))
    certs = verify_games(items,games,fast,results)
    lines,trees = {},{}
    for key,r in results.items():
        p = questions[key]["position"]
        extra(r)
        if r.get("depth"): trees[key] = p,r
        if r.get("verification")=="reply_win":
            certs[sha([p,r["line"],r["proof"]])] = p,r
        for it in r.get("iterations",[]):
            lines[sha([p,it["line"],it["score"]])] = p,it,False
    checked = prove(godot,out/"strategies",trees)
    for tag,e in cases["events"].items():
        e["scores"] = []
        e["replies_by_cap"] = {}
        if not e["winner"]:
            for cap in HORIZONS:
                key = deep[tag,cap]
                q = results[key]
                compare(["completed",""],[q["status"],q["stop"]])
                require(q["depth"]==cap or q["verification"] in ("won","retained_win","reply_win","strategy_win"),
                        "Unsupported early claim")
                value = -int(q["value"])
                if abs(value)>=999990:
                    require(q["verification"]!="strategy_win" or key in checked,"Missing certificate")
                e["scores"].append(value)
                e["replies_by_cap"][str(cap)] = dict(depth=q["depth"],verification=q["verification"],
                                    value=value,line=[name(m) for m in q["line"]],work=q["resolutions"])
        e["median"] = evaluation(e)
    return dict(questions=len(questions),inputs=sha(questions),answers=sha(results),forecasts=replay(godot,out,lines),
                certificates=certificates(godot,out,certs,{}),strategies=len(checked),trees=sha(checked))


def report(cases,groups,records):
    results = {}
    for arm in ARMS:
        rows = {k:score_arm(k,arm,cases["events"],t,records) for k,t in cases["decisions"].items()}
        groups_by_name = {k:aggregate(ids,rows) for k,ids in groups.items()}
        clocks = [t for row in rows.values() for t in row["trials"]]
        flags = Counter(f for t in clocks for f in t["flags"])
        results[arm] = dict(rows=rows,groups=groups_by_name,failures=dict(flags),
                            total_us=sum(t["commit"] for t in clocks),trials=len(clocks))
    return results


def check(godot,base,package,folder,out,grade):
    grade.mkdir()
    _,engine,_ = engines(folder)
    header,items,games = collect(godot,base,package,folder,out,rebuild=grade/"rebuild")
    cases,boards = examine(godot,grade,items,games)
    print("Distinct commitments",len(boards),flush=True)
    saved = referee(godot,engine,grade,cases,items,games,boards)
    numbers = report(cases,header["positions"]["groups"],games)
    for k,v in numbers.items(): print(k,v["failures"],v["groups"],flush=True)
    sources = {p.name:digest(p) for p in (Path(__file__),ORACLE,Path("tools/dupre_gain_wide.py"),
                                           Path("tools/check_dupre_combined_clock.py"))}
    archive = dict(inputs=header,script=sources,sealed=digest(out/"decisions.json"),boards=cases,
                   checked=saved,results=numbers)
    save(grade/REPORT.name,archive)


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--grade",type=Path,required=True)
    args = parser.parse_args()
    check(*args_of(args),args.grade.resolve())

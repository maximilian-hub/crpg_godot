"""Verify real worker decisions, count completed iterations and compare the same positions."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_play import note, question
from check_dupre_extended_depth import strategy, validate, validate_lines
from check_dupre_grant_clock import submitted
from check_dupre_native import compare
from check_dupre_pairs import timing
from dupre_combined import attest
from dupre_deeper_order import run
from dupre_grants import extra
from dupre_lab_play import replay as certificates
from dupre_match_safety import risks
from dupre_pace import TARGETS,estimate
from dupre_proofs import verified
from dupre_raise_observer import reactions
from dupre_strategy import LABEL
from dupre_supplement import digest,read,require,save,sha
from run_dupre_deeper_timed import check_clock,committed
from run_dupre_wraith_worker import check_row
from time_dupre_extended_depth import CAPS,MODES,ROOT,batch,positions,schedule,stage_all

ARCHIVE = ROOT/"timed-results.json"
FLOORS = (3,5,7,8,9,10,12,15,20)


def soft(f,cap,target):
    """Recompute the pacing decision, including unsuccessful proof attempts."""
    d = f["depth"]
    require(target and 5<=d<cap and d==f["attempted"] and f["stop"]=="target" and
            f["verification"]=="none" and f["status"]=="completed","Invalid soft stop")
    spent = f["resolutions"]
    costs = [it["resolutions"] for it in f["iterations"]]
    compare(d,len(costs))
    require(0<=spent-costs[-1]<=f.get("strategy_work",0)+f.get("replay_work",0),
            "Unexplained verification work")
    costs[-1] = spent
    predicted = spent if spent>=target else min(estimate(costs),2**53-1)
    compare(predicted,f["estimated_work"])
    require(predicted>target or spent==target,"Invalid pace prediction")


def check(p,t,cap,target,r):
    s = submitted(t)
    committed(s,p)
    if t["actual"]=="emergency":
        require(t["reason"] in ("unsupported","deadline"),"Unrecognized emergency")
        if t["reason"]=="deadline" and t["calls"]==1:
            compare({},t["forecast"])
        else: check_row(s,p,r,t["reason"])
        return
    f = s["forecast"]
    compare([f["depth"],target],[t["details"]["depth"],t["details"]["target"]])
    extra(f)
    if f["stop"]=="clock": return check_clock(s,cap,r)
    if f["stop"]=="target":
        soft(f,cap,target)
        compare("target",r["stop"])
        return check_row(dict(s,forecast=dict(f,stop="")),p,dict(r,stop=""))
    trim = {LABEL:"strategy","reply_win":"proof"}.get(f["verification"])
    if trim:
        require(trim not in f and r[trim] and 3<=f["depth"]<cap,"Invalid certificate delivery")
        r = {k:v for k,v in r.items() if k!=trim}
    check_row(s,p,r)


def collect(baseline,book,direct,trial,source,played):
    kinds,boards = positions(baseline,book,direct,source)
    return unpack(kinds,boards,book,direct,trial,source,played)


def unpack(kinds,boards,book,direct,trial,source,played,**options):
    header = stage_all(boards,book,direct,trial,source,played,**options)
    marks,items,rows,queries = {},{},{},{a:{} for a in CAPS}
    for arm,mode,label,jobs in schedule(boards):
        tag = "/".join((arm,mode,label))
        marks[tag],records = batch(played,arm,mode,label,jobs)
        for rec in records:
            t, = rec["turns"]
            k = rec["id"]
            code = tag+"/"+k
            require(code not in rows,"Repeated trial")
            p = boards[k]
            target = TARGETS[mode]
            items[code] = p,t,target
            f = t["forecast"]
            key = ""
            if t["reason"]!="deadline":
                q = question(t,target,depth=CAPS[arm])
                key = q["id"]
                compare(q,queries[arm].setdefault(key,q))
            checks = reactions(t)
            compare(len(t["played"]["choices"]),len(t["answers_us"]))
            require(t["answers_us"]==sorted(t["answers_us"]) and
                    all(u>=t["commit_us"] for u in t["answers_us"]),"Unordered responses")
            rows[code] = dict(note(t),key=k,group=kinds[k],player=arm,pace=mode,query=key,
                    board=sha(t["settled"]),action=sha(t["played"]),choices=t["played"]["choices"],
                    difference=sum(c["actual"]!=c["expected"] for c in checks),
                    work=f.get("resolutions",0),status=f.get("status",""),value=f.get("value"),
                    attempted=f.get("attempted",0),verified=f.get("verification",""),
                    length=len(f.get("line",[])))
    compare(len(boards)*3*len(CAPS)*len(MODES),len(rows))
    stamp = dict(header=header,marks=marks)
    compare(read(played/"complete.json"),stamp)
    return stamp,items,rows,queries


def verify(godot,book,trial,out,rows,items,queries,*,shared_worker=False):
    proofs,goals,answers,lines,forced,results = {},{},{},{},set(),{}
    engines = dict(seven=players(book)[0],twenty=trial/"engine")
    for arm,questions in queries.items():
        cap = CAPS[arm]
        data = run(engines[arm],list(questions.values()))
        compare(len(questions),len(data))
        if shared_worker and arm=="seven":
            # A mixed game uses a single loaded library for both players.
            # Check the full seven-ply result against the frozen player
            # before requiring the actual memory use of the larger table.
            from check_dupre_horizon import equal
            replayed = run(engines["twenty"],list(questions.values()))
            compare(len(data),len(replayed))
            for x,y in zip(data,replayed): equal(x,y)
            data = replayed
        for (key,q),r in zip(questions.items(),data):
            compare(cap,q["depth"])
            require(key not in results,"Reused request")
            results[key] = r
            p = q["position"]
            if r["status"]=="unsupported":
                compare(dict(status="unsupported"),r)
                continue
            if r["stop"]=="target":
                soft(r,cap,q["target"])
                validate(p,dict(r,stop=""),r["depth"])
            else: validate(p,r,cap)
            for it in r["iterations"]:
                label = sha([p,it["line"],it["score"]])
                lines[label] = p,it
            if r["verification"] in ("won","retained_win"): forced.add(label)
            if r["verification"]=="reply_win": proofs[key] = p,r
            tree = strategy(p,r,cap)
            if tree: goals[key],answers[key] = tree
    prefixes = {}
    for code,(p,t,target) in items.items():
        v = rows[code]
        r = results.get(v["query"])
        check(p,t,CAPS[v["player"]],target,r)
        if r and "iterations" in r:
            # The added capacity cannot change the common completed search.
            for i,it in enumerate(r["iterations"][:7]):
                entry = sha([it,r["tables"][i]])
                compare(prefixes.setdefault((v["key"],i),entry),entry,code)
    trees = verified(godot,out/"trees",goals,answers) if goals else {}
    for k,r in trees.items(): attest(results[k],r)
    replay = validate_lines(godot,out,lines,forced)
    short = certificates(godot,out,proofs,{})
    facts,meta = risks(godot,out,items)
    boards = {}
    for code,v in rows.items():
        v["risks"] = facts[code]
        after = items[code][1]["settled"]
        compare(after["battle"]["result"],facts[code]["winner"])
        compare(boards.setdefault(v["board"],after),after)
    save(out/"positions.json",boards)
    return dict(requests=len(results),inputs=sha(queries),answers=sha(results),prefixes=len(prefixes),
                replay=replay,claims=len(trees),proofs=sha(trees),short=short,safety=meta,positions=sha(boards))


def reliable(block):
    compare(3,len(block))
    depths = [r["depth"] if r["us"]<=7000000 and not r["error"] and r["actual"]=="worker"
              else 0 for r in block]
    return sorted(depths)[1]


def summary(entries):
    by_case = defaultdict(list)
    for v in entries: by_case[v["key"]].append(v)
    achieved = [reliable(block) for block in by_case.values()]
    return dict(timing(entries),cases=len(by_case),work=sum(v["work"] for v in entries),
        partial=sum(v["status"]=="partial_comparison" for v in entries),
        danger=sum(not v["risks"]["safe"] for v in entries),
        proved=sum(v["verified"] not in ("","none") for v in entries),
        mismatched=sum(v["difference"] for v in entries),
        varied=sum(len({v["action"] for v in block})>1 for block in by_case.values()),
        floor={str(n):sum(d>=n for d in achieved) for n in FLOORS},
        best=max(r["depth"] for r in entries),reliable=max(achieved))


def overview(rows):
    groups = sorted({v["group"] for v in rows.values()})
    report = {}
    for g in groups+["all"]:
        report[g] = {}
        for mode in MODES:
            parts = {a:defaultdict(list) for a in CAPS}
            for code,v in rows.items():
                if v["pace"]==mode and g in ("all",v["group"]):
                    parts[v["player"]][v["key"]].append(v)
            first,second = parts.values()
            compare(set(first),set(second))
            revised,changed,earlier,later,damage = [],[],[],[],[]
            for k,a in first.items():
                b = second[k]
                x,y = reliable(a),reliable(b)
                if x>y: earlier.append(k)
                if x<y: later.append(k)
                left,right = ({v["action"] for v in arm} for arm in (a,b))
                if left!=right: revised.append(k)
                if left.isdisjoint(right): changed.append(k)
                if min(r["risks"]["safe"] for r in a)>min(r["risks"]["safe"] for r in b):
                    damage.append(k)
            arms = {k:summary([r for block in v.values() for r in block]) for k,v in parts.items()}
            report[g][mode] = dict(arms,revised=revised,disjoint=changed,deeper=later,
                                   shallower=earlier,exposed=damage)
    return report


def audit(godot,baseline,book,direct,trial,source,played,out):
    stamp,items,rows,queries = collect(baseline,book,direct,trial,source,played)
    out.mkdir()
    checks = verify(godot,book,trial,out,rows,items,queries)
    return dict(driver=digest(Path(__file__)),session=sha(stamp),header=stamp["header"],
                tests=rows,summary=overview(rows),**checks)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","baseline","book","direct","trial","source","played","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = audit(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,result)
    print(result["summary"]["all"])

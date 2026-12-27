"""Replay all live defense submissions, both halves of each bound and regular wins."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_book_play import note,question
from check_dupre_delay import LABEL,extract,replay_certificates
from check_dupre_extended_clock import check,validate,validate_lines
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
from dupre_supplement import digest,read,require,save,sha
from check_dupre_extended_depth import strategy
from run_dupre_deeper_timed import committed
from run_dupre_wraith_worker import check_row
from time_dupre_delay import ARCHIVE,MODES,PLAYERS,cases,collect,configure


def paced(r,target):
    costs = [it["resolutions"] for it in r["iterations"]]
    d = r["depth"]
    keys = ("strategy_work","replay_work","defense_work")
    spent = r["resolutions"]
    require(target>0 and r["stop"]=="target" and 5<=d<20 and r["verification"]=="none" and
            d==r["attempted"]==len(costs) and r["status"]=="completed","Bad target stop")
    require(0<=spent-costs[-1]<=sum(r.get(k,0) for k in keys),"Unexplained work")
    costs[-1] = spent
    expected = spent if spent>=target else min(estimate(costs),2**53-1)
    compare(expected,r["estimated_work"])
    require(expected>target or spent==target,"Ineligible target stop")


def delivered(p,t,target,r):
    f = t["forecast"]
    if f.get("verification")==LABEL:
        s = submitted(t)
        committed(s,p)
        compare([f["depth"],target],[t["details"]["depth"],t["details"]["target"]])
        require("force" not in f and "delay" not in f,"Worker serialized check-only trees")
        check_row(s,p,{k:v for k,v in r.items() if k not in ("force","delay")})
    elif f.get("stop")=="target" and f.get("defense_work"):
        s = submitted(t)
        committed(s,p)
        compare([f["depth"],target],[t["details"]["depth"],t["details"]["target"]])
        paced(f,target)
        check_row(dict(s,forecast=dict(f,stop="")),p,dict(r,stop=""))
    else: check(p,t,20,target,r)


def audit(godot,temp,queries,previous,trial):
    outputs,lines,goals,answers,replies = {},{},{},{},{}
    forced = set()
    for name,build in zip(PLAYERS,(previous,trial)):
        jobs = queries[name]
        data = run(build/"engine",list(jobs.values()))
        compare(len(jobs),len(data))
        outputs[name] = dict(zip(jobs,data))
        for (k,q),r in zip(jobs.items(),data):
            key,p = name+"/"+k,q["position"]
            extra(r)
            compare(20,q["depth"])
            if name=="control": require(not r.get("defense_work"),"Defense active in control")
            extract(q,r,last=True)
            if r["stop"]=="target":
                paced(r,q["target"])
                validate(p,dict(r,stop=""),r["depth"])
            else: validate(p,r,r["depth"] if r["verification"]==LABEL else 20)
            for it in r["iterations"]:
                h = sha([p,it["line"],it["score"]])
                lines[h] = p,it
            if r["verification"] in ("won","retained_win"): forced.add(h)
            if r["verification"]=="reply_win": replies[key] = p,r
            if r["verification"]!=LABEL:
                task = strategy(p,r,20)
                if task: goals[key],answers[key] = task
    wins = verified(godot,temp/"wins",goals,answers) if goals else {}
    for k,v in wins.items():
        arm,case = k.split("/")
        attest(outputs[arm][case],v)
    proof = replay_certificates(godot,temp/"delay",queries["defense"],outputs["defense"],last=True)
    replay = validate_lines(godot,temp,lines,forced)
    short = certificates(godot,temp,replies,{})
    return outputs,dict(n=sum(map(len,queries.values())),requests=sha(queries),outcomes=sha(outputs),
                        lines=replay,delays=proof,wins=len(wins),claims=sha(wins),short=short)


def summary(rows):
    result = {}
    for arm in PLAYERS:
        for pace in MODES:
            group = [v for v in rows.values() if (v["arm"],v["pace"])==(arm,pace)]
            verified_rows = [v for v in group if v["verified"]==LABEL]
            result[arm+"/"+pace] = dict(time=timing(group),proved=timing(verified_rows),
                work=sum(v["work"] for v in group),effort=sum(v["cost"] for v in group),
                distances=Counter(str(v["distance"]) for v in verified_rows))
    paired = defaultdict(dict)
    for v in rows.values():
        paired[v["board"],v["pace"],v["cycle"]][v["arm"]] = v
    compare(2*len(paired),len(rows))
    effects = Counter()
    for (_,pace,_),g in paired.items():
        a,b = [g[k] for k in PLAYERS]
        tag = pace+("/proved/" if b["verified"]==LABEL else "/open/")
        effects[tag+"n"] += 1
        effects[tag+"changed"] += int(a["action"]!=b["action"])
        effects[tag+"prior_us"] += a["us"]
        effects[tag+"current_us"] += b["us"]
        effects[tag+"earlier"] += int(b["us"]<a["us"])
    return result,effects


def grade(godot,book,direct,source,previous,trial,review,played,out):
    out.mkdir(exist_ok=True)
    boards,marks = cases(review)
    header = configure(book,direct,source,previous,trial,played,boards)
    blocks,samples = collect(boards,played)
    seal = dict(header=header,marks=marks,blocks=blocks)
    compare(seal,read(played/"complete.json"))
    queries = {k:{} for k in PLAYERS}
    items,rows = {},{}
    for code,(arm,pace,k,t) in samples.items():
        p = boards[k]
        target = TARGETS[pace]
        items[code] = p,t,target
        f = t["forecast"]
        key = ""
        if t["reason"]!="deadline":
            q = question(t,target,20)
            key = q["id"]
            compare(q,queries[arm].setdefault(key,q))
        flags = reactions(t)
        rows[code] = dict(note(t),arm=arm,pace=pace,board=k,cycle=code.split("/")[2].split("-")[0],
            query=key,work=f.get("resolutions",0),cost=f.get("defense_work",0),distance=f.get("defeat_in"),
            verified=f.get("verification"),score=f.get("value"),action=sha(t["played"]),after=sha(t["settled"]),
            mismatch=sum(c["expected"]!=c["actual"] for c in flags))
    with TemporaryDirectory(dir=out) as tmp:
        root = Path(tmp)
        outputs,evidence = audit(godot,root,queries,previous,trial)
        for code,(p,t,target) in items.items():
            v = rows[code]
            r = outputs[v["arm"]].get(v["query"])
            delivered(p,t,target,r)
        safety,checks = risks(godot,root,items)
        for k,r in rows.items():
            r["safety"] = safety[k]
            compare(items[k][1]["settled"]["battle"]["result"],safety[k]["winner"])
    stats,effects = summary(rows)
    print(stats,effects,flush=True)
    save(out/ARCHIVE.name,dict(session=sha(seal),cause=marks,script=digest(Path(__file__)),
        stage=header,stats=stats,paired=effects,checks=evidence,risks=checks,rows=rows))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","previous","trial","review","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    grade(*(getattr(args,k).resolve() for k in keys))

"""Check complete comparisons, proof coverage and played positions at the new limit."""
import argparse
from collections import Counter
from pathlib import Path

from dupre_match_safety import first
from check_dupre_native import compare
from dupre_combined import attest
from dupre_grants import advance, extra, name
from dupre_lab_play import replay as answer_all
from dupre_proofs import goal, verified
from dupre_strategy import LABEL, evidence
from dupre_supplement import digest, read, require, save, sha
from run_dupre_extended_depth import ARMS, ROOT, SAMPLE, collect

ARCHIVE = ROOT/"results.json"
TRIAL = Path("tools/run_dupre_extended_depth.py")


def strategy(p,r,cap):
    if r["verification"]!=LABEL or r["depth"]<7 and len(r["line"])<=7:
        return evidence(p,r)
    n = r["strategy_work"]
    length = len(r["line"])
    require(r["status"]=="completed" and not r["stop"] and not r.get("proof"),"Incomplete proof")
    require(3<=r["depth"]<cap and 3<=length<=min(cap,r["depth"]+1) and r["value"]==1_000_000-length,
            "Invalid terminal distance")
    require(0<len(r["strategy"])==r["strategy_size"]<=n<=min(65536,max(64,(r["resolutions"]-n)//4)),
            "Unbounded proof search")
    require("promotion" not in r["line"][0],"Unverified choice")
    return goal(p,p["current_turn"],True,length,limit=n),dict(status="candidate",work=n,tokens=r["strategy"])


def validate(p,r,cap):
    extra(r)
    d = r["depth"]
    compare(d,len(r["iterations"]))
    require(0<d<=cap and r["line"] and r["attempted"]<=cap,"Empty search or invalid depth")
    if r["stop"]:
        require(r["stop"]=="work" and r["attempted"] in (d,d+1) and
                r["status"] in ("last_completed","partial_comparison"),"Unknown interruption")
    else:
        compare(["completed",d],[r["status"],r["attempted"]])
        require(d==cap or r["verification"] in ("won","retained_win","reply_win",LABEL),"Search stopped early")
    horizon = []
    count = len(r["tables"][0])
    for i,it in enumerate(r["iterations"]):
        full = r["tables"][i]
        compare([count,i+1],[len(full),it["depth"]])
        exact = max((row for row in full if row["bound"]=="exact"),key=lambda row:row["value"])
        compare([exact["value"],exact["action"]],[it["score"],it["line"][0]])
        require(1<=len(it["line"])<=i+2,"Line exceeds horizon")
        if len(it["line"])>i+1:
            require(i>=2 and abs(it["score"])==1000000-len(it["line"]),"Unresolved terminal witness")
        horizon.append(dict(move=name(it["line"][0]),score=int(it["score"]),length=len(it["line"]),
                            work=it["resolutions"]))
    last = r["iterations"][-1]
    if r["status"]=="partial_comparison":
        pair = r["pair"]
        x,y = pair["prior"],pair["alternative"]
        compare(["exact","exact",d+1,None],[x["bound"],y["bound"],pair["depth"],r["value"]])
        compare([last["line"][0],r["line"]],[x["action"],[y["action"]]])
        require(y["value"]>x["value"] and x in r["tables"][d] and y in r["tables"][d],"Unverified alternative")
    else: compare([last["score"],last["line"]],[r["value"],r["line"]])
    return dict(move=name(r["line"][0]),actor=p["current_turn"],value=r["value"],
                forecast=[name(m) for m in r["line"]],depth=d,status=r["status"],stop=r["stop"],
                verification=r["verification"],work=r["resolutions"],horizons=horizon)


def validate_lines(godot,out,lines,forced):
    jobs = [dict(id=k,position=p,moves=it["line"],cost=50) for k,(p,it) in lines.items()]
    decoded = advance(godot,out,jobs)
    for item in decoded:
        k = item["id"]
        p,it = lines[k]
        compare(int(it["score"]),item["score"])
        if k in forced:
            compare(p["current_turn"],item["result"])
            require(all(t["actor"]==p["current_turn"] and not t["answers"] for t in item["turns"]),
                    "Intervening decision in a forced win")
    return dict(lines=len(jobs),commands=sum(r["work"] for r in decoded),forced=len(forced),
                inputs=sha(jobs),results=sha(decoded))


def audit(godot,out,cases,results):
    rows,starts,lines,forced,proofs,goals,answers = {},{},{},set(),{},{},{}
    for group,inputs in cases.items():
        for k,p in inputs.items():
            if group=="unsupported":
                for r in results[k].values(): compare({"status":"unsupported"},r)
                continue
            rows[k] = dict(group=group,players={})
            for arm,r in results[k].items():
                tag = k+"/"+arm
                v = validate(p,r,ARMS[arm])
                for it in r["iterations"]:
                    key = sha([p,it["line"],it["score"]])
                    lines[key] = p,it
                if r["verification"] in ("won","retained_win"): forced.add(key)
                if r["verification"]=="reply_win": proofs[tag] = p,r
                check = strategy(p,r,ARMS[arm])
                if check: goals[tag],answers[tag] = check
                action = r["line"][0]
                index = sha([p,action])
                starts[index] = dict(id=index,position=p,moves=[action],cost=50)
                rows[k]["players"][arm] = dict(v,board=index)
    projected = validate_lines(godot,out,lines,forced)
    trees = verified(godot,out/"trees",goals,answers) if goals else {}
    for k,t in trees.items():
        label,arm = k.split("/")
        attest(results[label][arm],t)
    certificates = answer_all(godot,out,proofs,{})
    facts,info,settled = first(godot,out,starts)
    for k,row in rows.items():
        for arm,item in row["players"].items(): item["risks"] = facts[item["board"]]
    save(out/"positions.json",settled)
    return rows,dict(positions=sha(settled),replay=projected,trees=len(trees),proofs=sha(trees),
                     short=certificates,safety=info)


def progress(rows,group):
    games = {k:r["players"] for k,r in rows.items() if r["group"]==group}
    data = {}
    for label in ARMS:
        moves = [v[label] for v in games.values()]
        data[label] = dict(depth=Counter(str(v["depth"]) for v in moves),
                         stops=Counter(v["stop"] or v["verification"] for v in moves),
                         work=sum(v["work"] for v in moves),
                         ten=sum(v["depth"]>=10 for v in moves),longest=max(len(v["forecast"]) for v in moves))
    pairs = [(r["current"],r["extended"]) for r in games.values()]
    data.update(tests=len(games),changed=[k for k,v in games.items() if v["current"]["board"]!=v["extended"]["board"]],
                deeper=sum(a["depth"]<b["depth"] for a,b in pairs),
                new_proof=sum(a["verification"]=="none" and b["verification"]!="none" for a,b in pairs),
                worse_safety=sum(a["risks"]["safe"]>b["risks"]["safe"] for a,b in pairs),
                worse_hp=sum(a["risks"]["hp"]>b["risks"]["hp"] for a,b in pairs))
    return data


def grade(godot,baseline,book,trial,source,out):
    require((source/"complete.json").is_file(),"Collect both searches first")
    stamp,cases,results = collect(baseline,book,trial,source)
    out.mkdir()
    rows,facts = audit(godot,out,cases,results)
    summary = {key:progress(rows,key) for key in cases if key!="unsupported"}
    return dict(study=digest(SAMPLE),trial=digest(TRIAL),verifier=digest(Path(__file__)),source=stamp,
                ownership=digest(Path("tools/dupre_match_safety.py")),
                tests=rows,summary=summary,**facts)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","baseline","book","trial","source","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = grade(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,result)
    print(result["summary"])

"""Test the opponent's freedom to grant movement from an earlier turn."""
import argparse
from copy import deepcopy
from pathlib import Path

from check_dupre_grants import studies
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation
from dupre_proofs import checked, goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import ROOT, SCRIPT
from find_dupre_plans import opposite
from run_dupre_wraith_targets import integers

POLICY = ROOT/"resist.json"
ARCHIVE = ROOT/"defenses.json"


def parents(p):
    defender = opposite(p["current_turn"])
    king, = [u for u in p["pieces"] if u["color"]==defender and u["type"]=="classic_king"]
    x,y = king["coordinate"]
    for i in range(max(x-1,0),min(x+2,8)):
        for j in range(max(y-1,0),min(y+2,8)):
            if any(a["coordinate"]==[i,j] for a in p["pieces"]): continue
            q = deepcopy(p)
            for a in q["pieces"]:
                if a["id"]==king["id"]: a["coordinate"] = [i,j]
            q.update(current_turn=defender,global_turn_number=q["global_turn_number"]-int(defender=="black"))
            yield q


def questions(row,item,limit):
    p = item["position"]
    jobs,returned = {},[]
    for a in row["actions"]:
        move = notation(a["move"])
        require(move not in jobs,"Repeated defender command")
        option, = a["options"]
        compare("",option["answer"])
        q = option["position"]
        if dict(q,last_move=p["last_move"])==p: returned.append(move)
        jobs[move] = goal(q,p["current_turn"],True,item["depth"],limit=limit)
    require(len(returned)==1,"King return missing at "+row["id"])
    return jobs,returned[0]


def classify(finder,row,item,spec):
    tests,back = questions(row,item,spec["work"])
    proofs = propose(finder,tests)
    second = {}
    for k,v in proofs.items():
        if v["status"]=="candidate": continue
        t = tests[k]
        second[k] = goal(t["position"],opposite(t["side"]),False,t["depth"],limit=spec["work"])
    if second:
        tests.update(second)
        proofs.update(propose(finder,second))
    safe = [k for k,t in tests.items() if not t["win"] and proofs[k]["status"]=="candidate"]
    commands = sum(max(1,-n) for t in proofs.values() for n in t["tokens"])
    missing = [k for k,v in proofs.items() if v["status"]!="candidate"]
    accept = bool(safe) and not missing and back not in safe and commands<=spec["max_commands"]
    return dict(returning=back,safe=safe,commands=commands,missing=missing,total=len(tests),
                eligible=accept,tests=sha(tests),answers=sha(proofs)),tests,proofs


def choose(godot,finder,out):
    out.mkdir()
    spec = read(POLICY)
    items = studies()
    earlier = {k+"/"+str(i):p for k,r in items.items() for i,p in enumerate(parents(r["position"]))}
    jobs = [dict(id=tag,position=p) for tag,p in earlier.items()]
    rows = integers(group(godot,out/"settled",jobs,resource(SCRIPT)))
    compare(list(earlier),[r["id"] for r in rows])
    summary,chosen,inputs,answers = {},{},{},{}
    for k,t in items.items():
        candidates = {}
        for row in rows:
            tag = row["id"]
            if tag.split("/")[0]!=k: continue
            info,a,b = classify(finder,row,t,spec)
            summary[tag] = info
            if info["eligible"]: candidates[tag] = (a,b)
        if candidates:
            tag = min(candidates,key=lambda key:len(summary[key]["safe"]))
            a,b = candidates[tag]
            chosen[k] = dict(position=earlier[tag],parent=tag,depth=t["depth"]+1,**summary[tag])
            inputs.update({tag+"/"+m:v for m,v in a.items()})
            answers.update({tag+"/"+m:v for m,v in b.items()})
            print(k,tag,summary[tag]["returning"],summary[tag]["safe"],summary[tag]["commands"],flush=True)
    proofs = verified(godot,out/"proofs",inputs,answers) if inputs else {}
    for k,r in chosen.items():
        details = {}
        for tag,check in proofs.items():
            if not tag.startswith(r["parent"]+"/"): continue
            move = tag.split("/")[-1]
            compare(move not in r["safe"],check["win"])
            s = check["summary"]
            if move==r["returning"]:
                root, = s["roots"]
                compare(items[k]["name"].split("/")[0],notation(root["action"]))
                require(any(n.endswith("/movement_type_grant") for n in s["answers"]),"Missing grant")
            details[move] = dict(win=check["win"],board=check["board"],latest=s["latest"],
                    leaves=s["leaves"],options=s["answers"],digest=sha(check))
        compare(r["total"],len(details))
        r.update(outcomes=details)
    data = dict(protocol=digest(POLICY),script=digest(Path(__file__)),oracle=digest(SCRIPT),
                studies=sha(items),starts=sha(earlier),replies=sha(rows),finder=checked(finder)["binary"],
                candidates=summary,selected=chosen,verified=len(proofs),proofs=sha(proofs))
    save(out/ARCHIVE.name,data)
    print(len(earlier),"origins",len(chosen),"studies",len(proofs),"proofs")


def defenses():
    info = read(ARCHIVE)
    compare([digest(POLICY),digest(Path(__file__)),digest(SCRIPT),sha(studies())],
            [info[k] for k in ("protocol","script","oracle","studies")])
    return {"resist."+k:v for k,v in info["selected"].items()}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot","finder","out"): parser.add_argument("--"+arg,type=Path,required=True)
    args = parser.parse_args()
    choose(args.godot.resolve(),args.finder.resolve(),args.out.resolve())

"""Serial seven-second development trials. Save the decisions before challenging them."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
from statistics import median

from check_dupre_native import compare, frozen
from dupre_native_coverage import (check_play, complete, early_win, notation, request, route_key)
from dupre_native_depth import PLAYER, play_request, run_search
from dupre_supplement import digest, move, read, require, save, sha
from grade_dupre_m4 import helper
from run_dupre_native_coverage import CHECKS, protocol
from run_dupre_native_generator import output
from run_dupre_native_search import decision, group
from time_dupre_native_depth import TRIALS, raw, route

M4 = Path("tools/dupre_m4_protocol.json")


def schedule(boards):
    tasks = []
    names = list(boards)
    for i,(kind,work,ms) in enumerate(TRIALS):
        for name in names[i:]+names[:i]:
            d = (i+names.index(name))%3
            for depth in [3,4,5][d:]+[3,4,5][:d]:
                tasks.append(play_request(request(f"{name}.{depth}.{kind}.{i}",boards[name],depth,work,ms)))
    return tasks


def freeze(godot,folder,batch,boards):
    checks = read(CHECKS)
    compare(checks,read(folder/"checks.json"),"verified run")
    compare(checks["protocol"],protocol(frozen()),"verified sources")
    compare({k:v["public"] for k,v in checks["inventory"].items() if "rejection" not in v},
            {k:sha(p) for k,p in boards.items()},"public roots")
    compare({r["id"]:sha(r) for r in read(folder/"proofs/grade.out")},
            {k:v["digest"] for k,v in checks["proofs"].items()},"tactical tests")
    builds = read(folder/"builds.json")
    ext = builds["extension"]
    require(digest(folder/"checks")==builds["checks"]["binary"] and
            digest(folder/"ext/libdupre_search.dylib")==ext["library"] and
            output(godot,"--version")==ext["godot"],"Different player")
    files = [Path(__file__).resolve().relative_to(Path.cwd()), M4,Path("tools/grade_dupre_m4.py"),
             Path("tools/dupre_m4_branch.gd"),Path("tools/dupre_exam_challenges.gd")]
    return dict(sources={str(p):digest(p) for p in files},checks=digest(CHECKS),build=ext,
                extension=digest(folder/"ext/search.gdextension"),batch=sha(batch),trials=list(map(list,TRIALS)),
                budget="Outer CPU time through playable thought. Three serial seven-second trials per depth.",
                objective="Use the verified finite tactical sets. Grade M4 challenges separately after play.",
                head=output("git","rev-parse","HEAD"))


def summarize(folder,boards,batch,rows):
    goals = {r["id"]:{route_key(x["action"]) for x in r["rows"] if x["proofs"]==[True]}
             for r in read(folder/"proofs/grade.out")}
    tasks = {(t["id"].split(".")[0],t["depth"],t["work"]) for t in batch}
    keys = sorted(tasks)
    ref = run_search(folder/"checks",[request(k,boards[k],d,w) for k,d,w in keys])
    expected = dict(zip(keys,ref))
    trials = defaultdict(list)
    require(len(rows)==len(batch),"Missing result")
    for t,r in zip(batch,rows):
        name,depth,kind,_ = t["id"].split(".")
        check_play(t,r,expected[name,int(depth),t["work"]])
        trials[name,depth,kind].append(r)
    report = {}
    for name in boards:
        report[name] = {}
        for depth in ("3","4","5"):
            d = int(depth)
            work,clock,full = [trials[name,depth,k] for k in ("work","seven","full")]
            require((len(work),len(clock),len(full))==(2,3,1),"Missing repeats")
            compare(decision(work[0]),decision(work[1]),"deterministic work")
            cap = work[0]["search"]
            ref = full[0]["search"]
            def grade(row):
                return route_key(route(row["played"])) in goals[name]
            report[name][depth] = dict(line=[notation(a) for a in raw(ref)["line"]],score=ref["value"],
                resolutions=ref["resolutions"],cap_depth=cap["depth"],cap_status=cap["status"],
                cap_pass=grade(work[0]),moves=[move(r["played"]) for r in clock],
                times_us=[r["elapsed_us"] for r in clock],passes=sum(map(grade,clock)),
                completed=sum(complete(r["search"],d) and r["elapsed_us"]<=7000000 for r in clock),
                wins=sum(early_win(r["search"]) and r["elapsed_us"]<=7000000 for r in clock),
                stops=[r["search"]["stop"] for r in clock],
                overruns=sum(r["elapsed_us"]>7000000 for r in clock))
    return report


def challenge(godot,folder,out,boards,rows):
    # Diagnostic only. Some v2 positions are unsupported. A fresh answer
    # cannot be substituted for the line predicted by the first search.
    spec = read(M4)
    report = dict(missing=[n for n in spec["panel"] if n not in boards],answers={})
    follow = []
    context = {}
    def branch(name,actions,**kwargs):
        save(out/"branch.json",dict(prefix=actions,**kwargs))
        return helper(godot,out,"dupre_m4_branch.gd","BRANCH ",out/(name+".json"),out/"branch.json")

    for name in ("cannon158","promotion","cannon34"):
        save(out/(name+".json"),dict(position=boards[name]))
        for d in (3,4,5):
            tag = f"{name}.{d}"
            tests = [r for r in rows if r["id"].startswith(tag+".seven.")]
            lines = [raw(r["search"])["line"] for r in tests]
            require(len(tests)==3 and all(complete(r["search"],d) and r["elapsed_us"]<=7000000
                    for r in tests) and lines[0]==lines[1]==lines[2],"Review changed clock decisions")
            line = lines[0]
            if name=="cannon34":
                require(not any(a["kind"] for a in line[::2]),"Grade the new Cannon shot explicitly")
                report["answers"][tag] = dict(shot=False)
                continue
            prefix = line[:1]
            if name=="promotion":
                save(out/"selected.json",prefix)
                result, = helper(godot,out,"dupre_exam_challenges.gd","CHALLENGE ",
                                 out/"promotion.json",out/"selected.json","race_control")
                require(result["first_promotion_or_king_result"]==1,"Unproven promotion")
            b = branch(name,prefix,challenge="Qb8" if name=="cannon158" else "f2")
            require(b["challenge"] and b["position"]["current_turn"]==boards[name]["current_turn"],
                    "No resisting line")
            follow.append(play_request(request(tag,b["position"],d,ms=7000)))
            prev = raw(tests[0]["search"])["iterations"][-2]["line"]
            context[tag] = (prefix+[b["challenge"]],line,prev)
    replies = group(godot,out/"answers",follow,PLAYER,"play")
    for t,r in zip(follow,replies):
        tag = r["id"]
        name = tag.split(".")[0]
        prefix,line,prev = context[tag]
        require(r["search"]["execution_matches"] and complete(r["search"],t["depth"])
                and r["elapsed_us"]<=7000000,"Incomplete fresh decision")
        answer = route(r["played"])
        post = branch(name,prefix+[answer],immediate=True)
        holding = post["immediate"]["status"]=="holds"
        if name=="promotion":
            fact = post["facts"][-1]
            holding = (holding and fact["type_before"]=="pawn" and fact["type_at_target"]=="queen"
                       and answer.get("promotion")=="queen")
        report["answers"][tag] = dict(challenge=move(prefix[-1]),answer=notation(answer),
            predicted=route_key(prefix[-1])==route_key(line[1]),holds=holding,elapsed_us=r["elapsed_us"],
            previous=[notation(a) for a in prev])
    return report


def measure(godot,folder,out):
    out.mkdir(parents=True)
    boards = read(folder/"boards.json")
    batch = schedule(boards)
    locked = freeze(godot,folder,batch,boards)
    save(out/"protocol.json",locked)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(folder/"ext/search.gdextension")
    rows = group(godot,out/"play",batch,PLAYER,"play")
    save(out/"commit.json",dict(batch=sha(batch),results=sha(rows)))
    cases = summarize(folder,boards,batch,rows)
    m4 = challenge(godot,folder,out,boards,rows)
    compare(locked,freeze(godot,folder,batch,boards),"changed during timing")
    evidence = dict(protocol=locked,results=sha(rows),cases=cases,m4=m4)
    (out/"timing.json").write_text(json.dumps(evidence,indent=2)+"\n")
    for name,v in cases.items():
        s = v["5"]
        print(name,s["completed"],"five-ply completions,",s["wins"],"early wins,",
              median(s["times_us"])/1000,"ms",s["line"])


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--verified",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args = ap.parse_args()
    measure(args.godot,args.verified.resolve(),args.out.resolve())

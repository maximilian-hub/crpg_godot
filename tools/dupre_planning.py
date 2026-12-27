"""Independent M4 v2 objectives and fresh challenge positions, after sealing."""
import json
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import notation
from dupre_supplement import read, save, digest, require, sha
from grade_dupre_m4 import helper
from run_dupre_depth_exam import engine, source
from run_dupre_wraith_targets import integers
from time_dupre_planning import (PANEL, PACE, ROOT, SEAL, SPEC, arguments, inspect, labs, original,
                                 play, read_games, tasks)

MOTIFS = ("cannon158","cannon34","promotion")
TESTS = ("quarterly100","promotion","cannon34")
ORACLES = ("grade_dupre_m4.py","dupre_m4_branch.gd","dupre_exam_challenges.gd","dupre_previous_defense_audit.gd",
           "dupre_last_defense_audit.gd","benchmark_dupre_fixture.gd")
RESPONSES = "responses.json"


def sources():
    return {p.name:digest(p) for p in (Path(__file__),*(Path("tools")/k for k in ORACLES))}


def route(m):
    # The original referee promotes to a queen. Never label an underpromotion
    # as a queen. The separate engine/lines.gd replay handles every selection.
    require(m.get("promotion","queen")=="queen","Need a referee with this promotion choice")
    return {k:m[k] for k in ("from","target","piece_id","kind","path")}


def roots(rows,name):
    inputs = {}
    for games in rows.values():
        f = games[name]["forecast"]
        for line in [f["line"]]+[it["line"] for it in f["iterations"]]:
            m = route(line[0])
            inputs[sha(m)] = m
    return inputs


def audit(godot,out,rows):
    result = {}
    for k in PANEL:
        moves = roots(rows,k)
        dst = out/(k+".choices.json")
        save(dst,list(moves.values()))
        fixture = out/"original"/(k+".json")
        def indexed(results,field=None):
            data = {sha(route(row[field] if field else row)):row for row in results}
            compare([len(moves),set(moves)],[len(results),set(data)],k)
            return data
        direct = engine(godot,out,fixture,"audit","--reply-facts=on","--audit-choices="+str(dst))["audit"]
        require(not any(r["unsettled"] for r in direct),"Unknown immediate safety")
        objectives = {}
        if k in TESTS:
            data = helper(godot,out,"dupre_exam_challenges.gd","CHALLENGE ",fixture,dst,
                          "race_control" if k=="promotion" else k)
            objectives = indexed(data,"action")
        if k=="cannon158":
            fx = read(fixture)
            case, = [c for c in read(out/"original/frozen.json")["cases"] if c["id"]==k]
            fx["study"] = source(case,archive_dir=None)["grader"]
            path = out/"study.json"
            save(path,fx)
            for key,m in moves.items():
                check = engine(godot,out,path,"previous-defense","--challenge="+json.dumps(m),"--all-answers=on")
                require(check["status"] in ("refuted","holds all setups"),"Inconclusive reply")
                compare(m,route(check["roots"][0]["action"]))
                objectives[key] = check
        result[k] = dict(direct=indexed(direct),objectives=objectives)
        print("Checked",k,len(moves),"roots",flush=True)
    return result


def branch(godot,out,k,prefix,**options):
    payload = dict(prefix=list(map(route,prefix)),**options)
    stage = out/"branches"
    stage.mkdir(exist_ok=True)
    tag = k+"."+sha([sources(),payload])
    req = stage/(tag+".json")
    dest = stage/(tag+".out")
    if not dest.exists():
        save(req,payload)
        result = integers(helper(godot,out,"dupre_m4_branch.gd","BRANCH ",out/"original"/(k+".json"),req))
        save(dest,result)
    return read(dest)


def shot(facts):
    return next((i for i,f in enumerate(facts) if i%2==0 and any(
        t["type"] in ("queen","rook") or t["type"].endswith("_king") for t in f["shot_targets"])),None)


def idea(godot,out,k,line):
    if k=="cannon158":
        return len(line)>=3 and branch(godot,out,k,line[:3],immediate=True)["immediate"]["status"]=="holds"
    facts = branch(godot,out,k,line)["facts"]
    if k=="promotion":
        return any(f["type_before"]=="pawn" and f["type_at_target"]=="queen" for f in facts[::2])
    compare("cannon34",k)
    return shot(facts) is not None and len(line)>=3


def challenge(godot,out,k,r,findings):
    f = r["forecast"]
    line = f["line"]
    key = sha(route(line[0]))
    if k=="cannon34":
        index = shot(branch(godot,out,k,line)["facts"])
        if index is None or len(line)<3: return
        prefix = line[:index+1]
        options = dict(challenge="evade",anchor=line[index]["target"])
    else:
        if findings["direct"][key]["loss"]: return
        objective = findings["objectives"][key]
        if k=="cannon158" and objective["status"]!="holds all setups": return
        if k=="promotion" and objective["first_promotion_or_king_result"]!=1: return
        prefix = line[:1]
        options = dict(challenge="Qb8" if k=="cannon158" else "f2")
    b = branch(godot,out,k,prefix,**options)
    if not b.get("challenge") or b["position"]["battle"]["over"]: return
    compare(r["played"]["color"],b["position"]["current_turn"])
    return dict(prefix=prefix,reply=b["challenge"],position=b["position"])


def plans(godot,out,rows,findings):
    result = {}
    for tag,games in rows.items():
        result[tag] = {}
        for k in MOTIFS:
            b = challenge(godot,out,k,games[k],findings[k])
            if b: result[tag][k] = b
    return result


def resist(out,package,cases,*,run=None):
    stamp = dict(original=digest(out/SEAL),sources=sources(),oracle=digest(out/"objectives.json"),responses={})
    results = {}
    for (cap,batch),branches in cases.items():
        folder = out/str(cap)
        build = inspect(folder,cap,package)
        name = batch+".follow"
        # No path, variation or recorded move enters the new controller.
        jobs = tasks({k:b["position"] for k,b in branches.items()},build)
        if run and jobs: play(run,folder,name,PACE,jobs)
        rows = read_games(folder,name,PACE,jobs) if jobs else []
        results[cap,batch] = dict(zip(branches,rows))
        stamp["responses"][str(cap)+"/"+batch] = dict(branches=sha(branches),inputs=sha(jobs),games=sha(rows))
    if run: save(out/RESPONSES,stamp)
    compare(read(out/RESPONSES),stamp)
    return results


def collect(godot,engine_dir,package,out):
    labs(godot,engine_dir,package)
    rows = original(out,package)
    require(not (out/RESPONSES).exists(),"Use the original follow-ups")
    findings = audit(godot,out,rows)
    save(out/"objectives.json",findings)
    cases = plans(godot,out,rows,findings)
    resist(out,package,cases,run=godot)
    print("Sealed responses",digest(out/RESPONSES))


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    collect(*(getattr(args,k).resolve() for k in ("godot","engine","package","out")))

"""Independent resistance tests for capped Dupré. Keep decision and challenge budgets apart."""
import argparse
from collections import defaultdict
from pathlib import Path

from check_dupre_native import compare
from check_dupre_slime_planning import CHALLENGES
from dupre_deeper_timed import (PACKED, ROOT, UNSUPPORTED, load,
                                 order, prior, run_batch, schedule, turns)
from dupre_native_coverage import notation, objective, request, route_key
from dupre_native_depth import PROOF, play_request, run_search
from dupre_native_quarterly import Q
from dupre_supplement import digest, read, require, save, sha
from grade_dupre_m4 import helper
from run_dupre_challenger import stable
from run_dupre_deeper_timed import (M4, immediate, original, record, reference, replay, route, seal, verify)
from run_dupre_native_search import group
from run_dupre_wraith_targets import integers

EXTENSION = ROOT/"extension.json"
EVIDENCE = ROOT/"resistance.json"


def panel(data):
    """Every distinct choice, including the last-resort player, stays visible."""
    roots = defaultdict(dict)
    changes = {}
    for (batch,d),items in data.items():
        for task,row in items:
            k = task["id"]
            if k not in PACKED: continue
            key = sha([row["played"],row["settled"]])
            entry = roots[k].setdefault(key,dict(row=row,from_caps=[]))
            entry["from_caps"].append([batch,d,row["actual"]])
    for k,variants in roots.items():
        if len(variants)>1:
            for index,v in enumerate(variants.values()): changes[k+"."+str(index)] = v
    compare(sorted(PACKED),sorted(roots))
    for k in CHALLENGES: compare(1,len(roots[k]))
    return changes,{k:next(iter(roots[k].values()))["row"] for k in CHALLENGES}


def materialize(godot,folder,first):
    folder.mkdir()
    branches = {}
    for k,row in first.items():
        save(folder/(k+".json"),dict(position=row["settled"]))
        save(folder/"challenge.json",dict(prefix=[],challenge=CHALLENGES[k]))
        branch = helper(godot,folder,"dupre_m4_branch.gd","BRANCH ",folder/(k+".json"),folder/"challenge.json")
        require(branch["challenge"] and branch["position"]["current_turn"]==row["played"]["color"],
                "Missing legal test reply")
        branches[k] = branch
    save(folder/"starts.json",branches)
    return branches


def followups(changes,branches):
    for batch,d in schedule():
        yield "test-"+batch,d,[play_request(request(k,branches[k]["position"],d,ms=7000))
                                 for k in order(tuple(CHALLENGES),batch)]
    # The same ceiling for both sides in every changed decision. Reverse the
    # order of variants every other board so that neither side always goes first.
    cases = list(dict.fromkeys(k.split(".")[0] for k in changes))
    keys = []
    for i,k in enumerate(cases):
        group_keys = [key for key in changes if key.startswith(k+".")]
        keys.extend(group_keys[::-1] if i%2 else group_keys)
    for part in range(0,len(keys),10):
        yield "changed-"+str(part//10),7,[
            dict(play_request(request(k,changes[k]["row"]["settled"],7,ms=7000)),respond=True)
            for k in keys[part:part+10]]


def setup(godot,proof,out):
    initial = original(out,load(proof))
    seal(out,initial)
    changes,first = panel(initial)
    print("Distinct children to challenge",[(k,notation(route(r["row"]))) for k,r in changes.items()],flush=True)
    folder = out/"resistance"
    branches = materialize(godot,folder,first)
    save(folder/"manifest.json",dict(original=digest(out/"original.json"),protocol=digest(EXTENSION),
             rules=digest(M4),starts=sha(branches),changes=sha(changes)))
    return changes,branches


def play(godot,out,changes,branches):
    builds = read(out/"builds.json")
    for name,d,tasks in followups(changes,branches):
        folder = out/str(d)
        compare(builds[str(d)]["library"],digest(folder/prior.LIB))
        compare(builds[str(d)]["ticket"],digest(folder/"ordered/ticket.gd"))
        run_batch(godot,folder,name,tasks)


def lookup(out,changes):
    folder = out/"resistance"
    branches = read(folder/"starts.json")
    compare(read(folder/"manifest.json"),dict(original=digest(out/"original.json"),protocol=digest(EXTENSION),
             rules=digest(M4),starts=sha(branches),changes=sha(changes)))
    data = {}
    for name,d,tasks in followups(changes,branches):
        batch = out/str(d)/name
        compare(tasks,read(batch/"in.json"))
        rows = integers(read(batch/"out.json"))
        compare([t["id"] for t in tasks],[r["id"] for r in rows])
        data[name,d] = list(zip(tasks,rows))
    return branches,data


def m4(godot,folder,first,boards):
    rules = read(M4)
    compare([2,7000,3],[rules[k] for k in ("version","ms","repeats")])
    compare(["win44"],[k for k in rules["panel"] if k in UNSUPPORTED])
    targets = [objective(k,boards[k]) for k in rules["panel"] if k not in (*UNSUPPORTED,"wraith42")]
    for job in targets:
        if job["id"]=="quarterly100": job["horizons"] = [5]
    proof = read(Q/"checks.json")["proof"]
    goals = {}
    for r in group(godot,folder/"survival",targets,PROOF):
        compare(proof["roots"][r["id"]],sha(r))
        goals[r["id"]] = [t["action"] for t in r["rows"] if t["proofs"]==[True]]
    impact = [r["action"] for r in proof["impact"] if r["survive_to_impact"]==1]
    compare(list(map(route_key,impact)),list(map(route_key,goals["quarterly100"])))
    save(folder/"promotion.json",dict(position=boards["promotion"]))
    save(folder/"promote.json",[route(first["promotion"])])
    fact, = helper(godot,folder,"dupre_exam_challenges.gd","CHALLENGE ",
                   folder/"promotion.json",folder/"promote.json","race_control")
    compare(1,fact["first_promotion_or_king_result"])
    return goals


def resistance(godot,proof,folder,changes):
    """Match opposing horizons and maximize for the actor who really has the turn."""
    results = {}
    forecasts = {}
    for k,variant in changes.items():
        origin = variant["row"]
        require(not origin["played"]["winner"],"Unexpected terminal start")
        other = origin["settled"]["current_turn"]
        compare(True,other!=origin["played"]["color"])
        # The native evaluator has a stable root perspective. The timed live
        # sample and this settled copy have identical deterministic transitions.
        t = request(k,origin["settled"],6)
        r, = run_search(proof/"seven/checks",[t])
        require(r["status"]=="completed" and not r["assumptions"]["samples"],k)
        result = dict(move=notation(route(origin)),choices=origin["played"]["choices"],
                      from_caps=variant["from_caps"],settled=sha(origin["settled"]),opponent=other,
                      checks=sha(r),work=r["resolutions"],verification=r["verification"],table={})
        for it in r["iterations"][3:]:
            key = k+"/"+str(it["depth"])
            forecasts[key] = (key,t["position"],it,50)
            result["table"][str(it["depth"])] = dict(line=[notation(a) for a in it["line"]],
                                                      value=int(it["score"]))
        results[k] = result
        print("Child",k,result["move"],[v["value"] for v in result["table"].values()],flush=True)
    return dict(children=results,forecasts=replay(godot,folder,list(forecasts.values())))


def grade(godot,proof,out,baseline):
    boards = load(proof)
    source = original(out,boards)
    compare(baseline["originals"],seal(out,source))
    changes,first = panel(source)
    branches,data = lookup(out,changes)
    folder = out/"resistance"
    checks,forecasts,samples = {},{},{}
    refs = reference(proof,out,data)
    goals = m4(godot,folder,first,boards)
    reviews = {}
    for (batch,d),items in source.items():
        result = {}
        for task,r in items:
            k = task["id"]
            if k not in goals: continue
            move = route(r)
            line = r["forecast"].get("line",[])
            entry = dict(move=notation(move),objective=route_key(move) in set(map(route_key,goals[k])),
                         line=[notation(a) for a in line],player=r["actual"])
            if k in branches:
                reply = branches[k]["challenge"]
                entry["predicted"] = len(line)>1 and route_key(line[1])==route_key(reply)
                entry["challenge"] = notation(reply)
            if k=="cannon34":
                entry["friendly_special"] = [i for i,m in enumerate(line) if i%2==0 and m["kind"]]
            result[k] = entry
        reviews[batch+"/"+str(d)] = result
    for (name,d),items in data.items():
        for task,r in items:
            k = task["id"]
            key = name+"/"+str(d)+"/"+k
            board = task["position"]
            samples[key] = []
            for i,row in enumerate(turns(r)):
                verify(stable(row),board,d,refs)
                for it in row["forecast"].get("iterations",[]):
                    label = sha([row["public"],it["line"],it["score"]])
                    forecasts[label] = (label,row["public"],it,50)
                item = record(row)
                board = row["settled"]
                h = sha([item["actor"],board])
                checks[h] = dict(id=h,position=board,actor=item["actor"])
                item.update(immediate=h,choices=row["played"]["choices"],partial=row["forecast"].get("pair"))
                samples[key].append(item)
                if k=="promotion":
                    require(route(row).get("promotion")=="queen","Missed promotion")
                    require(any(p["id"]==route(row)["piece_id"] and p["type"]=="queen" for p in board["pieces"])
                            or any(p["coordinate"]==route(row)["target"] and p["type"]=="queen"
                                   and p["color"]==item["actor"] for p in board["pieces"]),"Missing promoted queen")
    record_paths = [EXTENSION,Path("tools/run_dupre_deeper_timed.py"),Path("tools/check_dupre_deeper_play.py"),Q/"checks.json",M4,
                    Path("tools/dupre_m4_branch.gd"),Path("tools/dupre_exam_challenges.gd")]
    summary = dict(sources={str(k):digest(k) for k in record_paths},original=sha(baseline["originals"]),
                   proof=sha(goals),m4=reviews,actual=samples,standalone=sha(refs),
                   immediate=immediate(godot,folder,checks),forecasts=replay(godot,folder,list(forecasts.values())))
    notes = folder/"opposition"
    notes.mkdir()
    summary.update(resistance=resistance(godot,proof,notes,changes))
    save(out/"resistance.json",summary)
    return summary


def finish_partial(godot,proof,out,data):
    """Diagnostic after seeing a clock switch. Finish the *same* iteration
    outside the clock. This cannot change the recorded move or its depth."""
    folder = out/"partial"
    folder.mkdir()
    candidates = {}
    for (batch,d),items in data.items():
        for _,game in items:
            for r in turns(game):
                f = r["forecast"]
                if not f.get("pair"): continue
                key = sha([r["public"],f["pair"]["depth"]])
                entry = candidates.setdefault(key,dict(position=r["public"],examples=[]))
                entry["examples"].append((batch,d,r))
    decisions,forecasts = {},[]
    for key,entry in candidates.items():
        old = entry["examples"][0][-1]["forecast"]
        depth = old["pair"]["depth"]
        task = request(key,entry["position"],depth,45_000_000)
        final, = run_search(proof/"seven/checks",[task])
        require(final["status"]=="completed" and final["depth"]==depth,"Unfinished diagnostic")
        for batch,cap,r in entry["examples"]:
            f = r["forecast"]
            compare(f["iterations"][-1]["score"],int(final["iterations"][depth-2]["score"]))
            for side in ("prior","alternative"):
                require(f["pair"][side] in integers(final["root_rows"]), "Lost exact comparison")
        forecasts.append((key,entry["position"],final["iterations"][-1],50))
        decisions[key] = dict(cases=[[b,d,r["id"]] for b,d,r in entry["examples"]],work=final["resolutions"],
                              line=[notation(a) for a in final["line"]],depth=depth,value=int(final["value"]),
                              first=notation(old["pair"]["prior"]["action"]),
                              alternative=notation(old["pair"]["alternative"]["action"]),checks=sha(final))
    return dict(answers=decisions,replay=replay(godot,folder,forecasts) if forecasts else {})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","trial"):
        parser.add_argument("--"+key,required=True,type=Path)
    args = parser.parse_args()
    godot,proof,out = (p.resolve() for p in (args.godot,args.proof,args.trial))
    base = read(out/"trials.json")
    changed,starts = setup(godot,proof,out)
    play(godot,out,changed,starts)
    grade(godot,proof,out,base)
    save(out/"partial.json",finish_partial(godot,proof,out,original(out,load(proof))))
    print("Verified the new challenges.",out/"resistance.json")

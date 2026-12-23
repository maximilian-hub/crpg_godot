"""Verify public Quarterly play against the game rules and the previous native control."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path

from check_dupre_native import compare, frozen
from dupre_native_coverage import (check_play, complete, early_win, notation, request, route_key)
from dupre_native_depth import (ORACLE, PROOF, canonical, check_counters, compare_bounds, native_checks,
                                play_request, run_search)
from dupre_native_exchange import EX, impacts
from dupre_native_quarterly import (Q, BRANCHES, JUDGMENT, GRANTS, PLAYER, FAMILY, build, cases, check_grant,
                                    reference_inputs)
from dupre_supplement import digest, move, read, require, save, sha
from grade_dupre_m4 import helper
from run_dupre_challenger import stable
from run_dupre_native_coverage import CHECKS, classify
from run_dupre_native_depth import REPORT
from run_dupre_native_generator import inspect
from run_dupre_native_search import group, judgment_counts
from run_dupre_native_settlement import ORACLE as SETTLE, compare_samples, native, samples

ARCHIVE = Q/"checks.json"
FILES = [Path("tools/run_dupre_native_quarterly.py"),Path("tools/dupre_native_quarterly.py"),
         Q/"quarterly.patch",EX/"impact.patch",EX/"checks.json",CHECKS,REPORT,
         Path("tools/dupre_native_exchange.py"),Path("tools/dupre_exam_challenges.gd"),
         Path("tools/grade_dupre_m4.py"),Path("scripts/core/pure/quarterly_initiative_core_rules.gd"),
         Path("scripts/ai/quarterly_initiative_ai_policy.gd"),
         *[Path(script[6:]) for script in (BRANCHES,JUDGMENT,GRANTS,PLAYER)]]


def protocol(roots,extras):
    return dict(sources={str(p):digest(p) for p in FILES},inventory=sha(roots+extras),
                boards=sha(cases(roots)),book=False,work=840,depth=[3,4,5],seed=90210)


def regress(godot,out,roots,extras):
    prior = read(CHECKS)
    summary,accepted = classify(out,roots+extras)
    for k,r in prior["inventory"].items():
        actual = dict(summary[k])
        actual.pop("rejection",None)
        compare({key:v for key,v in r.items() if key!="rejection"},actual,k)
    new = {r["id"] for r in accepted if r in roots}
    old = {k for k,v in prior["inventory"].items() if "rejection" not in v}
    require(new==old|set(FAMILY) and len(accepted)==29,"Changed coverage")
    save(out/"boards.json",{r["id"]:r["position"] for r in roots if r["id"] in new})
    compare(read(REPORT)["checks"],native_checks(out/"checks",frozen())[1],"legacy")
    pilots = [request(r["id"],r["position"]) for r in roots+extras]
    results = run_search(out/"checks",pilots)
    compare(prior["search"]["full"],sha([dict(status="unsupported") if t["id"] in FAMILY else r
                                         for t,r in zip(pilots,results)]),"unchanged coverage searches")
    accepted_ids = {r["id"] for r in accepted}
    for t,r in zip(pilots,results):
        if t["id"] in accepted_ids:
            require(complete(r,5) or early_win(r),"Rejected descendant "+t["id"])
            if complete(r,5): check_counters(r,True)
        else:
            compare(dict(status="unsupported"),r,t["id"])
    shots = group(godot,out/"impact",impacts(),SETTLE)
    compare(read(EX/"checks.json")["rules"]["impacts"],compare_samples(out/"replay","impact",shots))
    return dict(accepted=sorted(new),excluded={k:summary[k]["rejection"] for k in summary if k not in accepted_ids},
                preserved=len(accepted)-len(FAMILY),outputs=sha(results))


def rules(godot,out,items):
    rows = group(godot,out/"branches",items,BRANCHES)
    probes = samples(rows)
    steps = compare_samples(out/"replay","quarterly",rows)
    states = [s["state"] for s in probes]
    commands = [[r["command"]["action"] for r in p["steps"]] if p["ply"]!=-1 else [] for p in probes]
    _,sizes = inspect(out/"generator",states,commands)
    judges = [dict(id=str(i),state=s) for i,s in enumerate(states)]
    expected = group(godot,out/"judgment",judges,JUDGMENT)
    compare(expected,native(out/"checks","judgment",judges),"judgment")
    duplicates = 0
    events = Counter()
    for p in probes:
        seen = {}
        for r in p["steps"]:
            if "action" not in r["command"]: continue
            key = route_key(r["command"]["action"])
            events.update(e["kind"] for e in r["events"])
            if key in seen:
                compare(seen[key],r,"duplicate must produce identical events, state and choices")
                duplicates += 1
            else: seen[key] = r
    require(duplicates and events["arc_mortar_impact"] and steps["rejections"],"Missing controls")
    # Answering a grant with a queen is a valid piece type but an invalid
    # selection. Check both colors again from a serialized pending state.
    invalid = []
    for s in states:
        if not s["choice"]: continue
        invalid.append(dict(state=s,commands=[dict(option="queen"),dict(option=[3,3])]))
    for answers in native(out/"replay","samples",invalid):
        require(len(answers)==2 and all(a["status"]=="rejected" and a["unchanged"] and not a["events"]
                                         for a in answers),"Accepted invalid selection")
    return dict(steps=steps,sizes=sizes,judgment=judgment_counts(expected),events=dict(events),
                duplicates=duplicates,rejected=2*len(invalid))


def searches(godot,out,items):
    bounded = [request(r["id"],r["position"],5,840) for r in items]
    full = [dict(t,work=-1) for t in bounded if t["id"] in FAMILY]
    checks = bounded+full
    native_rows = run_search(out/"checks",checks)
    compare(native_rows,run_search(out/"sanitized",checks),"sanitizers")
    refs = group(godot,out/"search",checks,ORACLE)
    compare([stable(r["search"]) for r in refs],[canonical(r) for r in native_rows],"all iterations")
    opened = run_search(out/"checks",[dict(t,exact=True) for t in full])
    details = {}
    for t,r,exact in zip(full,native_rows[len(bounded):],opened):
        details[t["id"]] = dict(ties=compare_bounds(r,exact),work=r["resolutions"],
            choices=r["assumptions"]["choices"],exact=sha(exact),
            moves=[dict(line=[notation(a) for a in it["line"]],score=it["score"]) for it in r["iterations"]])
    # On a free round the grant is searched first. Stop between primary
    # and option, then immediately after the answer. Neither adds a ply.
    cuts = [dict(t,work=w) for t in full[:2] for w in (1,2)]
    limited = run_search(out/"checks",cuts)
    truth = group(godot,out/"cuts",cuts,ORACLE)
    compare([stable(r["search"]) for r in truth],[canonical(r) for r in limited],"partial grant")
    for t,s in zip(cuts,limited):
        require(s["depth"]==0 and s["stop"]=="work" and s["resolutions"]==t["work"] and
                s["value"] is None and s["policy_choices"]==t["work"]-1,"Bad grant charge")
    bad = []
    for i,p in ((0,["queen"]),(0,["pawn","pawn"]),(2,["knight"])):
        t = deepcopy(full[0])
        t["position"]["pieces"][i]["granted_movement_types"] = p
        bad.append(t)
    compare([{"status":"unsupported"}]*len(bad),run_search(out/"checks",bad),"bad grants")
    return dict(boards=details,oracles=len(checks),outputs=sha(native_rows),cuts=sha(limited),rejected=len(bad))


def proof_checks(godot,out,boards):
    from dupre_native_coverage import objective
    batch = [objective(k,p) for k,p in boards.items()]
    for item in batch:
        if item["id"] in FAMILY[:2]: item["win"] = True
        if item["id"]=="quarterly100": item["horizons"] = [5]
    rows = group(godot,out/"proofs",batch,PROOF)
    previous = read(CHECKS)["proofs"]
    compare({k:v["digest"] for k,v in previous.items()},{r["id"]:sha(r) for r in rows if r["id"] in previous})
    winners = {r["id"]:[x["move"] for x in r["rows"] if x["proofs"]==[True]] for r in rows}
    grants = group(godot,out/"grants",[t for t in batch if t["id"] in FAMILY[:2]],GRANTS)
    for r in grants:
        compare(winners[r["id"]],[x["move"] for x in r["rows"] if x["wins"]])
    target, = [t for t in batch if t["id"]=="quarterly100"]
    loss, = group(godot,out/"loss",[dict(target,horizons=[4,5,6])],PROOF)
    require(len(loss["rows"])==5 and all(not r["proofs"][2] for r in loss["rows"]),"Review new defense")
    compare(winners["quarterly100"],[r["move"] for r in loss["rows"] if r["proofs"][1]])
    save(out/"problem.json",target)
    save(out/"moves.json",[r["action"] for r in loss["rows"]])
    impact = helper(godot,out,"dupre_exam_challenges.gd","CHALLENGE ",out/"problem.json",
                    out/"moves.json","quarterly100")
    require(len(impact)==5 and all(r["survive_to_impact"] in (-1,1) for r in impact),"Incomplete impact proof")
    survives = [move(r["action"]) for r in impact if r["survive_to_impact"]==1]
    compare(survives,winners["quarterly100"])
    return dict(roots={r["id"]:sha(r) for r in rows},grants=grants,impact=impact,loss=loss)


def cpu(godot,out,items,extras):
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(out/"ext/search.gdextension")
    boards = read(out/"boards.json")
    boards.update({t["id"]:t["position"] for t in extras})
    batch = [play_request(request(k+"."+str(d),p,d)) for k,p in boards.items() for d in (3,4,5)]
    batch.extend(play_request(request("quarterly_"+r["id"]+".3",r["position"],3)) for r in items if r["id"] not in FAMILY)
    require(len({t["id"] for t in batch})==len(batch),"Overlapping CPU cases")
    rows = group(godot,out/"cpu",batch,PLAYER,"play")
    tests = []
    for t,r in zip(batch,rows):
        p = r["public"]
        # Authored controls have private streams. Nothing else may change.
        if t["id"].split(".")[0] in boards: compare(t["position"],p)
        else:
            compare(dict(t["position"],random_states=p["random_states"]),p,t["id"])
        tests.append(request(t["id"],p,t["depth"]))
    answers = run_search(out/"checks",tests)
    grants = Counter()
    for t,r,s in zip(tests,rows,answers):
        check_play(t,r,s)
        name = t["id"].split(".")[0]
        if name in FAMILY[:2]: check_grant(r)
        if name.startswith("quarterly_duplicate_"):
            a = r["played"]
            require(early_win(s) and len([x for x in s["tables"][0]
                    if route_key(x["action"])==route_key(a)])==2,"Lost duplicate winning route")
        for c in r["played"]["choices"]:
            if c["kind"]=="movement_type_grant":
                require(c["owner"]==r["played"]["color"],"Wrong caller")
                grants[c["owner"]+"/"+c["option"]] += 1
    return dict(played=len(rows),retained=sum("follow" in r for r in rows),grants=dict(grants),
                digest=sha(stable(rows)))


def verify(godot,previous,out):
    out.mkdir(parents=True)
    roots,extras = reference_inputs(previous)
    items = cases(roots)
    locked = protocol(roots,extras)
    save(out/"protocol.json",locked)
    build(godot,out)
    prior = regress(godot,out,roots,extras)
    print("Packed boards",len(prior["accepted"]),flush=True)
    transitions = rules(godot,out,items)
    print("Transitions",transitions["steps"]["transitions"],flush=True)
    scores = searches(godot,out,items)
    print("Godot searches",scores["oracles"],flush=True)
    played = cpu(godot,out,items,extras)
    print("CPU decisions",played["played"],flush=True)
    proofs = proof_checks(godot,out,read(out/"boards.json"))
    compare(locked,protocol(*reference_inputs(previous)),"changed during verification")
    result = dict(protocol=locked,prior=prior,rules=transitions,searches=scores,cpu=played,proof=proofs)
    (out/"checks.json").write_text(json.dumps(result,indent=2)+"\n")
    compare(read(ARCHIVE),result,"archived checks")
    print("Quarterly checks passed")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--coverage",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    path = args.out.resolve()
    require(Path.cwd() not in path.parents and path!=Path.cwd(),"Use a temporary directory")
    verify(args.godot,args.coverage.resolve(),path)

"""Compare selective extensions to the frozen full-window control. No live or user recordings."""
import argparse
import json
import os
from pathlib import Path

from check_dupre_native import compare, frozen
from dupre_native_coverage import (COVERAGE, INVENTORY, OPENINGS, check_play, complete, early_win, request,
                                   notation, opening_requests, route_key)
from dupre_native_depth import (compare_bounds, native_checks, play_request,
                                run_search)
from dupre_native_exchange import (EX, MODES, PLAYER, build, goals, impacts, inputs, query, scenario,
                                    search_chunks, sparse)
from dupre_supplement import digest, move, read, require, save, sha
from run_dupre_native_depth import REPORT
from run_dupre_native_search import group
from run_dupre_native_settlement import ORACLE as SETTLEMENT, compare_samples

ORACLE = "res://tools/dupre_native/exchange/oracle.gd"
SURVIVAL = "res://tools/dupre_native/exchange/survival.gd"
FILES = [Path("tools/dupre_native_exchange.py"),Path("tools/run_dupre_native_exchange.py"),
         COVERAGE/"checks.json",COVERAGE/"frontier.json",REPORT,
         *[EX/n for n in ("engine.patch","impact.patch","design.json","followup.json","danger.json")],
         *[Path(s[6:]) for s in (PLAYER,ORACLE,SURVIVAL)]]


def protocol(boards):
    return dict(sources={str(p):digest(p) for p in FILES},boards=sha(boards),
                sparse=sha(sparse()),impacts=sha(impacts()),oracle=sha(scenario()),arms=list(MODES))


def grade(tasks,reference,variants):
    """Evaluate choices with an independent full window for every legal first action."""
    require(len(variants)==len(MODES) and len(tasks)==len(reference)
            and all(len(v)==len(tasks) for v in variants),"Missing comparison")
    rows = []
    for i,(t,truth) in enumerate(zip(tasks,reference)):
        if early_win(truth):
            require(all(early_win(v[i]) for v in variants),"Immediate win lost")
            continue
        require(complete(truth,5) and all(x["bound"]=="exact" for x in truth["tables"][-1]),
                "Incomplete five-ply reference")
        values = {route_key(x["action"]):x["value"] for x in truth["tables"][-1]}
        for d in (3,4):
            picks = []
            for runs in variants:
                s = runs[i]
                require(complete(s,4),"Incomplete comparison "+t["id"])
                a = s["iterations"][d-1]["line"][0]
                picks.append([notation(a),int(values[route_key(a)])])
            rows.append(dict(id=t["id"],depth=d,best=int(max(values.values())),picks=picks))
    return rows


def totals(rows):
    summary = {}
    for d in (3,4):
        trials = [r for r in rows if r["depth"]==d]
        require(trials,"Missing comparisons")
        per_mode = {}
        for m in MODES:
            gap = [r["best"]-r["picks"][m][1] for r in trials]
            delta = [r["picks"][m][1]-r["picks"][0][1] for r in trials]
            per_mode[str(m)] = dict(best=gap.count(0),gap=sum(gap),worst=max(gap),
                improved=sum(x>0 for x in delta),worse=sum(x<0 for x in delta))
        summary[str(d)] = per_mode
    return summary


def compare_set(out,previous,items):
    tasks = [query(v["id"],v["position"],0) for v in items]
    ref = search_chunks(previous/"checks",[dict(request(t["id"],t["position"]),exact=True) for t in tasks])
    variants = [search_chunks(out/"checks",[dict(t,depth=4,exchange=m) for t in tasks]) for m in MODES]
    rows = grade(tasks,ref,variants)
    evidence = dict(inputs=sha(tasks),reference=sha(ref),outputs=sha(variants),comparisons=sha(rows),
        cases=len(tasks),early=sum(map(early_win,ref)),reference_work=sum(s["resolutions"] for s in ref),
        exact_rows=sum(len(s["tables"][-1]) for s in ref),summary=totals(rows))
    return rows,evidence


def paired(godot,previous,out):
    probes = read(previous/"branches/grade.out")
    kids = [dict(id=r["id"]+"."+k,position=t["position"]) for r in probes if r["id"] in OPENINGS
            for k,t in opening_requests(r).items()]
    require(len(kids)==63 and len({t["id"] for t in kids})==63,"Missing child")
    rows,openings = compare_set(out,previous,group(godot,out/"opening_roots",kids,INVENTORY))
    for k in OPENINGS:
        openings[k] = totals([r for r in rows if r["id"].startswith(k+".")])
    save(out/"children.json",rows)
    print("Opening children",openings["summary"],flush=True)
    minimal = group(godot,out/"sparse",sparse(),INVENTORY)
    small,positions = compare_set(out,previous,minimal)
    save(out/"small.json",small)
    # At these five-ply roots the last win check can show a forced loss
    # on the sixth action. Verify every result-class change independently.
    def outcome(score):
        return 1 if score>990000 else -1 if score< -990000 else 0
    changes = [r for r in small if len({outcome(v) for _,v in r["picks"]})>1]
    proofs = {}
    for task in minimal:
        name = task["id"]
        diffs = [r for r in changes if r["id"]==name]
        if not diffs: continue
        require(all(max(outcome(v) for _,v in r["picks"])==0 for r in diffs),"Verify a new forced win")
        proof, = group(godot,out/name,[dict(id=name,position=task["position"],win=False,horizons=[6])],SURVIVAL)
        holds = [r["move"] for r in proof["rows"] if r["proofs"]==[True]]
        for row in diffs:
            for selected,v in row["picks"]:
                require((selected in holds)==(outcome(v)==0),"Survival disagreement "+name)
        proofs[name] = dict(holds=holds,roots=len(proof["rows"]),work=proof["work"],digest=sha(proof))
    positions.update(changes=changes,proofs=proofs)
    return dict(children=openings,sparse=positions)


def verify_native(out,previous,boards):
    from run_dupre_native_settlement import native
    exe = out/"checks"
    compare(read(REPORT)["checks"],native_checks(exe,frozen())[1],"legacy")
    # Equal outputs including all root bounds, interruption and promotion work.
    pilots = [query(r["id"],r["position"],0) for r in read(previous/"inventory/grade.out")+
              read(previous/"controls/grade.out")]
    compare(read(COVERAGE/"checks.json")["search"]["full"],sha(search_chunks(exe,pilots)),"coverage")
    tasks = [query(k,p,m,5,840) for k,p in boards.items() for m in MODES]
    tasks.extend(query(r["id"],r["position"],m,3) for r in scenario() for m in MODES)
    answers = run_search(exe,tasks)
    compare(answers,run_search(out/"sanitized",tasks),"sanitizer")
    first = tasks[0]
    bad = [dict(first,exchange=m) for m in (-1,6,True,1.5)]
    bad.extend([dict(first,witness=False,exchange=1),dict(first,guess="move")])
    compare([{"status":"unsupported"}]*len(bad),run_search(exe,bad))
    compare([True],native(exe,"cancel",[first["position"]]))
    # A pawn captures a knight while promoting, creating an unsupported
    # nested reaction. Even a previously finished iteration must be discarded.
    from dupre_native_controls import position,unit
    nested = position("white",[unit("necromancer_king","white",7,7,current_cooldown=3),
                      unit("classic_king","black",0,4),unit("knight","white",7,3),unit("pawn","black",6,2)])
    checks = [query("nested",nested,m,d) for d in (1,2) for m in MODES]
    rejected = run_search(exe,checks)
    require(all(complete(s,1) for s in rejected[:len(MODES)]),"Bad guard")
    compare([{"status":"unsupported"}]*len(MODES),rejected[len(MODES):])
    return dict(sanitized=len(tasks),digest=sha(answers),rejected=len(bad)+len(MODES))


def oracle_cases():
    return [dict(r,id=r["id"]+str(m),mode=m) for r in scenario() for m in MODES]


def observe_rules(godot,out):
    rows = group(godot,out/"impacts",impacts(),SETTLEMENT)
    observed = [group(godot,out/c["id"],[c],ORACLE)[0] for c in oracle_cases()]
    return conformance(out,rows,observed)


def conformance(out,rows,observed):
    compare([r["id"] for r in impacts()],[r["id"] for r in rows])
    cases = oracle_cases()
    compare([c["id"] for c in cases],[r["id"] for r in observed])
    stats = compare_samples(out/"replay","turn entry",rows)
    require(stats["dual_prompts"] and stats["choices"],"No multi-casualty prompts")
    actual = run_search(out/"checks",[dict(query(c["id"],c["position"],c["mode"],3),exact=True) for c in cases])
    for c,s,reference in zip(cases,actual,observed):
        scores = {move(x["action"]):int(x["value"]) for x in s["tables"][-1]}
        compare(reference["scores"],scores,c["id"])
    return dict(impacts=stats,oracle=sha(observed),roots=sum(len(r["scores"]) for r in observed),
                work=sum(r["work"] for r in observed))


def preflight(godot,out,previous,boards):
    # Each five-ply call includes forecasts for each completed iteration.
    checks = dict(boards)
    checks.update({v["id"]:v["position"] for v in read(previous/"controls/grade.out")})
    checks.update({v["id"]:v["position"] for v in group(godot,out/"examples",
        [sparse()[30],sparse()[59]],INVENTORY)})
    tests = [query(k+"."+str(m),p,m) for k,p in checks.items() for m in MODES]
    results = search_chunks(out/"checks",tests)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(out/"ext/search.gdextension")
    rows = group(godot,out/"cpu",list(map(play_request,tests)),PLAYER,"play")
    all_goals = goals(previous)
    by_arm = {str(m):dict(work=0,extra=0,forced=0,misses=[],openings={}) for m in MODES}
    ref = read(COVERAGE/"checks.json")["openings"]["boards"]
    for t,r,s in zip(tests,rows,results):
        name,arm = t["id"].split(".")
        check_play(t,r,s)
        require(complete(s,5) or early_win(s),"Incomplete preflight")
        if name not in boards: continue
        item = by_arm[arm]
        item["work"] += s["resolutions"]
        q = s.get("exchange",{})
        item["extra"] += q.get("work",0)
        item["forced"] += q.get("forced",0)
        require(q.get("work",0)<=s["resolutions"] and not s["assumptions"]["samples"],"Bad charges")
        for it in s["iterations"]:
            d = it["depth"]
            require(len(it["line"])<=d+3,"Unbounded extension")
            if d>=3 and notation(it["line"][0]) not in all_goals[name]:
                item["misses"].append([name,d])
        if name in OPENINGS:
            vals = ref[name]["roots"]
            high = max(v[1] for v in vals.values())
            item["openings"][name] = [dict(line=[notation(a) for a in it["line"]],
                gap=high-vals[move(it["line"][0])][1]) for it in s["iterations"][2:]]
    # Reopen every window on both opening roots. A returned upper bound
    # cannot displace an equal incumbent.
    lookup = {t["id"]:s for t,s in zip(tests,results)}
    opened = [dict(t,exact=True) for t in tests if t["id"].split(".")[0] in OPENINGS]
    ties = 0
    for t,s in zip(opened,search_chunks(out/"checks",opened)):
        ties += compare_bounds(lookup[t["id"]],s)
    cuts = []
    for m in MODES[1:]:
        root = lookup["gambit."+str(m)]
        for d in (3,4):
            w = root["iterations"][d]["resolutions"]-1
            cuts.append(query("gambit",boards["gambit"],m,5,w))
    for t,s in zip(cuts,run_search(out/"checks",cuts)):
        goal = lookup["gambit."+str(t["exchange"])]
        require(s["stop"]=="work" and s["depth"] in (3,4) and s["resolutions"]==t["work"],"Bad interruption")
        compare(goal["iterations"][:s["depth"]],s["iterations"])
        require((s["status"]=="last_completed" and s["line"]==s["iterations"][-1]["line"]) or
            (s["status"]=="partial_comparison" and s["value"] is None and "pair" in s),"Unqualified line")
    save(out/"cpu-checked.json",dict(inputs=sha(tests),outputs=sha(results)))
    return dict(arms=by_arm,cpu=len(rows),follow=sum("follow" in r for r in rows),
                outputs=sha(results),ties=ties,interrupted=len(cuts))


def verify(godot,previous,out):
    out.mkdir(parents=True)
    boards = inputs(previous)
    locked = protocol(boards)
    save(out/"protocol.json",locked)
    build(godot,out)
    native = verify_native(out,previous,boards)
    print("Sanitized",native["sanitized"],flush=True)
    rules = observe_rules(godot,out)
    print("Exhaustive roots",rules["roots"],flush=True)
    outcomes = paired(godot,previous,out)
    cpu = preflight(godot,out,previous,boards)
    compare(locked,protocol(inputs(previous)),"changed during verification")
    evidence = dict(protocol=locked,native=native,rules=rules,paired=outcomes,preflight=cpu)
    (out/"checks.json").write_text(json.dumps(evidence,indent=2)+"\n")
    compare(read(EX/"checks.json"),evidence,"archived checks")
    print("Verified",cpu["cpu"],"decisions",flush=True)


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--coverage",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    path = args.out.resolve()
    require(Path.cwd() not in path.parents and path!=Path.cwd(),"Use a temporary directory")
    verify(args.godot,args.coverage.resolve(),path)

"""Does one attack view per Dupre threat scan help real five-second searches?"""
import argparse
import json
from pathlib import Path
from statistics import median

from profile_dupre_first_reply import CASES, CAP, WATCH, analyze, key, load_case, read_trial, scan_trials
from compare_dupre_quiescence_bounds import reject_partial_as_exact


def run(out, godot, repeats):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) or repeats < 1: raise ValueError("Use an empty directory and positive repeat count")
    def trial(name, tag, mode, *opts):
        r = read_trial([godot,"--headless","--path",".","--log-file",str(out/"engine.log"),
                        "--script","res://tools/benchmark_dupre_fixture.gd","--","--fixture="+str(out/f"{name}.fixture.json"),
                        "--mode="+mode,"--completion=breadth","--quiescence-bounds=off",*opts])
        (out/f"{name}.{tag}.json").write_text(json.dumps(r,separators=(",",":")))
        print(name,tag, r.get("performance",{}).get("covered_reply_count",""), flush=True)
    for j,(name,stem,frame) in enumerate(CASES):
        (out/f"{name}.fixture.json").write_text(json.dumps(load_case(name,stem,frame)))
        if name in WATCH:
            choices = out/f"{name}.choices.json"
            choices.write_text(json.dumps(WATCH[name]))
            trial(name,"audit","audit","--audit-choices="+str(choices))
        for arm in (("off","on") if j%2==0 else ("on","off")):
            trial(name,"fixed."+arm,"schedule", "--threat-view="+arm,"--schedule=breadth",
                  "--trace=1","--bound-evidence=1","--reference-roots=1",f"--reply-budget={CAP}")
    for i in range(repeats+1):
        mode = "recorded" if i==repeats else "first-reply"
        for name,_,_ in CASES[i%len(CASES):]+CASES[:i%len(CASES)]:
            j = next(j for j,c in enumerate(CASES) if c[0]==name)
            for arm in (("off","on") if (j+i)%2==0 else ("on","off")):
                trial(name,f"{mode}.{i}.{arm}",mode,"--threat-view="+arm,"--budget-ms=5000")
    scan_trials(out,godot)


def audit_selected(out, godot, repeats):
    for name,_,_ in CASES:
        choices = {}
        for i in range(repeats+1):
            mode = "recorded" if i==repeats else "first-reply"
            for arm in ("off","on"):
                action = json.loads((out/f"{name}.{mode}.{i}.{arm}.json").read_text())["selected"]
                choices[key(action)] = action
        path = out/f"{name}.selected.json"
        path.write_text(json.dumps(list(choices.values())))
        r = read_trial([godot,"--headless","--path",".","--log-file",str(out/"audit.log"),
                        "--script","res://tools/benchmark_dupre_fixture.gd","--","--mode=audit",
                        "--fixture="+str(out/f"{name}.fixture.json"),"--audit-choices="+str(path)])
        if {key(a) for a in r["audit"]} != choices.keys(): raise ValueError("Lost an audited action or path")
        (out/f"{name}.selected-audit.json").write_text(json.dumps(r))


def summarize(out, repeats):
    report = {}
    for name,stem,frame in CASES:
        def read(tag): return json.loads((out/f"{name}.{tag}.json").read_text())
        fx = load_case(name,stem,frame)
        a,b = [read("fixed."+arm) for arm in ("off","on")]
        for field in ("trace","selected","candidates","legal","reference_roots","quiescence_nodes"):
            if a[field] != b[field]: raise ValueError(f"{name}: fixed-work {field} changed")
        for field in ("covered_reply_count","core_resolution_count","state_copy_count","legal_action_generation_count",
                      "refuted_root_candidates","incomplete_root_candidates","exact_root_candidates","selected_status"):
            if a["performance"][field] != b["performance"][field]: raise ValueError("Work differs: "+field)
        if len(b["trace"]) != CAP or not all(r["valid"] and r["complete"] for r in b["trace"]):
            raise ValueError("Incomplete fixed-work trace")
        scan = read("threat-scan")
        rows = scan["rows"]
        if (scan["source"] != fx["source"] or [r["reuse"] for r in rows] != [False,True,True,False]
                or any(not r["matches"] or r["scans"] != len(a["legal"]) or r["checks"] != rows[0]["checks"]
                       or (r["wrappers"] > r["scans"] if r["reuse"] else r["wrappers"] != r["checks"])
                       for r in rows)):
            raise ValueError(f"{name}: isolated threat counts or attack-view constructions changed")
        # The detailed fixed trace includes extra evidence; first-reply rows don't.
        reference = [{k:v for k,v in r.items() if k not in ("immediate_evidence","nodes")} for r in a["trace"]]
        legal = {key(x) for x in a["legal"]}
        watched = {}
        if name in WATCH:
            audit = read("audit")
            watched = {key(x):x for x in audit["audit"]}
            if (audit["source"] != fx["source"] or watched.keys() != {key(x) for x in WATCH[name]}
                    or any(x["loss"] or x["unsettled"] for x in watched.values())):
                raise ValueError("Missing tactical control")
            left,right = [watched[key(x)] for x in WATCH[name]]
            if name=="charge" and (left["floor"],right["floor"]) != ([2,1,4,2],[3,1,-5,2]):
                raise ValueError("Charge no longer makes the same trade")
            if name=="wraith" and (left["floor"][3],right["floor"][3],left["material_reply"]["target"]) != (1,2,[0,0]):
                raise ValueError("Wraith rook capture no longer holds")
        stats = {}
        audit_rows = read("selected-audit")
        if audit_rows["source"] != fx["source"]: raise ValueError("Stale selected-move audit")
        chosen_audit = {key(x):x for x in audit_rows["audit"]}
        for arm,fixed in (("off",a),("on",b)):
            traced = []
            for i in range(repeats+1):
                mode = "recorded" if i==repeats else "first-reply"
                t = read(f"{mode}.{i}.{arm}")
                pf = t["performance"]
                if (fixed["threat_view"] != (arm=="on") or t["threat_view"] != (arm=="on")
                        or t["legal"] != a["legal"] or key(t["selected"]) not in legal or t["source"] != fx["source"]
                        or pf["budget_usec"] != 5_000_000 or t["limits"] != [5000,-1 if fx["review_context"]["settings"]["unlimited_replies"] else 4096,6]
                        or pf["invalid_root_candidates"] or pf["quiescence_bounds_enabled"] or t["book_enabled"]
                        or not t["restored_rng"] or t["seed"] != fx["review_context"]["seed"] or not t["root_pruning"]
                        or t["completion_schedule"] != 0 or t["reply_batch"]!=4 or t["summon_facts"]!="on"):
                    raise ValueError("Different settings, illegal selection or invalid root")
                reject_partial_as_exact(t)
                actual = chosen_audit[key(t["selected"])]
                if actual["unsettled"]: raise ValueError("Unsettled immediate-response audit")
                common = dict(covered=pf["covered_reply_count"],verified=not pf["unverified"],choice=t["selected"],
                              floor=actual["floor"],immediate_loss=actual["loss"],slice_ms=pf["maximum_uninterrupted_usec"]/1000)
                if mode == "recorded":
                    plain = common
                    continue
                analysis = analyze(t)
                complete = [r for r in t["trace"] if r["valid"] and r["complete"]]
                n = min(len(complete),len(reference))
                if complete[:n] != reference[:n]: raise ValueError("Unexpected timed reply prefix")
                proof = []
                for action in WATCH.get(name,[]):
                    w = watched[key(action)]["material_reply"]
                    seen = next((s for s in analysis["samples"] if s["valid"] and s["complete"]
                                 and key(s["root"])==key(action) and s["piece"]==w["piece_id"] and key(s)==key(w)),None)
                    proof.append(seen["end"]["wall"]/1000 if seen else None)
                traced.append(dict(common,first_ms=analysis["first"]["end"]["wall"]/1000 if analysis["first"] else None,
                                   selection_active_ms=analysis["selection"]["active"]/1000,witness_ms=proof))
            stats[arm] = dict(fixed_wall_ms=fixed["elapsed_usec"]/1000, traced=traced, plain=plain)
        report[name] = stats
        def med(arm,field):
            values = [r[field] for r in stats[arm]["traced"] if r[field] is not None]
            return round(median(values)) if values else None
        print(name,"first ms / covered (reference, reuse):",[(med(k,"first_ms"),med(k,"covered")) for k in stats])
    (out/"summary.json").write_text(json.dumps(report,indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--godot")
    parser.add_argument("--summarize",action="store_true")
    parser.add_argument("--audit-only",action="store_true",help="Audit selected moves and summarize existing trials")
    parser.add_argument("--repeats",type=int,default=3)
    args = parser.parse_args()
    if not args.summarize:
        if not args.godot: parser.error("supply --godot to run trials")
        if not args.audit_only: run(args.out.resolve(),args.godot,args.repeats)
        audit_selected(args.out.resolve(),args.godot,args.repeats)
    summarize(args.out,args.repeats)

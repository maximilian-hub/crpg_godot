"""Fixed-work parity and five-second A/B for score-only quiescence leaves."""
import argparse
import json
from pathlib import Path
from statistics import median

from compare_dupre_completion import BOUND_CASES, CASES, load_case, read_trial
from compare_dupre_quiescence_bounds import reject_partial_as_exact
from profile_dupre_first_reply import WATCH
from review_dupre_matches import key


def run(out, godot):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()): raise ValueError("Use an empty results directory")
    for name in ("necro42", "wraith", "charge", "slime43"):
        fx = load_case(*next(c for c in CASES + BOUND_CASES if c[0] == name))
        path = out/f"{name}.fixture.json"
        path.write_text(json.dumps(fx))
        cmd = [godot, "--headless", "--path", ".", "--log-file", str(out/"game.log"),
               "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(path)]
        fixed = ["--mode=schedule","--reply-budget=24","--schedule=breadth","--completion=breadth"]
        # Same order and budget as the live breadth search; vary which arm goes first.
        groups = [("trace",fixed+["--trace=1","--bound-evidence=1","--reference-roots=1","--leaf-profile=1"])]
        if name == "necro42":
            groups += [(f"fixed{i}",fixed) for i in range(3)]
        groups += [(f"timed{i}",["--mode=recorded","--budget-ms=5000"]) for i in range(3 if name=="necro42" else 1)]
        choices = {}
        for index,(group,opts) in enumerate(groups):
            pair = {}
            for arm in (("full","compact") if index%2==0 else ("compact","full")):
                r = read_trial(cmd+opts+["--leaf-actions="+arm])
                (out/f"{name}.{group}.{arm}.json").write_text(json.dumps(r))
                p = r["performance"]
                if (r["compact_leaf_actions"] != (arm=="compact") or not r["restored_rng"]
                        or r["source"] != fx["source"] or r["book_enabled"] or p["quiescence_bounds_enabled"]
                        or not r["root_pruning"] or r["reply_batch"] != 4 or r["completion_schedule"] != 0
                        or p["invalid_root_candidates"] or key(r["selected"]) not in {key(a) for a in r["legal"]}):
                    raise ValueError(f"{name}: invalid trial or settings")
                reject_partial_as_exact(r)
                pair[arm] = r
                choices[key(r["selected"])] = r["selected"]
            a,b = pair["full"],pair["compact"]
            if not group.startswith("timed"):
                for field in ["legal","selected","candidates","trace","quiescence_nodes"] + (["reference_roots"] if group=="trace" else []):
                    if a[field] != b[field]: raise ValueError(f"{name}/{group}: {field} changed")
                if any(r["performance"]["covered_reply_count"] != 24 for r in pair.values()): raise ValueError("Partial fixed work")
                for field in ("core_resolution_count","state_copy_count","legal_action_generation_count",
                              "exact_root_candidates","incomplete_root_candidates","refuted_root_candidates"):
                    if a["performance"][field] != b["performance"][field]: raise ValueError("Different fixed search work: "+field)
                if group=="trace":
                    x,y = a["leaf_profile"],b["leaf_profile"]
                    if not (x["calls"]==y["calls"]==a["quiescence_nodes"] and x["terminal"]==y["terminal"]
                            and x["objects"]==x["actions"]==y["actions"] and y["objects"]==0):
                        raise ValueError("Scored different actions")
            else:
                if any(r["performance"]["budget_usec"]!=5_000_000 for r in pair.values()): raise ValueError("Wrong live limit")
            print(name,group,[(k, r["performance"]["covered_reply_count"],r["elapsed_usec"]//1000) for k,r in pair.items()],flush=True)
        choices.update({key(x): x for x in WATCH.get(name, [])})
        path = out/f"{name}.choices.json"
        path.write_text(json.dumps(list(choices.values())))
        audit = read_trial(cmd+["--mode=audit","--audit-choices="+str(path)])
        (out/f"{name}.audit.json").write_text(json.dumps(audit))
        if ({key(x) for x in audit["audit"]} != choices.keys() or any(x["unsettled"] for x in audit["audit"])):
            raise ValueError("Incomplete selected-move audit")
        if name in WATCH:
            by_move = {key(x):x for x in audit["audit"]}
            floors = [by_move[key(a)]["floor"] for a in WATCH[name]]
            expected = [[4,1,-7,1],[4,1,0,2]] if name=="wraith" else [[2,1,4,2],[3,1,-5,2]]
            if floors != expected: raise ValueError(f"{name}: tactical control changed")


def summarize(out):
    for name in ("necro42","wraith","charge","slime43"):
        audit = {key(row):row for row in json.loads((out/f"{name}.audit.json").read_text())["audit"]}
        for arm in ("full","compact"):
            def runs(group):
                return [json.loads(p.read_text()) for p in sorted(out.glob(f"{name}.{group}.{arm}.json"))]
            t = runs("timed*")
            if not t: raise ValueError(f"Missing {name} trials")
            fixed = runs("fixed*") or runs("trace")
            print(name,arm,
                  "fixed wall/active ms",*[round(median(r["elapsed_usec"]-(r["cost"]["cooperative_wait_usec"] if active else 0) for r in fixed)/1000) for active in (False,True)],
                  "5s coverage",[r["performance"]["covered_reply_count"] for r in t],
                  "audited floors",[audit[key(r["selected"])]["floor"] for r in t],
                  "immediate losses",sum(bool(audit[key(r["selected"])]["loss"]) for r in t))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--godot")
    p.add_argument("--summarize",action="store_true")
    args = p.parse_args()
    if not args.summarize:
        if not args.godot: p.error("Supply --godot to run trials")
        run(args.out.resolve(),args.godot)
    summarize(args.out.resolve())

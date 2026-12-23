"""Replay each played decision after the search batches have been committed."""
import argparse
from pathlib import Path

from dupre_supplement import GRADER, digest, invoke, load_inputs, move, read, require, sha
from grade_dupre_challenger import assess_original, check_replies, native, originals
from grade_dupre_m4 import write_scorecard
from grade_dupre_ordering import targets
from grade_dupre_pair_probe import detail, ordinary
from run_dupre_challenger import stable
import run_dupre_exchange_pilot as trade
import run_dupre_horizon as horizon
from run_dupre_horizon import CASES, LIMITS

AUDIT = "res://tools/dupre_horizon_audit.gd"


def locked(godot, out, protocol, schedule, check):
    panel = read(out/"panel.json")
    spec = read(out/"protocol.json")
    require(protocol(godot,panel)==spec,"Changed search or inputs")
    groups = {}
    for label,ms,work in LIMITS:
        batch = schedule(panel,label,ms,work)
        rows = read(out/label/"play.out")
        require(read(out/label/"commit.json")==dict(inputs=sha(batch),outputs=sha(rows),
                stable=sha(stable(rows))),"Changed batch "+label)
        check(rows,batch)
        groups[label] = {r["id"]:r for r in rows}
    require(stable(groups["fixed1"])==stable(groups["fixed2"]),"Changed fixed searches")
    return panel,spec,groups


def open_roots(godot,folder,panel,groups,arms):
    # Compare both Wraith choices in both evaluations. A tied upper bound
    # never establishes the equality. Also check both sides of every switch.
    tasks = {}
    for rows in groups.values():
        for key,r in rows.items():
            name,arm = key.split(".")
            if "ordinary" not in r and name!="wraith42": continue
            for a in [r["played"], ordinary(r)["played"]]:
                for mode in (arms if name=="wraith42" else [arm]):
                    tag = name+"."+mode+"."+sha(native(a))[:16]
                    tasks[tag] = dict(position=panel[name]["position"],id=tag,action=a,arm=mode)
    # The exchange arms may never pick the queen save. Always recover
    # its exact comparison against the bishop, independently of move order.
    for a in (targets()["wraith42"], groups["full"]["wraith42.kill"]["played"]):
        for mode in arms:
            tag = "wraith42."+mode+"."+sha(native(a))[:16]
            tasks[tag] = dict(position=panel["wraith42"]["position"],id=tag,action=a,arm=mode)
    result = {}
    for audit in invoke(godot,folder,"grade",list(tasks.values()),script=AUDIT):
        tag = audit["id"]
        key = tag.rsplit(".",1)[0]
        act = native(tasks[tag]["action"])
        require(native(audit["line"][0])==act,"Wrong audit action")
        for rows in groups.values():
            s = rows[key]["search"]
            for v in s["root_visits"]:
                if v["depth"]!=3 or v["action"]!=act or "bound" not in v: continue
                if v["bound"]=="exact":
                    require(v["value"]==audit["score"] and v["line"]==audit["line"],"Different exact score")
                else:
                    require(v["bound"]=="upper" and audit["score"]<=v["value"],"Incorrect bound")
        result[tag] = audit
    return result


def assess(name, r, proofs, probes, answers):
    a = r["played"]
    key = sha([name,a])
    proof = proofs[key]
    safe = proof["safety"]=="HOLD"
    passed = safe and proof["goal"]=="HOLD"
    if name=="wraith42":
        diagnostic = assess_original(name,r,proof,probes)
        return dict(move=move(a),proof=key,passed=None,**diagnostic)
    if name in ("race","win44","quarterly100"):
        passed = assess_original(name,r,proof,probes)["safe"]
    if name=="cannon158":
        require(not a["choices"],"Cannon proof requires an explicit prompt replay")
        passed &= probes[name][sha(native(a))]["status"]=="holds all setups"
    if name=="poison":
        passed &= move(a)!="d4d5"
    result = dict(move=move(a),proof=key,safe=safe,passed=passed)
    if name in ("cannon158","qb8"):
        # The reply proof decides survival. Keep the old move for comparison.
        result["target_played"] = a == answers[name]
    return result


def record(label, name, arm, row, proofs, probes, answers):
    s = row["search"]
    result = detail(row)
    final = assess(name,row,proofs,probes,answers)
    result.update(trial=label,arm=arm,extension=s["extension"],grade=final,
                  ordinary_grade=assess(name,ordinary(row),proofs,probes,answers),
                  overrun_us=max(0,row["elapsed_us"]-7000000) if label.startswith("seven") else None,
                  last_roots_finished=sum("bound" in v and v["depth"]==s["attempted"] for v in s["root_visits"]))
    result["exact_lines"] = [v for v in s["root_visits"] if v["depth"]==3 and "line" in v]
    if name=="wraith42":
        result["queen_visit"] = next((v for v in s["root_visits"] if v["depth"]==3 and
                                      v["action"]==native(answers[name])),None)
    # No earlier credit for a timeout switch or a move since displaced.
    ready = None
    for it in s["iterations"]:
        choice = dict(it["line"][0])
        sampled = choice.pop("sampled")
        if choice==row["played"] and not sampled:
            if ready is None: ready = it["ready_us"]
        else:
            ready = None
    if s["status"]=="partial_comparison": ready = row["elapsed_us"]
    result["ready_us"] = ready if final["passed"] else None
    return result


def grade(godot,out,folder):
    if read(out/"protocol.json")["arms"] == list(trade.ARMS):
        protocol, schedule, check, arms = trade.plan, trade.requests, trade.validate, trade.ARMS
    else:
        protocol, schedule, check, arms = horizon.protocol, horizon.schedule, horizon.check, horizon.ARMS
    panel,spec,groups = locked(godot,out,protocol,schedule,check)
    folder.mkdir(parents=True)
    manifest,_ = load_inputs(check_local=False)
    controls = {c["id"]:c for c in manifest["cases"]}
    runs = {}
    for label,rows in groups.items():
        for arm in arms:
            batch = [dict(rows[n+"."+arm],id=n) for n in CASES]
            runs[label+"."+arm] = batch
            runs[label+"."+arm+".ordinary"] = [ordinary(r) for r in batch]
    proofs = check_replies(godot,folder,panel,runs,controls,dict(runs={}))
    probes = originals(godot,out/"original",folder,runs,names=("cannon158","quarterly100","wraith42"))
    audit = open_roots(godot,folder,panel,groups,arms)
    answers = targets()
    cases = {}
    for name in CASES:
        cases[name] = [record(label,name,arm,rows[name+"."+arm],proofs,probes,answers)
                       for label,rows in groups.items() for arm in arms]
        print(name,[(r["move"],r["grade"]["passed"]) for r in cases[name] if r["trial"].startswith("seven")])
    require(protocol(godot,panel)==spec,"Search changed during grade")
    paths = [Path(__file__), Path(GRADER[6:]), Path(AUDIT[6:]), Path(trade.PROBE[6:]), Path("tools/grade_dupre_challenger.py"),
             Path("tools/grade_dupre_ordering.py"), Path("tools/grade_dupre_pair_probe.py"),
             Path("tools/dupre_exam_challenges.gd"), Path("tools/benchmark_dupre_fixture.gd")]
    report = dict(protocol=spec, graders={p.name:digest(p) for p in paths},replies=proofs, probes=probes,
                  audit=audit,commits={label:read(out/label/"commit.json") for label in groups},cases=cases)
    write_scorecard(folder/"scorecard.json",report)


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--report",type=Path,required=True)
    args = ap.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

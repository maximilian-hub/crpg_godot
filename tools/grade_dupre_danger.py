"""Grade locked choices independently of Dupré's preferred moves and leaf scores."""
import argparse
from pathlib import Path

from dupre_supplement import GRADER, digest, invoke, load_inputs, move, read, require, sha
from grade_dupre_challenger import assess_original, check_replies, native, originals
from grade_dupre_combined import follow_key, passed, recheck, record
from grade_dupre_m4 import write_scorecard
from grade_dupre_pair_probe import ordinary
from run_dupre_challenger import stable
from run_dupre_danger import (ARMS, CASES, LIMITS, PANEL, PROBE, SMALL, check, commitment,
                              protocol, schedule)

AUDIT = "res://tools/dupre_danger_audit.gd"
REFERENCE = Path("tools/dupre_combined_results.json")


def locked(godot,out):
    spec,panel = read(out/"protocol.json"),read(out/"panel.json")
    require(protocol(godot,panel)==spec,"Changed panel or build")
    runs,commits = {},{}
    for label,ms,work in LIMITS:
        requests = schedule(panel,label,ms,work)
        rows = read(out/label/"play.out")
        commits[label] = read(out/label/"commit.json")
        require(commitment(rows,requests)==commits[label],"Changed decisions "+label)
        check(rows,requests)
        runs[label] = {r["id"]:r for r in rows}
    require(commits["fixed1"]["stable"]==commits["fixed2"]["stable"],"Different fixed runs")
    # Partial comparisons must be between two roots that really reproduce
    # in this arm's full search. No requirement that either is globally best.
    for batch in runs.values():
        for key,row in batch.items():
            result = row["search"]
            full = runs["full"][key]["search"]
            require(stable(result["iterations"])==stable(full["iterations"][:result["depth"]]),
                    "Completed iteration changed "+key)
            if "pair" in result:
                for field in ("prior","alternative"):
                    require(result["pair"][field] in full["root_rows"],"Partial score changed")
    return spec,panel,runs,commits


def assess(name,r,proofs,probes,refs,oracle):
    a = r["played"]
    proof = proofs[r["proof"]]
    safe = dict(HOLD=True,FAIL=False,UNKNOWN=None)[proof["safety"]]
    result = dict(safe=safe,passed=safe)
    if name in SMALL:
        root, = [g for g in refs[name]["roots"] if g["action"]==native(a)]
        require(not a["choices"] and safe==root["holds_two"],"Independent survival mismatch")
        result.update(passed=root["holds_four"],setup=root.get("refutation"))
    elif name=="cannon158":
        require(not a["choices"],"Unresolved Cannon action")
        challenge = probes[name][sha(native(a))]
        result.update(passed=safe and challenge["status"]=="holds all setups",
                      setup=challenge.get("setup"))
    elif name=="wraith42":
        result.update(assess_original(name,r,proof,probes))
    elif name in ("knight_white","grant_black","quarterly100","race","win44"):
        result["passed"] = passed(name,r,proofs,oracle)
        if name in ("race","win44"):
            result["passed"] &= r["verification"]=="won"
        if name in ("knight_white","grant_black"):
            result["safe"] = result["passed"] if result["passed"] else None
    return result


def decision(label,name,arm,row):
    a,s = row["played"],row["search"]
    key = sha([name,a])
    child = record(row["follow"],follow_key(key,row)) if "follow" in row else None
    return dict(record(row,key),trial=label,arm=arm,extension=s["extension"],follow=child,
                ordinary=row.get("ordinary"),shallow=[it["line"][0] for it in s["iterations"][:2]],
                overrun_us=max(0,row["elapsed_us"]-7000000) if label.startswith("seven") else None)


def audit(godot,folder,panel,cases,full):
    # Follow the losing setup against every defense, even on a quiet line
    # outside the published forecast. Regenerate all claimed fourth moves.
    tasks = []
    for n in SMALL:
        losses = {r["proof"]:dict(key=r["proof"],played=r["played"],setup=r["grade"]["setup"])
                  for r in cases[n] if not r["grade"]["passed"]}
        tasks.append(dict(panel[n],id=n+".danger",arm="danger",depth=3,staged=False,
                          work=-1,ms=-1,losses=list(losses.values())))
    folder.mkdir()
    results = {}
    for item in invoke(godot,folder,"play",tasks,script=AUDIT):
        row = item["replay"]
        confirmed = row["search"].pop("confirmed")
        require(confirmed==row["search"]["extension"]["wins"] and
                stable(row)==stable(full[item["id"]]),"Fourth-action audit failed")
        results[item["id"].split(".")[0]] = dict(confirmed=confirmed,refutations=item["refutations"])
    return results


def replay(godot,folder,panel,cases):
    # For every timed disagreement, give both arms the smaller work cap.
    # A more expensive algorithm may finish fewer roots at the same cost.
    tasks,pairs = {},{}
    for n,rows in cases.items():
        for a,b in zip(rows[::2],rows[1::2]):
            if not a["trial"].startswith("seven"): continue
            if (a["played"],a["depth"])==(b["played"],b["depth"]): continue
            cap = min(a["resolutions"],b["resolutions"])
            tag = f"{n}.{cap}"
            pairs.setdefault(tag,[]).append(a["trial"])
            for arm in ARMS:
                key = tag+"."+arm
                tasks[key] = dict(panel[n],id=key,arm=arm,depth=3,ms=-1,work=cap,staged=False)
    if not tasks: return {}
    folder.mkdir()
    batch = list(tasks.values())
    runs = invoke(godot,folder,"play",batch,script=PROBE)
    check(runs,batch)
    result = {tag:dict(trials=labels) for tag,labels in pairs.items()}
    for r in runs:
        tag,arm = r["id"].rsplit(".",1)
        s = r["search"]
        result[tag][arm] = dict(move=move(r["played"]),played=r["played"],depth=s["depth"],
                                work=s["resolutions"],status=s["status"])
    return result


def grade(godot,out,folder):
    spec,panel,runs,commits = locked(godot,out)
    folder.mkdir(parents=True)
    refs = read(PANEL)
    previous = read(REFERENCE)
    require(previous["protocol"]["positions"]["knight_white"]==sha(panel["knight_white"]["position"]),
            "Different promotion control")
    oracle = {"knight_white":previous["oracle"]["knight_white"]}
    manifest,_ = load_inputs(check_local=False)
    controls = {c["id"]:c for c in manifest["cases"]}
    groups = {}
    for trial,batch in runs.items():
        for arm in ARMS:
            rows = [dict(batch[n+"."+arm],id=n) for n in CASES]
            groups[trial+"."+arm] = rows
            groups[trial+"."+arm+".prior"] = [ordinary(row) for row in rows]
    proofs = check_replies(godot,folder,panel,groups,controls,dict(runs={}))
    recheck(godot,folder,panel,runs,proofs)
    probes = originals(godot,out/"original",folder,groups,names=("cannon158","wraith42"))
    cases = {}
    for n in CASES:
        rows = [decision(t,n,arm,batch[n+"."+arm]) for t,batch in runs.items() for arm in ARMS]
        for r in rows:
            r["grade"] = assess(n,r,proofs,probes,refs,oracle)
            if r["ordinary"]:
                prior = dict(r,played=r["ordinary"],proof=sha([n,r["ordinary"]]))
                r["ordinary_grade"] = assess(n,prior,proofs,probes,refs,oracle)
        cases[n] = rows
        print(n,[(r["move"],r["grade"]["passed"]) for r in rows[4:]],flush=True)
    checks = audit(godot,folder/"audit",panel,cases,runs["full"])
    print("Confirmed finishes",sum(x["confirmed"] for x in checks.values()),flush=True)
    matched = replay(godot,folder/"matched",panel,cases)
    paths = [Path(__file__),REFERENCE,Path(GRADER[6:]),Path(AUDIT[6:])]+[Path("tools")/p for p in (
        "grade_dupre_combined.py","grade_dupre_promotions.py","grade_dupre_challenger.py",
        "grade_dupre_pair_probe.py","grade_dupre_m4.py","dupre_exam_challenges.gd","benchmark_dupre_fixture.gd")]
    require(protocol(godot,panel)==spec,"Changed engine during grading")
    write_scorecard(folder/"scorecard.json",dict(protocol=spec,commits=commits,
                    graders={p.name:digest(p) for p in paths},
                    proofs={k:{a:v for a,v in p.items() if a!="follow"} for k,p in proofs.items()},
                    probes=probes,audit=checks,matched=matched,cases=cases))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

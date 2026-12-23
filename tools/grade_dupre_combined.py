"""Grade real consecutive CPU decisions after both arms have been frozen."""
import argparse
from pathlib import Path
from statistics import median

from dupre_supplement import GRADER, digest, invoke, require, save, sha
from grade_dupre_challenger import native
from grade_dupre_m4 import helper, write_scorecard
from grade_dupre_promotions import decision, evidence, locked, outcome
from grade_dupre_win_probe import replay_differences
from run_dupre_challenger import stable
from run_dupre_promotions import COMBINED_PROBE, check_combined
from run_dupre_promotions import COMBINED_ARMS as ARMS, COMBINED_CASES as CASES, protocol

def matched_cost(godot,folder,panel):
    # Diagnostic only. Alternate which arm goes first on four visits per board.
    folder.mkdir()
    targets = dict(italian=3,gambit=3,quarterly100=4,grant_white=3,grant_black=3)
    tasks = [dict(panel[n],id=f"{n}.{i}.{arm}",depth=d,arm=arm,staged=False,ms=-1,work=-1)
             for i in range(4) for j,(n,d) in enumerate(targets.items())
             for arm in (ARMS if (i+j)%2==0 else ARMS[::-1])]
    rows = invoke(godot,folder,"play",tasks,script=COMBINED_PROBE)
    check_combined(rows,tasks)
    base,measurements = {},[]
    for r in rows:
        name,trial,arm = r["id"].split(".")
        s = stable(r["search"])
        require(s.pop("verification","none")=="none" and s["depth"]==targets[name],
                "Incomplete cost control")
        signature = sha([r["played"],s])
        require(base.setdefault(name,signature)==signature,"Changed equal-depth search")
        measurements.append(dict(name=name,trial=trial,arm=arm,depth=s["depth"],search=signature,
                                 work=s["resolutions"],elapsed_us=r["elapsed_us"]))
    return measurements


def check_fixed(a,b):
    # Until verification stops an iteration, all non-time fields must agree.
    require(a["played"]==b["played"],"Fixed decision changed")
    x,y = stable(a["search"]),stable(b["search"])
    verified = y.pop("verification")
    if verified=="won":
        require(x["iterations"][:1]==y["iterations"],"First iteration mismatch")
    else:
        require(verified=="none" and x==y and a.get("ordinary")==b.get("ordinary"),
                "Different fixed search before a win")
    if "follow" in a:
        check_fixed(a["follow"],b["follow"])


def follow_key(root,row):
    return sha([root,row["follow"]["played"]])


def recheck(godot,folder,panel,runs,proofs):
    # Reconstruct from the first action, never from the search's second ply.
    tasks,escapes = {},{}
    for batch in runs.values():
        for key,row in batch.items():
            name = key.split(".")[0]
            a = row["played"]
            root = sha([name,a])
            if name=="quarterly100":
                require(not a["choices"],"Quarterly impact probe requires an unambiguous action")
                escapes[root] = native(a)
            if "follow" not in row:
                continue
            state = proofs[root]["follow"]
            child = follow_key(root,row)
            tasks[child] = dict(id=child,position=state,played=row["follow"]["played"],category="original")
    sub = folder/"second"
    sub.mkdir()
    for r in invoke(godot,sub,"grade",list(tasks.values())):
        proofs[r["id"]] = r
    save(folder/"quarterly.json",dict(position=panel["quarterly100"]["position"]))
    save(folder/"escapes.json",list(escapes.values()))
    results = helper(godot,folder,"dupre_exam_challenges.gd","CHALLENGE ",
                     folder/"quarterly.json",folder/"escapes.json","quarterly100")
    for key,a in escapes.items():
        answer, = [r for r in results if r["action"]==a]
        proofs[key]["impact"] = answer


def record(row,proof):
    s = row["search"]
    return dict(decision(row),proof=proof,verification=s.get("verification"),legal=s["legal"],
                policy_choices=s["policy_choices"],assumptions=s["assumptions"],
                ready_us=[it["ready_us"] for it in s["iterations"]],
                work=[it["resolutions"] for it in s["iterations"]])


def passed(name,r,proofs,oracle):
    a = r["played"]
    proof = proofs[r["proof"]]
    second = r["follow"]
    if second:
        b = second["played"]
        result = proofs[second["proof"]]
        if (not proof.get("retained") or result.get("terminal")!=a["color"] or
                result["random_leaves"] or b["winner"]!=a["color"]):
            return False
    if name=="quarterly100" and proof["impact"]["survive_to_impact"]!=1:
        return False
    return outcome(name,a,proof,second and second["played"],oracle)


def summary(rows):
    result = {}
    for arm in ARMS:
        timed = [r for r in rows if r["trial"].startswith("seven") and r["arm"]==arm]
        times = [r["elapsed_us"] for r in timed]
        follows = [r["follow"]["elapsed_us"] for r in timed if r["follow"]]
        result[arm] = dict(median_us=median(times),follow_us=median(follows) if follows else None,
                           passes=sum(r["passed"] for r in timed),depth=[r["depth"] for r in timed],
                           moves=[r["move"] for r in timed])
    common = min(r["depth"] for r in rows if r["trial"].startswith("seven"))
    if common:
        result["common_depth"] = common
        for arm in ARMS:
            result[arm]["ready_us"] = median(r["ready_us"][common-1] for r in rows
                                             if r["trial"].startswith("seven") and r["arm"]==arm)
    return result


def grade(godot,out,folder):
    panel,spec,runs,commits,oracle = locked(godot,out,combined=True)
    folder.mkdir(parents=True)
    proofs = evidence(godot,folder,panel,runs)
    recheck(godot,folder,panel,runs,proofs)
    cases,stats = {},{}
    for name in CASES:
        rows = []
        for label,batch in runs.items():
            pair = [batch[name+"."+arm] for arm in ARMS]
            if label.startswith("fixed"):
                check_fixed(*pair)
            for arm,row in zip(ARMS,pair):
                key = sha([name,row["played"]])
                child = record(row["follow"],follow_key(key,row)) if "follow" in row else None
                r = dict(record(row,key),trial=label,arm=arm,follow=child)
                r["passed"] = passed(name,r,proofs,oracle)
                rows.append(r)
                for t in [r,child] if child else [r]:
                    if t["verification"]=="won":
                        p = proofs[t["proof"]]
                        require(not p["random_leaves"] and p.get("terminal")==t["played"]["color"],
                                "False immediate win")
        cases[name] = rows
        stats[name] = summary(rows)
        print(name,stats[name],flush=True)
    replay = replay_differences(godot,folder,panel,cases,COMBINED_PROBE,check_combined)
    print("Work-matched replays",replay,flush=True)
    costs = matched_cost(godot,folder/"cost",panel)
    require(protocol(godot,panel,combined=True)==spec,"Changed build during grading")
    graders = [Path(__file__),Path("tools/grade_dupre_promotions.py"),Path(GRADER[6:]),
               Path("tools/dupre_exam_challenges.gd"),Path("tools/grade_dupre_challenger.py"),
               Path("tools/grade_dupre_m4.py"),Path("tools/grade_dupre_win_probe.py")]
    write_scorecard(folder/"scorecard.json",dict(protocol=spec,commits=commits,summary=stats,oracle=oracle,
                    replay=replay,matched_cost=costs,
                    graders={p.name:digest(p) for p in graders},
                    proofs={k:{f:v for f,v in p.items() if f not in ("follow","id")} for k,p in proofs.items()},
                    cases=cases))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

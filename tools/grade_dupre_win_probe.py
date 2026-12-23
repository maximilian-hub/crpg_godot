"""Replay and compare locked first-iteration decisions without influencing search."""
import argparse
from pathlib import Path
from statistics import median

from dupre_supplement import GRADER, digest, invoke, move, read, require, sha
from grade_dupre_m4 import write_scorecard
from run_dupre_challenger import stable
from run_dupre_win_probe import ARMS, CASES, LIMITS, PROBE, check, indexed, protocol, schedule

WINS = ("win44","race")


def locked(godot,out):
    panel = read(out/"panel.json")
    spec = read(out/"protocol.json")
    require(protocol(godot,panel)==spec,"Changed inputs or build")
    batches,commits = {},{}
    for label,ms,work in LIMITS:
        batch = schedule(panel,label,ms,work)
        rows = read(out/label/"play.out")
        commits[label] = read(out/label/"commit.json")
        require(commits[label]==dict(inputs=sha(batch),outputs=sha(rows),stable=sha(stable(indexed(rows)))),
                "Changed batch "+label)
        check(rows,batch)
        batches[label] = indexed(rows)
    require(commits["fixed1"]["stable"]==commits["fixed2"]["stable"],"Fixed work drift")
    return panel,spec,batches,commits


def record(label,row):
    s = row["search"]
    a = row["played"]
    first = s["iterations"][0]
    require(first["resolutions"]==s["legal"] and first["depth"]==1,"Missing first root")
    name,arm = row["id"].split(".")
    return dict(trial=label,arm=arm,played=a,move=move(a),proof=sha([name,a]),
                elapsed_us=row["elapsed_us"],first_us=first["ready_us"],first_move=first["line"][0],
                first_score=first["score"],legal=s["legal"],depth=s["depth"],attempted=s["attempted"],
                status=s["status"],stop=s["stop"],verification=s.get("verification","disabled"),
                resolutions=s["resolutions"],score=s["value"],execution_matches=s["execution_matches"],
                line=s["line"],assumptions=s["assumptions"],pair=s.get("pair"))


def compare(name,rows,proofs):
    timed = {arm:[r for r in rows if r["arm"]==arm and r["trial"].startswith("seven")] for arm in ARMS}
    waits = [median(r["elapsed_us"] for r in timed[arm]) for arm in ARMS]
    changes = []
    for plain,verify in zip(rows[::2],rows[1::2]):
        require((plain["arm"],verify["arm"])==ARMS and plain["trial"]==verify["trial"],"Missing pair")
        require(plain["first_move"]==verify["first_move"] and plain["first_score"]==verify["first_score"],
                "Different first iteration")
        require(verify["verification"]==("won" if name in WINS else "none"),"Unexpected shortcut")
        if plain["played"]!=verify["played"]:
            changes.append(plain["trial"])
        for row in (plain,verify):
            require(row["execution_matches"] and row["proof"]==sha([name,row["played"]]),"Move mismatch")
            proof = proofs[row["proof"]]
            if name in WINS:
                require(plain["played"]==verify["played"] and proof.get("terminal")==row["played"]["color"]
                        and not proof["random_leaves"] and proof["safety"]=="HOLD","Lost immediate win")
            elif name=="grant_white":
                require(proof.get("retained") and row["played"]["choices"],"Missing retained turn")
            else:
                require(proof["safety"]=="HOLD","Control unsafe or unresolved")
    return dict(plain_us=waits[0],verify_us=waits[1],saved_us=waits[0]-waits[1],changed=changes,
                meets_time_goal=2*waits[1]<=waits[0] if name in WINS else None)


def replay_differences(godot,folder,panel,cases,probe=PROBE,validate=check):
    # Was the different move caused by the check or by reaching a different
    # amount of work under the clock? Replay both budgets with the arms swapped.
    tasks,expected = [],{}
    for name,rows in cases.items():
        if name in WINS: continue
        for a,b in zip(rows[::2],rows[1::2]):
            if (a["played"],a["depth"])==(b["played"],b["depth"]): continue
            for source,other in [(a,b),(b,a)]:
                key = ".".join((name,source["trial"],other["arm"]))
                tasks.append(dict(panel[name],id=key,arm=other["arm"],staged=False,
                                  ms=-1,work=source["resolutions"]))
                expected[key] = source
    if not tasks: return {}
    rows = invoke(godot,folder,"play",tasks,script=probe)
    validate(rows,tasks)
    result = {}
    for row in rows:
        key = row["id"]
        s = row["search"]
        original = expected[key]
        result[key] = dict(work=s["resolutions"],depth=s["depth"],move=move(row["played"]),
                           reproduced=(s["depth"],row["played"])==(original["depth"],original["played"]))
    return result


def quarterly_followup(godot,folder,panel):
    # Post-trial investigation of a one-second difference between timed
    # medians. Insist on identical work through four complete iterations.
    folder.mkdir()
    tasks = [dict(panel["quarterly100"],id=f"q{i}.{arm}",arm=arm,staged=False,ms=-1,work=-1)
             for i in range(4) for arm in (ARMS if i%2==0 else ARMS[::-1])]
    rows = invoke(godot,folder,"play",tasks,script=PROBE)
    check(rows,tasks)
    baseline = stable(rows[0]["search"])
    result = []
    for row in rows:
        s = stable(row["search"])
        require(s.pop("verification","none")=="none" and s==baseline and s["depth"]==4 and
                row["played"]==rows[0]["played"],"Changed Quarterly search")
        result.append(dict(id=row["id"],elapsed_us=row["elapsed_us"],work=s["resolutions"],
                           depth=s["depth"],move=move(row["played"]),search=sha(s)))
    return result


def grade(godot,out,folder):
    panel,spec,runs,commits = locked(godot,out)
    folder.mkdir(parents=True)
    cases,checks = {},{}
    for name in CASES:
        rows = []
        for label,batch in runs.items():
            for arm in ARMS:
                row = batch[name+"."+arm]
                r = record(label,row)
                rows.append(r)
                checks[r["proof"]] = dict(id=r["proof"],category="original",
                                          position=panel[name]["position"],played=r["played"])
            if name not in WINS and label.startswith("fixed"):
                a,b = [stable(batch[name+"."+arm]) for arm in ARMS]
                b["search"].pop("verification")
                require(dict(b,id=a["id"])==a,"Changed fixed search "+name)
        cases[name] = rows
    proofs = {}
    for result in invoke(godot,folder,"grade",list(checks.values())):
        key = result.pop("id")
        result.pop("follow",None)
        proofs[key] = result
    summary = {n:compare(n,cases[n],proofs) for n in CASES}
    replay = replay_differences(godot,folder,panel,cases)
    print("Replayed",replay)
    for name,item in summary.items(): print(name,item)
    followup = quarterly_followup(godot,folder/"quarterly",panel)
    require(protocol(godot,panel)==spec,"Inputs changed during grade")
    write_scorecard(folder/"scorecard.json",dict(protocol=spec,commits=commits,summary=summary,replay=replay,
                    quarterly_followup=followup,grader=digest(Path(__file__)),
                    reply_grader=digest(Path(GRADER[6:])),proofs=proofs,cases=cases))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

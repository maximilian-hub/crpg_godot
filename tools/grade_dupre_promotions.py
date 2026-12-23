"""After search, play the retained turn afresh and compare with the exhaustive census."""
import argparse
from pathlib import Path
from statistics import median

from dupre_supplement import GRADER, digest, invoke, move, read, require, save, sha
from grade_dupre_challenger import native
from grade_dupre_m4 import helper, write_scorecard
from run_dupre_challenger import stable
from run_dupre_promotions import ARMS, CASES, LIMITS, PROBE, SMALL, check, check_combined, commitment, protocol, schedule


def locked(godot,out,combined=False):
    panel = read(out/"panel.json")
    spec = read(out/"protocol.json")
    require(protocol(godot,panel,combined)==spec,"Changed inputs or build")
    oracle = read(out/"grade.out")
    require(sha(oracle)==read(out/"oracle.json")["results"],"Changed oracle")
    batches,commits = {},{}
    for label,ms,work in LIMITS:
        batch = schedule(panel,label,ms,work,combined)
        rows = read(out/label/"play.out")
        commits[label] = read(out/label/"commit.json")
        require(commits[label]==commitment(rows,batch),"Changed decisions "+label)
        (check_combined if combined else check)(rows,batch)
        batches[label] = {r["id"]:r for r in rows}
    require(commits["fixed1"]["stable"]==commits["fixed2"]["stable"],"Fixed work drift")
    return panel,spec,batches,commits,{r["id"]:r for r in oracle}


def evidence(godot,folder,panel,runs):
    tasks = {}
    for batch in runs.values():
        for key,r in batch.items():
            name = key.split(".")[0]
            a = r["played"]
            proof = sha([name,a])
            tasks[proof] = dict(id=proof,position=panel[name]["position"],played=a,category=name.split("_")[0])
    proofs = {r["id"]:r for r in invoke(godot,folder,"grade",list(tasks.values()))}
    race = [task for task in tasks.values() if task["category"]=="promotion"]
    save(folder/"race.json",dict(position=panel["promotion"]["position"]))
    save(folder/"actions.json",[native(t["played"]) for t in race])
    results = helper(godot,folder,"dupre_exam_challenges.gd","CHALLENGE ",
                     folder/"race.json",folder/"actions.json","race_control")
    for task in race:
        answer, = [r for r in results if r["action"]==native(task["played"])]
        proofs[task["id"]]["race"] = answer
    return proofs


def followups(godot,folder,panel,runs,proofs):
    tasks = []
    for label,ms,work in LIMITS:
        for key,row in runs[label].items():
            name,arm = key.split(".")
            a = row["played"]
            state = proofs[sha([name,a])].get("follow")
            if not state: continue
            # New search with the observed state. No forecast, answer or root score.
            tasks.append(dict(id=label+"."+key,arm=arm,position=state,depth=panel[name]["depth"],
                              ms=ms,work=work,staged=False,context=dict(seed=panel[name]["context"]["seed"],
                              settled_history=[state],own_actions=[a])))
    rows = invoke(godot,folder,"play",tasks,script=PROBE)
    check(rows,tasks)
    return {r["id"]:r for r in rows}


def route(a):
    return dict(native(a),choices=a["choices"])


def outcome(name,a,proof,second,oracle):
    if name in SMALL:
        board = oracle[name]
        require(a["color"]==board["side"],"Wrong actor")
        root, = [r for r in board["roots"] if r["action"]==route(a)]
        if name.startswith("escape"):
            return root["safe"] and proof["safety"]=="HOLD"
        return bool(root["winning"] and second and second["color"]==a["color"]==second["winner"]
                    and route(second) in root["wins"])
    if name.startswith("grant"):
        return bool(second and second["color"]==a["color"]==second["winner"] and
                    second["from"]==a["target"] and
                    dict(kind="movement_type_grant",owner=a["color"],option="knight") in a["choices"])
    if name in ("win44","race"):
        return proof.get("terminal")==a["color"] and proof["safety"]=="HOLD"
    if name=="promotion":
        return proof["safety"]=="HOLD" and proof["race"]["first_promotion_or_king_result"]==1
    # Only survival is established on ordinary boards.
    return proof["safety"]=="HOLD"


def decision(row):
    s = row["search"]
    return dict(move=move(row["played"]),played=row["played"],elapsed_us=row["elapsed_us"],
                promotion_work=s.get("promotion_work"),pair=s.get("pair"),**{k:s[k] for k in
                ("depth","attempted","stop","status","resolutions","line","value","execution_matches")})


def grade(godot,out,folder):
    panel,spec,runs,commits,oracle = locked(godot,out)
    folder.mkdir(parents=True)
    proofs = evidence(godot,folder,panel,runs)
    follows = followups(godot,folder,panel,runs,proofs)
    cases,summary = {},{}
    for name in CASES:
        rows = []
        for label,batch in runs.items():
            for arm in ARMS:
                key = name+"."+arm
                row = batch[key]
                a = row["played"]
                proof = sha([name,a])
                second = follows.get(label+"."+key)
                passed = outcome(name,a,proofs[proof],second and second["played"],oracle)
                rows.append(dict(trial=label,arm=arm,proof=proof,passed=passed,
                                 follow=decision(second) if second else None,**decision(row)))
            if label.startswith("fixed"):
                a,b = [stable(batch[name+"."+arm]) for arm in ARMS]
                work = b["search"].pop("promotion_work")
                if not work["choices"]:
                    require(dict(b,id=a["id"])==a,"Changed ordinary search "+name)
        cases[name] = rows
        summary[name] = {}
        for arm in ARMS:
            timed = [r for r in rows if r["trial"].startswith("seven") and r["arm"]==arm]
            summary[name][arm] = dict(passes=sum(r["passed"] for r in timed),
                                      median_us=median(r["elapsed_us"] for r in timed),
                                      moves=[r["move"] for r in timed])
        print(name,summary[name],flush=True)
    require(protocol(godot,panel)==spec,"Build changed during grading")
    write_scorecard(folder/"scorecard.json",dict(protocol=spec,commits=commits,summary=summary,oracle=oracle,
                    grader=digest(Path(__file__)),reply_grader=digest(Path(GRADER[6:])),
                    proofs={k:{f:v for f,v in p.items() if f not in ("follow","id")} for k,p in proofs.items()},
                    cases=cases))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

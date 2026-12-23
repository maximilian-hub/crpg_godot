"""Check the two actually executed moves arising from each shared search."""
import argparse
from pathlib import Path

from dupre_supplement import GRADER, digest, invoke, load_inputs, move, read, require, sha
from grade_dupre_challenger import LIVE, assess_original, check_replies, compact, control, originals
from grade_dupre_m4 import write_scorecard
from run_dupre_challenger import TRIALS, committed, play, requests
from run_dupre_pair_probe import PAIR, protocol, validate_pair


def ordinary(r):
    return dict(r,played=r.get("ordinary",r["played"]))


def both_policies(runs):
    return runs | {"ordinary_"+k:[ordinary(r) for r in rows] for k,rows in runs.items()}


def follow_turns(godot,folder,panel,runs,proofs):
    # Play each distinct retained position once per trial. The same probe
    # executes both answers if another comparison changes this action too.
    pending = {}
    for label,ms,work in TRIALS:
        for r in runs[label]:
            name = r["id"]
            for a in (r["played"],r.get("ordinary",r["played"])):
                proof = proofs[sha([name,a])]
                if "follow" not in proof: continue
                key = sha([label,name,a])
                ctx = dict(seed=panel[name]["context"]["seed"],settled_history=[proof["follow"]],own_actions=[a])
                pending[key] = dict(id=key,position=proof["follow"],context=ctx,ms=ms,work=work,
                                    depth=panel[name]["depth"],staged=False)
    if not pending: return {}
    folder.mkdir()
    rows = invoke(godot,folder,"play",list(pending.values()),script=PAIR)
    for r in rows: validate_pair(r,pending[r["id"]])
    return {r["id"]:r for r in rows}


def detail(r):
    row = compact(r)
    if "ordinary" in r:
        row.update(pair=r["search"]["pair"],ordinary=r["ordinary"],selection=row.pop("fallback_line"))
    return row


def finish_comparisons(godot,folder,panel,runs):
    # Finish each distinct interrupted horizon independently, without the
    # experimental handoff. The earlier scores must reproduce even when
    # another root eventually proves stronger than either member of the pair.
    groups = {}
    for batch in runs.values():
        for r in batch:
            if "ordinary" not in r: continue
            d = r["search"]["attempted"]
            groups.setdefault((r["id"],d),[]).append(r)
    if not groups: return {}
    batch = [dict(panel[name],id=f"{name}.{depth}",depth=depth,ms=-1,work=-1,staged=False)
             for name,depth in groups]
    results = {}
    for key,row in zip(groups,play(godot,folder,batch)):
        s = row["search"]
        require(s["status"]=="completed" and s["depth"]==key[1],"Did not finish horizon")
        checked = []
        for original in groups[key]:
            pair = original["search"]["pair"]
            for entry in (pair["prior"],pair["alternative"]):
                require(entry in s["root_rows"],"Unreproducible individual score")
                if entry not in checked: checked.append(entry)
            require(s["value"]>=pair["alternative"]["value"],"Inconsistent minimax result")
        results[row["id"]] = dict(checked=checked,**compact(row))
        print(row["id"],"complete",move(row["played"]),s["resolutions"],flush=True)
    return results


def grade(godot,out,folder):
    spec,playable,runs = committed(godot,out)
    panel = {p["id"]:p for p in playable}
    require(spec==protocol(godot,playable),"Changed selection code")
    for label,ms,work in TRIALS:
        for r,p in zip(runs[label],requests(playable,ms,work,False)): validate_pair(r,p)
    folder.mkdir(parents=True)
    complete = finish_comparisons(godot,folder/"uncapped",panel,runs)
    cases = {c["id"]:c for c in load_inputs(check_local=False)[0]["cases"]}
    live = read(LIVE)
    require(live["grader"]==digest(Path(GRADER[6:])) and
            all(live["build"][k]==spec["build"][k] for k in ("runtime","godot","host","lock")),"Changed reference")
    union = both_policies(runs)
    proofs = check_replies(godot,folder,panel,union,cases,live)
    print(len(proofs),"distinct decisions checked",flush=True)
    follows = follow_turns(godot,folder/"retained",panel,runs,proofs)
    probes = originals(godot,out/"original",folder,union)
    results = {name:[] for name in panel}
    for label,rows in runs.items():
        for row in rows:
            name = row["id"]
            entry = dict(trial=label,**detail(row))
            for policy,r in (("baseline",ordinary(row)),("candidate",row)):
                a = r["played"]
                key = sha([name,a])
                proof = proofs[key]
                result = dict(proof=key,move=move(a))
                if name in cases:
                    follow = follows.get(sha([label,name,a]))
                    if follow and policy=="baseline": follow = ordinary(follow)
                    result.update(control(cases[name],r,proof,follow))
                    if follow: result["follow"] = follow["played"]
                else:
                    result.update(assess_original(name,r,proof,probes))
                entry[policy] = result
            results[name].append(entry)
    require(spec==protocol(godot,playable),"Changed build while grading")
    report = dict(protocol=spec,live=digest(LIVE),grader=digest(Path(GRADER[6:])),reporter=digest(Path(__file__)),
                  commits={k:read(out/k/"commit.json") for k in runs},
                  replies={k:{n:v for n,v in proof.items() if n!="follow"} for k,proof in proofs.items()},
                  retained={k:detail(v) for k,v in follows.items()},uncapped=complete,probes=probes,cases=results)
    write_scorecard(folder/"scorecard.json",report)
    for name,rows in results.items():
        if any("pair" in r for r in rows):
            print(name,[(r["baseline"]["move"],r["candidate"]["move"]) for r in rows])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--report",type=Path,required=True)
    args = parser.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

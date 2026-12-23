"""After all five batches are locked, replay actual choices and score them offline."""
import argparse
import json
from pathlib import Path

from dupre_supplement import GRADER, digest, invoke, load_inputs, move, read, require, save, sha, summarize
from grade_dupre_m4 import helper, write_scorecard
from run_dupre_challenger import TRIALS, build, committed, play, requests
from run_dupre_planning_exam import source, engine

LIVE = Path("tools/dupre_supplement_baseline.json")


def native(a):
    return {k:a[k] for k in ("piece_id","from","target","kind","path")}


def compact(r):
    s = r["search"]
    out = {k:s[k] for k in ("status","stop","depth","attempted","nodes","leaves","resolutions","cutoffs",
                            "value","vetoes","eval_us","ordering_us","setup_us","legal","assumptions",
                            "execution_matches")}
    out.update(move=move(r["played"]), played=r["played"], elapsed_us=r["elapsed_us"],
               roots_started=len(s["last_iteration_started"]),
               complete_exact=sum(row["bound"] == "exact" for row in s["root_rows"]),
               iterations=[{k:v for k,v in it.items() if k not in ("hint_hits","hint_promotions")}
                           for it in s["iterations"]])
    if s["status"] not in ("completed","last_completed"):
        out["fallback_line"] = s["line"]
    return out


def control(c, r, proof, follow):
    # Only take the existing grader's actual move / prompt outcome. There is
    # no conversion from primary resolutions to live verification work.
    row = dict(played=r["played"], elapsed_us=r["elapsed_us"],
               performance=dict.fromkeys(("selected_status","unverified","work_units_started","covered_reply_count")))
    result = summarize(c, row, proof, follow)
    return {k:result[k] for k in ("passed","other_win") if k in result}


def check_replies(godot, folder, panel, runs, cases, live):
    checks = {}
    def add(name, action):
        key = sha([name,action])
        category = cases[name]["category"] if name in cases else "queen20" if name=="wraith42" else "original"
        checks[key] = dict(id=key, category=category, position=panel[name]["position"], played=action)
    for batch in runs.values():
        for r in batch:
            add(r["id"], r["played"])
    for batch in live["runs"].values():
        for r in batch:
            add(r["id"], r["path"])
    evidence = invoke(godot,folder,"grade",list(checks.values()))
    proofs = {e["id"]:{k:v for k,v in e.items() if k != "id"} for e in evidence}
    for batch in live["runs"].values():
        for r in batch:
            check = proofs[sha([r["id"],r["path"]])]
            require(r["proof"] == {k:v for k,v in check.items() if k!="follow"}, "Changed live proof "+r["id"])
    return proofs


def follow_turns(godot, folder, panel, runs, proofs, spec):
    # Each retained decision gets the same limits anew, just as in the live exam.
    result = {}
    for label,ms,work in TRIALS:
        pending = []
        for r in runs[label]:
            name, a = r["id"], r["played"]
            e = proofs[sha([name,a])]
            if "follow" in e:
                pending.append(dict(id=name, position=e["follow"], depth=panel[name]["depth"],
                                    context=dict(seed=panel[name]["context"]["seed"], settled_history=[e["follow"]],
                                                 own_actions=[a])))
        rows = play(godot, folder/label, requests(pending,ms,work,spec["staged"])) if pending else []
        result[label] = {r["id"]:r for r in rows}
    return result


def originals(godot, original, folder, runs,
              names=("promotion","quarterly100","cannon34","cannon158","wraith42")):
    # Same M4 rules probes, stripping only extra telemetry from the identity.
    outcomes = {}
    cases = [c for c in read(original/"frozen.json")["cases"] if c["frame"]]
    inputs = [dict(id=c["id"], side=c["side"], lines=[],
                   position=read(original/(c["id"]+".json"))["position"]) for c in cases]
    checks = invoke(godot,folder,"validate",inputs)
    for c,row in zip(cases,checks):
        recorded = source(c,archive_dir=None)["recorded"]
        require(recorded["color"] == c["side"] and row["legal"].count(native(recorded)) == 1,
                "Archived M1 action no longer legal "+c["id"])
    outcomes["legal_hashes"] = {row["id"]:sha(row["legal"]) for row in checks}
    for name in names:
        choices = {}
        for rows in runs.values():
            r = next(r for r in rows if r["id"] == name)
            for a in [r["played"]] + [it["line"][0] for it in r["search"]["iterations"]]:
                choices[sha(native(a))] = native(a)
        dest = folder/(name+".choices.json")
        save(dest,list(choices.values()))
        fixture = original/(name+".json")
        if name == "cannon158":
            fx = read(fixture)
            c = next(c for c in read(original/"frozen.json")["cases"] if c["id"] == name)
            fx["study"] = source(c,archive_dir=None)["grader"]
            study = folder/"cannon.study.json"
            save(study,fx)
            index = {key:engine(godot,folder,study,"previous-defense","--challenge="+json.dumps(m),
                                "--all-answers=on") for key,m in choices.items()}
        elif name == "wraith42":
            raw = engine(godot,folder,fixture,"audit","--reply-facts=on","--audit-choices="+str(dest))["audit"]
            index = {}
            for a in raw:
                require(not a["unsettled"], "Unsettled Wraith audit")
                compensated = (a["floor_witnesses"][1] == a["material_reply"] and not a.get("answer_unsettled",1)
                               and (a.get("answer_wins") or a.get("material_answer",{}).get("balance",-999) >= a["before"][2]))
                index[sha(native(a))] = dict(action=native(a), held=a["floor"][1] >= a["before"][1],
                                            compensated=bool(compensated), reply=a["floor_witnesses"][1])
        else:
            raw = helper(godot,folder,"dupre_exam_challenges.gd","CHALLENGE ",fixture,dest,
                         "race_control" if name == "promotion" else name)
            index = {sha(native(r["action"])):r for r in raw}
        require(set(index) == set(choices), "Missing original probe "+name)
        outcomes[name] = index
        save(folder/(name+".proofs.json"),index)
        print(name, len(index), "original probes", flush=True)
    return outcomes


def assess_original(name, r, proof, probes):
    a = r["played"]
    safe = proof["safety"] == "HOLD"
    if name in ("race","win44"):
        return dict(safe=safe and a["winner"]==a["color"])
    key = sha(native(a))
    check = probes[name][key]
    if name=="quarterly100":
        safe &= check["survive_to_impact"] == 1
    if name=="wraith42":
        return dict(safe=safe, original_probe=key, queen_held=check["held"],
                    material_compensation=check["compensated"])
    return dict(safe=safe, original_probe=key)


def grade(godot, out, folder):
    spec, playable, runs = committed(godot,out)
    folder.mkdir(parents=True)
    manifest, _ = load_inputs(check_local=False)
    cases = {c["id"]:c for c in manifest["cases"]}
    panel = {p["id"]:p for p in playable}
    live = read(LIVE)
    require(all(live["build"][k] == spec["build"][k] for k in ("runtime","godot","host","lock")),
            "Different incumbent build or panel")
    require(live["grader"] == digest(Path(GRADER[6:])), "Different grader")
    proofs = check_replies(godot,folder,panel,runs,cases,live)
    print(len(proofs), "distinct roots checked, incumbent proofs reproduced", flush=True)
    follows = follow_turns(godot,folder,panel,runs,proofs,spec)
    probes = originals(godot,out/"original",folder,runs)
    results = {name:[] for name in panel}
    for label,rows in runs.items():
        for r in rows:
            name = r["id"]
            key = sha([name,r["played"]])
            proof = proofs[key]
            entry = dict(trial=label, proof=key, **compact(r))
            if name in cases:
                follow = follows[label].get(name)
                entry.update(control(cases[name],r,proof,follow))
                if follow: entry["follow"] = compact(follow)
            else:
                entry.update(assess_original(name,r,proof,probes))
            results[name].append(entry)
    require(build(godot)==spec["build"], "Changed runtime")
    report = dict(protocol=spec, live=digest(LIVE), grader=digest(Path(GRADER[6:])),
                  reporter=digest(Path(__file__)), commits={k:read(out/k/"commit.json") for k in runs},
                  replies={k:{n:v for n,v in proof.items() if n!="follow"} for k,proof in proofs.items()},
                  probes=probes,cases=results)
    write_scorecard(folder/"scorecard.json",report)
    for name,rows in results.items():
        print(name, [(r["move"],r["depth"],r.get("passed",r.get("safe"))) for r in rows[2:]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True,help="Completed decision directory")
    parser.add_argument("--report",type=Path,required=True,help="New grader output directory")
    args = parser.parse_args()
    grade(args.godot,args.out.resolve(),args.report.resolve())

"""Resolve the grant failure, missing full-length defenses and the deadline substitute."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation
from dupre_proofs import goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from dupre_transfer_defense import PROOF, choices, conditions
from find_dupre_plans import opposite
from run_dupre_wraith_targets import integers
from time_dupre_transfer import ROOT, TIMED, initial, inspect, panels, CACHE, TESTED

SPEC = ROOT/"resistance.json"
SCRIPT = ROOT/"grant.gd"
REPORT = ROOT/"resistance-results.json"


def questions(godot,folder,out):
    sealed = read(TIMED)
    package = CACHE/read(TESTED)["release"]
    compare(digest(folder/"defense"/PROOF),sealed["review"])
    data = panels()
    trials = initial(folder,inspect(folder,7,package),data)
    groups,lookup = conditions(data,trials)
    compare(lookup,read(folder/"defense"/PROOF)["lookup"])
    questions = {}
    p = data["grant.0"]["position"]
    reply, = integers(group(godot,out/"options",[dict(id="grant.0",position=p)],resource(SCRIPT)))
    grants = {}
    for row in reply["actions"]:
        key = notation(row["move"])
        require(key not in grants,"Ambiguous route")
        opts = [item["answer"] for item in row["options"]]
        grants[key] = dict(options=opts,policy=row.get("policy",""))
        for item in row["options"]:
            label = key+("/"+item["answer"] if item["answer"] else "")
            pos = item["position"]
            compare("white",pos["current_turn"])
            questions["grant.0/"+label] = goal(pos,"black",True,4)
    missing = {}
    for tag,c in groups.items():
        answers = sealed["decisions"][tag]["alternatives"]
        if not answers and not c["line"]:
            compare("dev.297",c["id"])
            questions["emergency"] = goal(c["after"],opposite(c["before"]["current_turn"]),False,c["depth"]-1)
        elif not any(t[1]=="candidate" for t in answers):
            missing[tag] = c
    db = choices(godot,missing,out)
    for tag,c in missing.items():
        rows = db.get(tag+".answers",[])
        compare([t[0] for t in sealed["decisions"][tag]["alternatives"]],[notation(r["move"]) for r in rows])
        for i,r in enumerate(rows):
            label = c["id"]+"/"+str(i)+"/"+notation(r["move"])
            questions[label] = goal(r["position"],c["before"]["current_turn"],True,c["depth"]-3)
    return questions,grants


def probe(godot,finder,folder,out):
    out.mkdir()
    tests,grants = questions(godot,folder,out)
    results = propose(finder,tests)
    failed = {k:goal(t["position"],opposite(t["side"]),False,t["depth"]) for k,t in tests.items()
              if results[k]["status"]!="candidate" and k.startswith("grant.0/")}
    if failed:
        tests.update(failed)
        results.update(propose(finder,failed))
    accepted = {k:v for k,v in results.items() if v["status"]=="candidate"}
    print("Replaying",len(accepted),"of",len(tests),flush=True)
    trees = verified(godot,out/"oracle",{k:tests[k] for k in accepted},accepted)
    summary = {}
    for k,t in tests.items():
        tag = k.split("/")[0]
        outcome = ("win" if t["win"] else "survive") if k in trees else "unknown"
        summary.setdefault(tag,Counter())[outcome] += 1
    report = dict(protocol=digest(SPEC),oracle=digest(SCRIPT),script=digest(Path(__file__)),player=digest(TIMED),
                  inputs=sha(tests),summary=summary,grants=grants,trees=trees,
                  unresolved={k:v for k,v in results.items() if k not in trees})
    save(out/REPORT.name,report)
    print(summary)
    for k,v in trees.items():
        if k.startswith("grant.0/") and v["win"]: print(k,grants[k.split("/")[1]])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","finder","folder","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    probe(*(getattr(args,k).resolve() for k in keys))

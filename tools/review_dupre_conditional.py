"""Compare equal-budget response policies on every public input in the match series."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path

import build_dupre_conditional as trial
import check_dupre_conditional as lab
from check_dupre_native import compare
from check_dupre_raise import notation
from dupre_forcing import clean
from dupre_grants import primary
from dupre_proofs import goal
from dupre_supplement import digest, read, require, sha
import review_dupre_advanced_chances as screen
from review_dupre_forcing import observed
from time_dupre_advanced_regular import stamp

BASE = trial.ROOT/"conditional-checked.json"


def derived():
    """Keep single-owner controls distinct from the real games."""
    result = {}
    for test in lab.cases():
        side,p = test["id"],deepcopy(test["position"])
        rival, = [v for v in p["pieces"] if v["color"]!=side and v["type"]=="necromancer_king"]
        rival.update(type="classic_king",max_hp=1,current_hp=1,current_cooldown=0)
        result["single-"+side] = goal(p,side,True,3,limit=4096)
    return result


def handoff(godot,out,jobs,winners):
    requests,expected = [],{}
    for k,r in winners.items():
        for i,a in enumerate(r["answers"]):
            label = f"{k}.{i}"
            args = {} if a["prior"] is None else {"rival":notation(a["prior"])}
            expected[label] = k,a
            requests.append(dict(id=label,auto=False,balanced=True,position=jobs[k]["position"],**args))
    if not requests: return {}
    version,actual = lab.run(godot,out,requests)
    ref = read(BASE)
    compare({k:ref[k] for k in version},version)
    results = {}
    for row in actual:
        key,p = expected[row["id"]]
        expected_attack = {k:v for k,v in winners[key].items() if k!="route"}
        compare([expected_attack,primary(winners[key]["route"])],[row["attack"],primary(row["move"])])
        prior = [] if p["prior"] is None else [["raise_dead",notation(p["prior"])]]
        compare(prior+[["raise_dead",notation(p["target"])]],row["picks"])
        results[row["id"]] = dict(after=sha(clean(row["after"])),choices=row["picks"])
    return results


def review(godot,out,root,series,reset):
    compare(digest(BASE),digest(out/BASE.name))
    label = ("reset-" if reset else "")+series
    if series=="single":
        require(not reset,"Control has no reset version")
        jobs,games,source = derived(),{},digest(lab.REFERENCE)
    else:
        source,boards,games = screen.positions(root,series,reset)
        jobs = screen.requests(boards,games,3,4096)
    version = trial.binary(out,"checks",godot)
    compare(version,{k:read(BASE)[k] for k in version})
    modes = {}
    for name in ("ordinary","plan"):
        rows = {}
        keys = list(jobs)
        for i in range(0,len(keys),768):
            group = {k:jobs[k] for k in keys[i:i+768]}
            rows.update(lab.probe(out,group,name))
        compare(keys,list(rows))
        counts = dict(Counter(r["status"] for r in rows.values()))
        proof = lab.verify(godot,out,jobs,rows)
        if series=="single" and name=="plan": compare(set(jobs),set(proof))
        print(label,name,len(rows),counts,flush=True)
        modes[name] = dict(counts=counts,work=sum(r["work"] for r in rows.values()),
                           audit=sum(r["replay"] for r in rows.values()),proofs=proof,all=sha(rows))
    winners = {k:rows[k] for k in modes["plan"]["proofs"]}
    used = handoff(godot,out,jobs,winners)
    occurrences = {}
    for tag,g in games.items():
        for i,t in enumerate(g):
            k = t["board"]
            outcomes = {m:data["proofs"][k]["first"] for m,data in modes.items() if k in data["proofs"]}
            if not outcomes: continue
            occurrences[f"{tag}/{i+1}"] = dict(board=k,player=t["player"],actual=t["move"],policy=outcomes,
                                               by_three=observed(g,i,3),book=t["book"])
    summary = dict(series=series,reset=reset,release=version,regression=digest(BASE),study=digest(Path(__file__)),
                   input_code=digest(Path(screen.__file__)),verifier=digest(Path(lab.__file__)),source=source,
                   jobs=sha(jobs),n=len(jobs),modes=modes,occurrences=occurrences,live=used)
    stamp(out/f"response-{label}.json",summary,True)
    print(label,len(used),"real responses",len(occurrences),"actual turns",flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out","root"):
        p.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    p.add_argument("--series",nargs="+",required=True,choices=("single","mirrors","games","regular","quiet"))
    p.add_argument("--reset",action="store_true")
    cfg = p.parse_args()
    for series in cfg.series: review(cfg.godot,cfg.out,cfg.root,series,cfg.reset)

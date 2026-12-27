"""Run counterfactual searches on every actual intervention in the visit trial."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_loops import ROOT
from check_dupre_combined_clock import match
from check_dupre_loop_pairs import ARCHIVE as GAMES
from check_dupre_loops import ARCHIVE as PRIOR,representatives
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import replay
from dupre_lab_play import replay as certificates
from dupre_loops import compare_decisions,counts,history,signature
from dupre_match_safety import first,risks
from dupre_pace import TARGETS
from dupre_supplement import digest,read,save,sha
from play_dupre_loop_pairs import player
from play_dupre_pairs import PACE,restore
from review_dupre_alternatives import challenge,identity,original
from review_dupre_development import one_earlier
from run_dupre_wraith_targets import integers

PLAN = ROOT/"outcomes.json"
ARCHIVE = ROOT/"outcomes-checked.json"


def intervened(study,played):
    seal = study["series"]
    compare(seal,read(played/"series.json"))
    for k,expected in seal["games"].items():
        job, = read(played/k/"in.json")
        info,turns = restore(played,k,job)
        compare(expected,info)
        affected = []
        for i,t,q,probe in history(turns,TARGETS[PACE],live=True):
            if q==probe: continue
            affected.append(i+1)
            yield k+"/"+str(i+1),turns[i-1]["settled"] if i else job["position"],t,q,probe
        compare(study["comparisons"][k]["affected"],affected)


def replay_pair(godot,folder,book,trial,played,study):
    base,_,_ = players(book)
    rows,skipped,results,starts,actual = {},{},{},{},{}
    traces,lines,trees,short = {},{},{},{}
    for key,p,t,q,probe in intervened(study,played):
        if t["actual"]!="worker":
            skipped[key] = t["reason"]
            continue
        a, = run(base,[q])
        b, = run(trial/"engine",[probe])
        match(t["public"],t,TARGETS[PACE],b,short)
        pair = compare_decisions(probe,a,b,lines)
        traces[key] = [sha(q),sha(probe),sha(a),sha(b)]
        for arm,r in zip(pair,(a,b)):
            if r["verification"]!="none": trees[key+"/"+arm] = t["public"],r
            if r["verification"]=="reply_win": short[key+"/"+arm] = t["public"],r
            if a["line"][0]!=b["line"][0]:
                code = pair[arm]["board"]
                task = dict(id=code,position=p,moves=[r["line"][0]],cost=50)
                # The hash used for the response id contains the public
                # root. Do not silently merge two different real states.
                compare(starts.setdefault(code,task),task)
        if a["line"][0]!=b["line"][0]:
            actual[key] = p,t,0
        rows[key] = dict(actor=p["current_turn"],position=signature(t["public"]),samples=[key],
                         visits=len(probe["tried"]),players=pair,clock=t["forecast"]["stop"]=="clock")
    compare(study["totals"]["affected"][1],len(rows)+len(skipped))
    proofs = prove(godot,folder/"trees",trees)
    checked = certificates(godot,folder,short,{})
    (folder/"lines").mkdir()
    evidence = replay(godot,folder/"lines",lines)
    facts,coverage,after = first(godot,folder,starts)
    (folder/"actual").mkdir()
    played_facts,actual_coverage = risks(godot,folder/"actual",actual)
    deviations = []
    for key,(_,t,_) in actual.items():
        a,b = rows[key]["players"].values()
        for item in (a,b): item["risks"] = facts[item["board"]]
        if after[b["board"]]!=t["settled"]:
            deviations.append(dict(key=key,expected=sha(after[b["board"]]),actual=sha(t["settled"]),
                                    forecast=b["risks"],submitted=played_facts[key]))
            b.update(board=sha([key,t["played"]]),risks=played_facts[key])
            after[b["board"]] = t["settled"]
        else: compare(b["risks"],played_facts[key])
    changes = representatives(rows)
    seen = set(read(PRIOR)["changed"])
    for k,c in changes.items():
        c["earlier"] = k in seen
        c["players"] = {arm:dict(v) for arm,v in c["players"].items()}
        for item in c["players"].values():
            result = after[item["board"]]
            item["board"] = sha(result)
            results[item["board"]] = result
    meta = dict(requests=sha(traces),proofs=sha(proofs),short=checked,replay=evidence,skipped=skipped,
                actual=actual_coverage,safety=coverage,disagreements=deviations,positions=sha(results))
    return rows,changes,results,meta


def review(godot,book,trial,played,out):
    study = read(GAMES)
    builds = player(book,trial)
    compare(study["header"]["version"],builds)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        cases,pairs,boards,meta = replay_pair(godot,Path(tmp),book,trial,played,study)
    summary = counts(cases.values())
    print("Selected",summary,"distinct pairs",len(pairs),flush=True)
    save(out/"positions.json",boards)
    response = challenge(godot,players(book)[0],out,pairs,boards,original,"experiment")
    for tag,c in pairs.items():
        results = response["comparisons"][tag]
        # The scores after one submitted move have their own distance
        # origin. Back up a terminal score before checking the root.
        if c["players"]["prior"]["depth"]!=c["players"]["experiment"]["depth"]:
            for arm,model in c["players"].items():
                if model["depth"] not in (6,7) or model["value"] is None: continue
                value = results[arm]["values"][model["depth"]-6]
                if not any(v["key"] in c["samples"] for v in meta["disagreements"]):
                    compare(integers(model["value"]),one_earlier(value),tag)
            c["seventh"] = {arm:one_earlier(result["values"][1]) for arm,result in results.items()}
    prior = sum(t["earlier"] for t in pairs.values())
    record = dict(identity=identity(GAMES,PLAN),driver=digest(Path(__file__)),original=digest(PRIOR),
                  tests=cases,changed=pairs,earlier=prior,summary=summary,opposition=response,**meta)
    save(out/ARCHIVE.name,record)
    print(response["summary"],"already tested",prior)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","trial","played","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    review(*(getattr(args,k).resolve() for k in paths))

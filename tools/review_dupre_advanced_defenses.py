"""Resolve immediate dangers from the actual board. Trace the last four moves of each decisive duel."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import analyze,layout,verify
from check_dupre_native import compare
from dupre_advanced_arena import SIDES,batch
from dupre_grants import name
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from prove_dupre_pairs import change,opposite
from time_dupre_advanced import DUELS, SERIES

# A two-action question includes the alarm-producing decision itself. All
# choices, including those assigned to the opposing player, stay in the tree.
WINDOW = 4
LIMIT = 2_000_000


def requests(played,graded,arm,*,track_games=False):
    # A separate regular-player study can use the same proof window without
    # changing which series are part of the two native releases' qualification.
    track_games = track_games or arm in DUELS
    record = graded/(arm+"-checked.json")
    grade = read(record)
    report = read(played/"complete.json")
    summary = read(graded/"rows.json")
    compare([arm,grade["inputs"],grade["verified"]],[grade["series"],sha(report),sha(summary)])
    compare(grade["arena"],read(played/"arena.json"))
    alerts = grade["challenges"]
    compare(set(alerts),{k for k,r in summary.items() if r["missed"] or not r["safe"] or not r["timely"]})
    tests,risks,ends = {},{},{}
    def submit(p,target,depth):
        item = goal(p,target,True,depth,limit=LIMIT)
        key = sha(item)
        compare(item,tests.setdefault(key,item))
        return key
    for tag,stamp in report["marks"].items():
        if not track_games and not any(k.startswith(tag+"/") for k in alerts): continue
        jobs = read(played/tag/"in.json")
        receipt,rows = batch(played,tag,jobs)
        compare(stamp,receipt)
        for q,r in zip(jobs,rows):
            turns = r["turns"]
            last = turns[-1]["settled"]["battle"]
            track = track_games and last["over"] and last["result"] in SIDES
            p = q["position"]
            for i,t in enumerate(turns,1):
                k = tag+"/"+t["id"]
                s = summary[k]
                compare([sha(t["played"]),p["current_turn"],t["engine"]],[s["action"],s["side"],s["player"]])
                row = dict(player=s["player"],side=s["side"],move=s["move"],number=i,case=q["id"],
                           pace=s["pace"],choices=s["choices"],depth=s["depth"],proof=s["proof"])
                if k in alerts:
                    a = alerts[k]
                    compare([sha(p),t["played"]],[a["board"],a["action"]])
                    test = submit(p,opposite(s["side"]),2) if a["result"] and not s["safe"] else ""
                    risks[k] = dict(row,test=test,missed=s["missed"],timely=s["timely"])
                if track and i+WINDOW>len(turns):
                    target = last["result"]
                    key = submit(p,target,len(turns)+1-i)
                    ends.setdefault(tag,[]).append(dict(row,test=key,winner=target))
                p = t["settled"]
    compare(set(alerts),set(risks))
    if track_games:
        compare({k for k,r in grade["results"]["games"].items() if r["winner"] in SIDES},set(ends))
    return digest(record),tests,risks,ends


def resolve(godot,trial,folder,tests):
    results = {}
    counts = Counter()
    # Preserve exact verdicts, both kinds of proof and aggregate game replay
    # work. Working out which move was first reversible requires both sides.
    keys = sorted(tests,key=lambda k:tests[k]["depth"])
    for i in range(0,len(keys),32):
        jobs = {k:tests[k] for k in keys[i:i+32]}
        answers = analyze(trial/"analysis",jobs)
        compare(answers,analyze(trial/"instrumented",jobs))
        with TemporaryDirectory(dir=folder) as tmp:
            proofs = verify(godot,Path(tmp)/"proofs",jobs,answers)
        for k,a in answers.items():
            job = tests[k]
            row = results[k] = dict(board=sha(job["position"]),target=job["side"],depth=job["depth"],
                                    status=a["status"],work=a["work"])
            if a["status"] in ("limit","unsupported"):
                require(k not in proofs,"Incomplete proof")
                row["status"] = "open"
                continue
            proof = proofs[k]
            s = proof["summary"]
            compare(row["board"],proof["board"])
            compare(a["status"]=="won",proof["win"])
            row.update(player=proof["side"],tree=sha(proof),actions=s["actions"],
                       prompts=s["prompts"],leaves=s["leaves"],latest=s["latest"])
            for f in ("actions","prompts","leaves"): counts[f] += s[f]
            if proof["side"]==job["position"]["current_turn"]:
                first, = s["roots"]
                row["first"] = name(first["action"])
        print("Replayed",len(results),"/",len(tests),counts,flush=True)
    return results,counts


def evaluate(risks,ends,results):
    verdicts,windows = Counter(),Counter()
    for r in risks.values():
        verdict = ({"won":"forced_loss","survives":"escape","open":"open"}[results[r["test"]]["status"]]
                   if r["test"] else "timing_or_missed")
        r["status"] = verdict
        verdicts[r["player"]+"."+verdict] += 1
    for line in ends.values():
        after = "won"
        for turn in reversed(line):
            prior = results[turn["test"]]
            before = prior["status"]
            kind = change(before,after)
            turn.update(before=before,after=after,change=kind)
            if kind in ("released","exposed") and "first" in prior: turn["alternative"] = prior["first"]
            windows[turn["player"]+"."+kind] += 1
            after = before
    return verdicts,windows


def review(godot,finder,trial,source,out,arms):
    build = layout(finder,trial)
    out.mkdir(exist_ok=True)
    tests,record,risks,ends = {},{},{},{}
    for arm in arms:
        d,jobs,alerts,games = requests(source/("play-"+arm),source/("grade-"+arm),arm)
        record[arm] = d
        for k,v in jobs.items(): compare(v,tests.setdefault(k,v))
        risks.update({arm+"/"+k:v for k,v in alerts.items()})
        require(set(ends).isdisjoint(games),"Duplicate game identifier")
        ends.update(games)
    results,counts = resolve(godot,trial,out,tests)
    danger,earlier = evaluate(risks,ends,results)
    save(out/"defenses-checked.json",dict(script=digest(Path(__file__)),analysis=build["version"],
         window=WINDOW,limit=LIMIT,inputs=record,danger=danger,earlier=earlier,alerts=risks,games=ends,
         replay=counts,results=results))
    print("Decisions",len(risks),"decisive games",len(ends),danger,earlier,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","finder","trial","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--series",nargs="+",choices=SERIES,default=SERIES)
    args = cli.parse_args()
    review(*(getattr(args,k).resolve() for k in keys),args.series)

"""Run the capped forcing search against whole match logs. A miss is never a defense."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from check_dupre_native import compare
import dupre_forcing as force
from dupre_grants import primary
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_chances as chances
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp


def inputs(root,series,reset,config):
    require(series in config["repeat" if reset else "series"],"Unknown series")
    source,boards,games = chances.positions(root,series,reset)
    scores = read(root/("grade-"+series)/"rows.json")
    for tag,line in games.items():
        game, = integers(read(root/("play-"+series)/tag/"out.json"))
        compare(len(line),len(game["turns"]))
        for row,item in zip(line,game["turns"]):
            k = tag+"/"+item["id"]
            s = scores[k]
            compare([s["move"],s["action"],s["player"]],[row["move"],sha(item["played"]),row["player"]])
            row.update(route=item["played"],score=s.get("score"),depth=s.get("depth"),work=s.get("work"),
                       reported=s.get("proof",""),key=k)
    jobs = {k:force.schedule(config,boards[k]) for k in sorted({t["board"] for g in games.values() for t in g})}
    return source,games,jobs


def run_blocks(godot,out,folder,signature,jobs):
    cache = folder/"blocks"
    cache.mkdir(parents=True,exist_ok=True)
    records = {}
    for group in chances.blocks(jobs):
        key = sha([signature,group])
        path = cache/(key+".json")
        if not path.exists():
            rows = force.probe(out/"probe",group)
            for r in rows.values():
                require(r["status"] in ("unknown","limit","candidate"),"Unresolved probe status "+r["status"])
            checks = force.certify(godot,folder,group,rows)
            for k,r in rows.items():
                r.pop("tokens")
                if k in checks: r["proof"] = checks[k]
            save(path,dict(key=key,answers=rows,check=sha(rows)))
        saved = read(path)
        answers = saved["answers"]
        compare([key,sha(answers),list(group)],[saved["key"],saved["check"],list(answers)])
        for k,v in answers.items():
            compare(v["status"]=="candidate","proof" in v)
            if "proof" in v:
                require(0 < v["proof"]["latest"] <= v["attempts"][-1]["depth"],"Invalid proof length")
        records.update(answers)
        print("Checked",len(records),"/",len(jobs),"wins",sum("proof" in v for v in records.values()),flush=True)
    compare(set(jobs),set(records))
    return records


def observed(line,start,latest):
    """Do not give credit for an unfinished position or blame a player for censoring."""
    require(0 <= start < len(line) and latest > 0,"Invalid horizon")
    side = line[start]["side"]
    remaining = len(line)-start
    end = line[-1]["winner"]
    if remaining <= latest:
        if not end: return "censored" if remaining < latest else "live"
        return "won" if end == side else "other"
    return "live"


def opportunities(games,records):
    events = {}
    for tag,line in games.items():
        for i,t in enumerate(line):
            r = records[t["board"]]
            if "proof" not in r: continue
            proof = r["proof"]
            same = primary(t["route"]) == primary(proof["action"])
            score = t["score"]
            outcome = observed(line,i,proof["latest"])
            key = t["key"]
            require(key not in events,"Duplicated decision")
            events[key] = dict(tag=tag,index=i+1,panel=t["panel"],player=t["player"],side=t["side"],
                               board=t["board"],played=t["move"],first=proof["first"],same_route=same,
                               prompt=bool(t["choices"]),other=t["other"],observed=outcome,
                               steps=proof["latest"],book=t["book"],timely=t["timely"],fallback=t["fallback"],
                               score=score,forecast=score is not None and score>=999900,
                               depth=t["depth"],reported=t["reported"],work=r["work"])
    return events


def counts(games,events,records):
    players = defaultdict(Counter)
    seen = defaultdict(set)
    wins = defaultdict(set)
    for tag,line in games.items():
        for t in line:
            label = t["panel"]+"/"+t["player"]
            seen[label].add(tag)
            count = players[label]
            count["turns"] += 1
            k = t["key"]
            if k not in events: continue
            e = events[k]
            wins[label].add(tag)
            count["found"] += 1
            count["same"] += e["same_route"]
            count["prompt"] += e["prompt"]
            count["through_3"] += e["steps"] <= 3
            count["after_7"] += e["steps"] > 7
            count["after_9"] += e["steps"] > 9
            count["without_forecast"] += e["score"] is not None and not e["forecast"]
            count[e["observed"]] += 1
    for label,c in players.items():
        c.update(games=len(seen[label]),with_win=len(wins[label]))
    steps = defaultdict(Counter)
    stats,deadlines,checks = Counter(),Counter(),Counter()
    for r in records.values():
        stats[r["status"]] += 1
        stats["work"] += r["work"]
        for a in r["attempts"]:
            step = steps[str(a["depth"])]
            step["tries"] += 1
            step[a["status"]] += 1
            for k in ("work","nodes","hits","prompts","examined","excluded"): step[k] += a[k]
        if "proof" in r:
            p = r["proof"]
            deadlines[str(p["latest"])] += 1
            for k in ("actions","leaves","prompts"): checks[k] += p[k]
    return dict(games=len(games),boards=len(records),turns=sum(map(len,games.values())),
                stats=dict(stats),steps={k:dict(v) for k,v in steps.items()},
                deadlines=dict(deadlines),checks=dict(checks),players={k:dict(v) for k,v in players.items()})


def review(godot,out,root,series,reset):
    version = force.build(godot,out)
    control = out/"controls.json"
    compare(digest(control),digest(force.ROOT/control.name))
    controls = read(control)
    compare(version,{k:controls[k] for k in version})
    source,games,jobs = inputs(root,series,reset,force.settings())
    signature = dict(version,controls=digest(control),source=source,series=series,reset=reset,
                     inputs=digest(Path(chances.__file__)),jobs=sha(jobs))
    label = ("reset-" if reset else "")+series
    folder = out/label
    records = run_blocks(godot,out,folder,signature,jobs)
    events = opportunities(games,records)
    summary = counts(games,events,records)
    proofs = {k:r["proof"] for k,r in records.items() if "proof" in r}
    evidence = dict(signature,driver=digest(Path(__file__)),summary=summary,events=events,
                    checked=sha(records),proofs=proofs)
    stamp(out/(label+"-checked.json"),evidence,True)
    print(label,summary["boards"],dict(summary["stats"]),dict(summary["deadlines"]),dict(summary["checks"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot","out","root"): parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--series",nargs="+",required=True)
    parser.add_argument("--reset",action="store_true")
    args = parser.parse_args()
    for series in args.series:
        review(args.godot.resolve(),args.out.resolve(),args.root.resolve(),series,args.reset)

"""Apply the pinned tactical and timing comparison to actual Advanced and Openings decisions."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_native import compare
import check_dupre_wider as wider
from dupre_advanced_live import clean
from dupre_engine_cases import group,resource
import dupre_gain_wide as gain
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced import HISTORICAL,MODES,ROOT,VERSIONS,sealed
from time_dupre_wider import BATCHES,roster

ARCHIVE = ROOT/"gain-checked.json"
SERIES = ("pinned","clock")
ARMS = tuple(v+"/"+m for v in VERSIONS for m in MODES)


def controls(godot,build,folder,referee):
    old = read(HISTORICAL)
    compare(old["inputs"]["build"]["binary"],digest(referee/"checks"))
    for path in (gain.ORACLE,Path(gain.__file__),Path(wider.__file__)):
        compare(old["script"][path.name],digest(path))
    population,items = roster(godot,folder/"population",referee)
    # Even unsupported boards stay in the historical denominator.
    compare(old["inputs"]["positions"],population)
    trial,active = roster(godot,folder/"candidate",build/"engine")
    compare(items,active)
    for k in ("digest","groups","supported","unsupported"): compare(population[k],trial[k])
    compare(11,len(items))
    return old,items


def collect(godot,book,table,build,package,direct,root,items):
    moves = {(a,b):{} for a in ARMS for b in BATCHES}
    inputs = {}
    for series in SERIES:
        file = root/("grade-"+series)/(series+"-checked.json")
        data = read(file)
        counted = []
        def observe(tag,jobs,records):
            cycle,player,mode,_ = tag.split("-")
            sample = moves[player+"/"+mode,BATCHES[int(cycle[-1])-1]]
            for job,r in zip(jobs,records):
                k = job["id"]
                if k not in items: continue
                t, = r["turns"]
                row = data["rows"][tag+"/"+t["id"]]
                compare([player,mode,k,False,t["commit_us"],sha(t["played"])],
                        [row[f] for f in ("player","pace","case","book","us","action")])
                require(k not in sample and not t["details"]["book"],"Duplicate or advised decision")
                compare(clean(items[k]["position"]),clean(job["position"]))
                sample[k] = t
                counted.append(k)
        _,stamp = sealed(godot,book,table,build,package,direct,root/("play-"+series),series,observer=observe)
        compare([data["verified"],data["inputs"]],[sha(data["rows"]),sha(stamp)])
        compare(36 if series=="pinned" else 96,len(counted))
        inputs[series] = digest(file)
    for sample in moves.values(): compare(set(items),set(sample))
    return moves,inputs


def decisions(godot,out,items,moves,old):
    """Apply each submitted move once in the original rules referee."""
    tasks,refs = {},gain.historical(items)
    for k,h in refs.items():
        prior = old["boards"]["decisions"][k]
        for attr in h: compare(prior[attr],h[attr])
        h["events"] = {a:prior["events"][a] for a in (gain.REFERENCE,"live")}
        for a in ARMS:
            ids = []
            for b in BATCHES:
                played = moves[a,b][k]["played"]
                tag = sha([k,played])
                ids.append(tag)
                tasks[tag] = dict(id=tag,position=items[k]["position"],played=played)
            h["events"][a] = ids
    observations = integers(group(godot,out/"replies",list(tasks.values()),resource(gain.ORACLE)))
    compare(list(tasks),[r["id"] for r in observations])
    cases,boards = {},{}
    for r in observations:
        tag = r["id"]
        event,p = r["played"],r["public"]
        compare(tasks[tag]["played"],event)
        compare(dict(r["settled"],random_states=p["random_states"]),p)
        require(r["winner"] or r["replies"],"Missing immediate reply check")
        boards[tag] = p
        cases[tag] = dict(id=tag,move=event,board=sha(p),name=gain.label(event),worst=r["worst"],
                          actor=r["actor"],winner=r["winner"],sample=sha(r["replies"]),replies=len(r["replies"]))
    for k,h in refs.items():
        for a in ARMS:
            for b,tag in zip(BATCHES,h["events"][a]):
                compare(clean(boards[tag]),clean(moves[a,b][k]["settled"]))
    return refs,cases,boards


def metrics(history,events,records,groups):
    result = {}
    for a in ARMS:
        rows = {k:gain.score_arm(k,a,events,t,records) for k,t in history.items()}
        trials = [r for row in rows.values() for r in row["trials"]]
        compare(33,len(trials))
        result[a] = dict(rows=rows,trials=len(trials),groups={k:gain.aggregate(names,rows) for k,names in groups.items()},
                         failures=Counter(f for r in trials for f in r["flags"]),
                         total_us=sum(t["commit"] for t in trials))
    return result


def check(godot,book,table,build,package,direct,root,referee,out):
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        old,items = controls(godot,build,folder,referee)
        moves,inputs = collect(godot,book,table,build,package,direct,root,items)
        history,events,boards = decisions(godot,folder,items,moves,old)
        print("Unique submissions",len(events),flush=True)
        # The graded trials already verified the two workers and their
        # deliveries. Only ask the original referee to score the child boards.
        evidence = wider.referee(godot,referee,folder,dict(events=events),items,{},boards)
    archived = old["boards"]["events"]
    for k in set(events)&set(archived):
        for field,value in events[k].items(): compare(archived[k][field],value,k+"/"+field)
    groups = old["inputs"]["positions"]["groups"]
    results = metrics(history,dict(archived,**events),moves,groups)
    save(out/ARCHIVE.name,dict(inputs=inputs,version=digest(HISTORICAL),script=digest(Path(__file__)),
                 release=package.name,referee=digest(referee/"checks"),checked=evidence,
                 history=history,events=events,results=results))
    for k,r in results.items():
        print(k,r["failures"],[v["matched"].get("ratio") for v in r["groups"].values()],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    required = ("godot","book","table","build","package","direct","root","referee","out")
    for key in required: cli.add_argument("--"+key,type=Path,required=True)
    options = cli.parse_args()
    check(*(getattr(options,k).resolve() for k in required))

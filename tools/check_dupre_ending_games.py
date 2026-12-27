"""Check solved games through actual commitment, every promotion and last capture."""
import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_book_play import note,question,review
from check_dupre_ending_trial import batches,inspect
from check_dupre_endings import value
from check_dupre_grant_clock import submitted
from check_dupre_native import compare
from check_dupre_pairs import timing
from dupre_match_safety import risks
from dupre_pace import TARGETS
from dupre_supplement import digest,read,require,save,sha
from play_dupre_ending_trial import LOOKUP,MODES,PREVIOUS,collect,setup
from run_dupre_deeper_timed import committed
from run_dupre_wraith_worker import check_row
from solve_dupre_endings import ROOT,table

ARCHIVE = ROOT/"games.json"


def delivery(p,t,expected,cells):
    s = submitted(t)
    committed(s,p)
    v = inspect(expected,cells,t["public"])
    raw = expected["tablebase"]
    trimmed = dict(expected,tablebase={k:v for k,v in raw.items() if k!="routes"})
    check_row(s,p,trimmed)
    compare([0,{},0],[t["details"]["depth"],t["details"]["book"],len(t["policy_checks"])])
    current = value(cells,p)
    child = t["settled"]
    if child["battle"]["over"]:
        compare([1,p["current_turn"]],[current,child["battle"]["result"]])
    else:
        require(p["current_turn"]!=child["current_turn"],"Missed switch")
        nxt = value(cells,child)
        compare(current,1-nxt if nxt<0 else -1-nxt if nxt>0 else 0)
    return v


def grade_game(cells,job,turns,tag):
    start = job["position"]
    depth = value(cells,start)
    compare(abs(depth),len(turns))
    winner = start["current_turn"] if depth>0 else ("white" if start["current_turn"]=="black" else "black")
    compare(winner,turns[-1]["settled"]["battle"]["result"])
    moves,promotions = [],[]
    for n,t in enumerate(turns):
        info = t["forecast"]["tablebase"]
        compare(len(turns)-n,info["distance"])
        compare("win" if t["played"]["color"]==winner else "loss",info["outcome"])
        v = t["forecast"]["line"][0]
        from dupre_grants import name
        moves.append(name(v))
        if "promotion" in v: promotions.append(n+1)
    return dict(id=tag,winner=winner,plies=len(moves),first=turns[0]["played"]["color"],moves=moves,
                promotions=promotions,signal=sha([t["played"] for t in turns]),
                work=sum(t["forecast"]["resolutions"] for t in turns),timing=timing([note(t) for t in turns]))


def audit(godot,book,direct,solver,trial,original,played,out):
    cells = table(solver/"classic.bin")
    header,suite = setup(book,direct,trial,solver,original,played)
    sheets,queries,indices,probe,checks,games = {},{},{},{},{},{}
    times,baseline = defaultdict(list),{}
    def capture(name,k,code,v):
        times[name].append(v)
        if code.startswith("probe"): probe[k] = v
    for arm,mode,tag,items in suite:
        key = "/".join((arm,mode,tag))
        sheets[key],rows = collect(played,arm,mode,tag,items)
        for job,r in zip(items,rows):
            name = key+"/"+job["id"]
            turns = r["turns"]
            board = job["position"]
            if tag.startswith("finish"): games[name] = grade_game(cells,job,turns,tag)
            for i,t in enumerate(turns):
                code = name+"/"+str(i)
                compare(job["id"]+"."+str(i),t["id"])
                v = note(t)
                v.update(primary=job["id"],choices=t["played"]["choices"],work=t["forecast"].get("resolutions",0))
                group = "finish" if tag.startswith("finish") else "probe" if tag.startswith("probe") else "singles"
                capture(arm+"/"+mode+"/"+group,code,tag,v)
                checks[code] = board,t,TARGETS[mode]
                if arm==PREVIOUS: baseline[code] = checks[code]
                else:
                    q = question(t,TARGETS[mode])
                    compare(-1,q["work"])
                    compare(q,queries.setdefault(q["id"],q))
                    indices[code] = q["id"]
                board = t["settled"]
    for k,v in games.items():
        if k.split("/")[1]!=MODES[0]: continue
        compare(v["signal"],games[k.replace("/"+MODES[0]+"/","/"+MODES[1]+"/")]["signal"])
    stamp = dict(header=header,marks=sheets)
    compare(stamp,read(played/"complete.json"))
    out.mkdir(exist_ok=True)
    results = dict(zip(queries,batches(trial/"engine/checks",list(queries.values()))))
    for code,key in indices.items():
        p,t,_ = checks[code]
        delivery(p,t,results[key],cells)
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        prior = review(godot,players(book)[0],folder,baseline)
        facts,safety = risks(godot,folder,checks)
        for k in indices:
            p,t,_ = checks[k]
            d = value(cells,p)
            # The Godot reply grader exports a 0/1 safety score. With
            # optimal delay, only loss in two permits an immediate reply win.
            compare(int(d!=-2),facts[k]["safe"],k)
    return dict(player=header,series=sha(stamp),tool=digest(Path(__file__)),games=games,
                results={k:timing(v) for k,v in times.items()},actual=len(indices),requests=len(queries),
                inputs=sha(queries),answers=sha(results),accuracy=safety,prior=prior,probes=probe)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    names = ("godot","book","direct","solver","trial","original","played","out")
    for name in names: cli.add_argument("--"+name,type=Path,required=True)
    args = cli.parse_args()
    result = audit(*(getattr(args,k).resolve() for k in names))
    save(args.out/ARCHIVE.name,result)
    print(result["actual"],result["accuracy"],result["results"])

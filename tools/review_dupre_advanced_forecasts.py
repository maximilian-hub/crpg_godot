"""Check delivered three-action predictions and per-game waits without scoring agreement as strength."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_native import compare
from check_dupre_pairs import comparable
from dupre_advanced_arena import ROOT,SIDES,VERSIONS,batch
from dupre_advanced_live import clean
from dupre_advanced_replay import LINES,advance,line_source,opening_lines
from dupre_advanced_scores import time_stats
from dupre_supplement import digest,read,require,save,sha

PLAN = ROOT/"forecasts.json"
SERIES = ("games","mirrors","regular","quiet","returns")
OUTCOMES = ("setup_answer","reply_route","reply_answer","follow_route","follow_answer","followed")


def eligible(row,forecast,repeated,available):
    if repeated: return "visited"
    if not row["timely"]: return "delivery"
    if row["hit"]: return "book"
    if row["proof"]!="none": return "verified"
    if not row["ordinary"] or row["depth"]<3: return "shallow"
    if row["status"]=="partial_comparison": return "switched"
    if len(forecast["line"])<3: return "short"
    if forecast["legal"]<2: return "only_route"
    if available<3: return "end"
    return ""


def actual(action):
    return {k:v for k,v in action.items() if k not in ("color","choices","next","winner")}


def classify(query,prediction,real):
    """Stop at the first different command. Later prompts may no longer exist."""
    compare(query["id"],prediction["id"])
    moves,steps = query["moves"],prediction["turns"]
    compare([3]*3,list(map(len,(moves,steps,real))))
    side = query["position"]["current_turn"]
    compare(side,steps[0]["actor"])
    other, = [s for s in SIDES if s!=side]
    if [t["actor"] for t in steps]!=[side,other,side] or any(
            t["passes"] for t in steps[:2]):
        return "retained"
    for i,(move,step,turn) in enumerate(zip(moves,steps,real)):
        action = turn["played"]
        compare(step["actor"],action["color"])
        route = {k:v for k,v in move.items() if k not in ("promotion","grant")}
        if route!=actual(action):
            require(i>0,"Submitted route differs from completed prediction")
            return ("","reply_route","follow_route")[i]
        answers = [{k:v for k,v in a.items() if k!="searched"} for a in step["answers"]]
        if answers!=action["choices"]:
            return ("setup_answer","reply_answer","follow_answer")[i]
    compare(clean(prediction["position"]),clean(real[-1]["settled"]))
    return "followed"


def audit(godot,out,job,turns,rows):
    """Keep each side in its own group even in the self-play implementation check."""
    compare(len(turns),len(rows))
    seen,players,traces = set(),{},{}
    p = job["position"]
    counts = {s:Counter() for s in SIDES}
    observations = {s:[] for s in SIDES}
    events,forecasts = {},{}
    selected = defaultdict(dict)
    for i,(t,row) in enumerate(zip(turns,rows)):
        s = p["current_turn"]
        player = job["players"][s]
        compare([s,player,t["commit_us"],sha(t["played"])],
                [row["side"],row["player"],row["us"],row["action"]])
        observations[s].append(row["us"])
        key = comparable(p)
        p = t["settled"]
        if player in VERSIONS:
            f = t["forecast"]
            reason = eligible(row,f,key in seen,len(turns)-i)
            if reason:
                counts[s][reason]+=1
            else:
                moves = f["line"][:3]
                ref = sha([player,t["public"],moves])
                require(ref not in forecasts,"Prediction counted twice")
                forecasts[ref] = dict(id=ref,position=t["public"],moves=moves,cost=50)
                selected[player][ref] = (i,s)
        seen.add(key)
    for player,keys in selected.items():
        play = advance if player=="advanced" else opening_lines
        jobs = [forecasts[k] for k in keys]
        with TemporaryDirectory(dir=out) as tmp:
            answers = play(godot,Path(tmp),jobs)
        traces[player] = dict(n=len(keys),commands=sum(r["work"] for r in answers),
                              inputs=sha(jobs),outputs=sha(answers))
        for q,answer in zip(jobs,answers):
            i,s = keys[q["id"]]
            reason = classify(q,answer,turns[i:i+3])
            counts[s][reason]+=1
            events[str(i+1)] = dict(player=player,case=q["id"],outcome=reason,depth=rows[i]["depth"])
    for s,times in observations.items():
        if not times: continue
        player = job["players"][s]
        n = len(times)
        compare(n if player in VERSIONS else 0,sum(counts[s].values()))
        players[s] = dict(player=player,n=n,total=sum(times),long=sum(v>=6_700_000 for v in times),counts=dict(counts[s]))
    return dict(players=players,events=events,replay=traces)


def summarize(games):
    records = defaultdict(list)
    for game in games:
        for g in game["players"].values(): records[g["player"]].append(g)
    result = {}
    for who,rows in records.items():
        counts = Counter()
        for row in rows: counts.update(row["counts"])
        compared = sum(counts[k] for k in OUTCOMES)
        replies = sum(counts[k] for k in ("follow_route","follow_answer","followed"))
        result[who] = dict(games=len(rows),decisions=sum(r["n"] for r in rows),
                           waits=time_stats(r["total"] for r in rows),
                           long=sum(r["long"] for r in rows),
                           eligible=compared,reply=replies,follow=counts["followed"],counts=dict(counts))
        # The seven-second threshold is for one move, never a whole encounter.
        result[who]["waits"].pop("late",None)
    return result


def review(godot,root,series,out):
    out.mkdir(exist_ok=True)
    source = root/("play-"+series)
    graded = root/("grade-"+series)
    log,rows = read(source/"complete.json"),read(graded/"rows.json")
    path = graded/(series+"-checked.json")
    grade = read(path)
    compare([grade["inputs"],grade["verified"],grade["arena"]],[sha(log),sha(rows),read(source/"arena.json")])
    games,panels = {},defaultdict(list)
    for tag,mark in log["marks"].items():
        jobs = read(source/tag/"in.json")
        job, = jobs
        stamp,(item,) = batch(source,tag,jobs)
        compare(mark,stamp)
        turns = item["turns"]
        previous = grade["results"]["games"][tag]
        compare([previous["signal"],previous["length"]],[sha([t["played"] for t in turns]),len(turns)])
        facts = [rows[tag+"/"+t["id"]] for t in turns]
        data = audit(godot,out,job,turns,facts)
        label = job["pace"] if series!="regular" else tag.split(".")[1]
        games[tag] = dict(data,panel=label)
        panels[label].append(data)
        print(series,len(games),"/",len(log["marks"]),tag,flush=True)
    compare(grade["overview"]["positions"],sum(g["n"] for r in games.values() for g in r["players"].values()))
    summaries = {k:summarize(v) for k,v in panels.items()}
    result = dict(script=digest(Path(__file__)),advanced=sha(line_source()),openings=digest(LINES),
                  plan=digest(PLAN),series=series,source=digest(path),summary=summaries,games=games)
    save(out/("forecasts-"+series+".json"),result)
    for label,part in summaries.items():
        for k,g in part.items(): print(label,k,g["follow"],g["reply"],g["eligible"],g["decisions"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--series",choices=SERIES,nargs="+",required=True)
    a = cli.parse_args()
    for series in a.series: review(a.godot.resolve(),a.root.resolve(),series,a.out.resolve())

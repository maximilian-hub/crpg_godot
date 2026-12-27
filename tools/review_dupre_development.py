"""Challenge divergent opening choices after committing the actual move in the pure game."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from build_dupre_book import players
from build_dupre_development import ARMS, ROOT
from check_dupre_development_cases import ARCHIVE as SCREEN, CONTROL
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import advance, extra, name, replay
from dupre_lab_play import replay as certificates
from dupre_repertoire import query
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"challenge.json"
ARCHIVE = ROOT/"challenge-results.json"


def outcome(p,side):
    result = p["battle"]["result"]
    require(p["battle"]["over"],"Unfinished game")
    return 1_000_000 if result==side else -1_000_000 if result in ("black","white") else 0


def one_earlier(score):
    # A fresh mate starts counting at ply zero. Back it up one edge.
    if abs(score)<990_000: return score
    return score-1 if score>0 else score+1


def search(engine,boards,horizons,lines,claims,short):
    tasks = {}
    for p in boards.values():
        if p["battle"]["over"]: continue
        for d in horizons:
            q = query(p,d)
            tasks[q["id"]] = q
    forecasts = run(engine,list(tasks.values()))
    compare(len(tasks),len(forecasts))
    results = {}
    for (key,q),r in zip(tasks.items(),forecasts):
        p = q["position"]
        require(r["status"]=="completed" and not r["stop"] and r["line"] and
                (r["depth"]==q["depth"] or r["verification"]!="none"),"Unexpected horizon "+key)
        extra(r)
        for it in r["iterations"]:
            lines[sha([p,it["score"],it["line"]])] = p,it,False
        compare([r["value"],r["line"]],[r["iterations"][-1]["score"],r["iterations"][-1]["line"]])
        if r["verification"]!="none": claims[key] = p,r
        if r["verification"]=="reply_win": short[key] = p,r
        results[key] = dict(move=r["line"][0],line=[name(m) for m in r["line"]],depth=r["depth"],
                            value=int(r["value"]),verified=r["verification"],work=r["resolutions"])
    return results


def actions(boards,answers,horizons):
    choices,requests = defaultdict(dict),{}
    for key,p in boards.items():
        if p["battle"]["over"]: continue
        for d in horizons:
            r = answers[query(p,d)["id"]]
            code = sha([p,r["move"]])
            requests[code] = dict(id=code,position=p,moves=[r["move"]],cost=50)
            choices[key][str(d)] = dict(r,reply=code)
    return choices,requests


def score(p,side,d,answers):
    if p["battle"]["over"]: return outcome(p,side)
    result = answers[query(p,d)["id"]]
    return result["value"] if p["current_turn"]==side else -result["value"]


def evaluate(side,origin,choices,next_boards,fresh):
    if origin["battle"]["over"]: return [outcome(origin,side)]*4
    actor = origin["current_turn"]
    results = [r["value"]*(1 if actor==side else -1) for r in choices.values()]
    moves = list(dict.fromkeys(r["reply"] for r in choices.values()))
    floor = max if side==actor else min
    def renewed(key,depth):
        return one_earlier(score(next_boards[key],side,depth,fresh))
    compare(results[-1],renewed(choices["7"]["reply"],6),"Remaining horizon")
    compare(results[-1],floor(renewed(key,6) for key in moves),"Alternative defenses")
    results.append(floor(renewed(key,7) for key in moves))
    return results


def differences(screen,positions,choices,after,fresh):
    comparisons = {}
    for key,case in screen["changed"].items():
        side = case["actor"]
        rows = {}
        for label,entry in case["players"].items():
            code = entry["board"]
            vector = evaluate(side,positions[code],choices.get(code,{}),after,fresh)
            rows[label] = dict(move=entry["move"],values=vector,
                               retained=positions[code]["current_turn"]==side,risks=entry["risks"])
        for label,r in rows.items():
            r["change"] = [v-t for v,t in zip(r["values"],rows[CONTROL]["values"])]
        comparisons[key] = rows
    return comparisons


def count(comparisons,label):
    rows = [v[label] for v in comparisons.values() if label in v]
    pairs = [(v[CONTROL],v[label]) for v in comparisons.values() if label in v]
    return dict(n=len(rows),renewal=Counter(str(r["change"][-1]) for r in rows),
                retained=sum(r["retained"] for r in rows),
                stable_gain=sum(min(r["change"])>0 for r in rows),
                stable_loss=sum(max(r["change"])<0 for r in rows),
                large=sum(max(map(abs,r["change"]))>=20 for r in rows),
                new_loss=sum(a["risks"]["safe"]>b["risks"]["safe"] for a,b in pairs),
                worse_hp=sum(a["risks"]["hp"]>b["risks"]["hp"] for a,b in pairs),
                threat=sum(any(abs(v)>=990_000 for r in pair for v in r["values"]) for pair in pairs))


def challenge(godot,book,source,out,*,study=SCREEN,contenders=ARMS):
    engine,_,version = players(book)
    plan = read(PLAN)
    compare([[5,6,7],[6,7]],[plan["players"],plan["renew"]])
    screen = read(source/study.name)
    compare(screen,read(study))
    positions = read(source/"positions.json")
    compare(screen["positions"],sha(positions))
    out.mkdir()
    lines,claims,short = {},{},{}
    print("Analyzing",len(positions),"successors",flush=True)
    responses = search(engine,positions,plan["players"],lines,claims,short)
    choices,requests = actions(positions,responses,plan["players"])
    print("Renewing",len(requests),"lines",flush=True)
    turns = advance(godot,out,list(requests.values()))
    after = {t["id"]:t["position"] for t in turns}
    fresh = search(engine,after,plan["renew"],lines,claims,short)
    comparisons = differences(screen,positions,choices,after,fresh)
    proofs = prove(godot,out/"strategies",claims)
    direct = certificates(godot,out,short,{})
    (out/"audit").mkdir()
    checked = replay(godot,out/"audit",lines)
    save(out/"continuations.json",dict(choices=choices,after=after,fresh=fresh))
    return dict(script=digest(Path(__file__)),protocol=digest(PLAN),source=digest(study),player=version,
                positions=len(positions),defenses=len(requests),forecasts=len(responses)+len(fresh),
                responses=sha(responses),settlements=sha(turns),fresh=sha(fresh),proofs=sha(proofs),
                direct=direct,replay=checked,comparisons=comparisons,
                summary={k:count(comparisons,k) for k in contenders})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","out")
    for k in keys: parser.add_argument("--"+k,required=True,type=Path)
    args = parser.parse_args()
    result = challenge(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,result)
    print("Compared",result["summary"])

"""Independently check Dupré pairs and locate stalls and tactical reversals."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median
import tempfile

from build_dupre_book import players
from check_dupre_book_games import movement, reversal
from check_dupre_book_play import note, review
from dupre_match_safety import risks, RETAINED
from check_dupre_native import compare
from dupre_pace import TARGETS
from dupre_raise_observer import reactions, repeat, stamp as observation
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import PACE, PLAN, ROOT, restore, schedule, series
from run_dupre_wraith_display import state

ARCHIVE = ROOT/"matches.json"
COLORS = ("white","black")


def placement(position):
    return (position["current_turn"],tuple(sorted((p["id"],p["type"],p["color"],tuple(p["coordinate"]))
                                                 for p in position["pieces"])))


def comparable(position):
    """Conservative repeat detector. Keep en passant, IDs, order, HP, effects and streams."""
    rest = dict(position)
    number = rest.pop("global_turn_number")
    if any(p["type"]=="quarterly_initiative_king" for p in position["pieces"]):
        rest["quarter"] = number % 4
    entities = []
    for e in rest["autonomous_entities"]:
        custom = dict(e["custom"])
        for field in ("landing_turn","next_move_turn"):
            if field in custom: custom[field] -= number
        entities.append(dict(e,custom=custom))
    rest["autonomous_entities"] = entities
    return sha(rest)


def repetition(history):
    """Longest consecutive run of at least two whole cycles, including its closing state."""
    best = None
    for first in range(len(history)):
        for period in range(1,(len(history)-first-1)//2+1):
            if history[first]!=history[first+period]: continue
            end = first+period
            while end+1<len(history) and history[end+1]==history[end+1-period]:
                end += 1
            size = end-first
            if size<2*period: continue
            if not best or size>best["size"] or size==best["size"] and period<best["period"]:
                best = dict(start=first+1,period=period,size=size,copies=size//period,
                            through=end,at_end=end==len(history)-1)
    return best


def balance(p):
    material = 0
    hp = {c:0 for c in COLORS}
    for v in p["pieces"]:
        side = v["color"]
        if v["type"].endswith("_king"):
            hp[side] = v["current_hp"]
        else:
            units = {"knight":3,"bishop":3,"rook":5,"queen":9}.get(v["type"],1)
            material += units if side=="white" else -units
    return dict(material=material,hp=list(hp.values()))


def timing(moves):
    values = sorted(r["us"] for r in moves)
    if not moves: return dict(n=0)
    return dict(n=len(moves),median=median(values),p95=values[(len(values)*95+99)//100-1],
                maximum=values[-1],total=sum(values),late=sum(v>7_000_000 for v in values),
                alarms=sum(bool(r["error"]) for r in moves),
                book=sum(r["hit"] for r in moves),
                stops=Counter(r["stop"] for r in moves),
                depths=Counter(str(r["depth"]) for r in moves if not r["hit"]))


def inspect(job,turns):
    board = job["position"]
    require(job["white"] != job["black"] and board["current_turn"]=="white","Invalid assignment")
    inputs,actors,rows,previous = {},{},[],{}
    positions = [board]
    developed = set()
    initial = {p["id"] for p in board["pieces"] if p["type"] in ("knight","bishop")}
    for n,t in enumerate(turns,1):
        played,details = t["played"],t["details"]
        side = board["current_turn"]
        ident = played["piece_id"]
        v, = [v for v in board["pieces"] if v["id"]==ident]
        compare([side,side,v["coordinate"],job[side],PACE],
                [played["color"],v["color"],played["from"],details["book_enabled"],details["pace"]])
        compare(state(board),state(t["public"]),"public root "+t["id"])
        if side in actors:
            old = actors[side]
            compare([old["after"],old["random_after"]],[t["before"],t["random_before"]])
        else:
            compare(["not_started","",0],[t["before"][k] for k in ("exit_reason","family","book_moves_played")])
        r = note(t)
        r["raises"] = reactions(t)
        compare(len(r["answers"]),len(played["choices"]))
        require(r["answers"]==sorted(r["answers"]) and all(a>=r["us"] for a in r["answers"]),"Choice preceded commit")
        if r["matched"]:
            compare(r["move"],r["proposed"])
            require(r["hit"] or r["reason"]=="matched_by_search","Missing match evidence")
        if r["hit"]:
            compare(0,r["depth"])
            require(t["forecast"]["depth"] in (5,6) and job[side],"Unexpected shortcut")
        if t["after"]["active"]:
            compare(t["before"]["own_actions_played"]+1,t["after"]["own_actions_played"])
            require(t["after"]["family"] and t["after"]["book_moves_played"]<7,"Expired family")
        if not t["before"]["active"] and t["before"]["exit_reason"]!="not_started":
            compare([{},t["before"],t["random_before"]],[details["book"],t["after"],t["random_after"]])
        actors[side] = t
        child = t["settled"]
        landed = movement(played) and any(p["id"]==ident and p["coordinate"]==played["target"] for p in child["pieces"])
        develops = landed and ident in initial and ident not in developed
        if develops: developed.add(ident)
        steps = t["forecast"].get("iterations",[])
        win = bool(steps and steps[0]["score"]>=999999)
        r.update(n=n,side=side,book=job[side],kind=v["type"],develop=develops,rook=movement(played) and v["type"]=="rook",
                 reversed=landed and reversal(previous.get(side),played),choice=played["choices"],
                 verified=t["forecast"].get("verification",""),work=t["forecast"].get("resolutions",0),
                 missed=win and child["battle"]["result"]!=side,**balance(child))
        previous[side] = played if landed else None
        rows.append(r)
        inputs[t["id"]] = board,t,TARGETS[PACE]
        positions.append(child)
        board = child
    compare(len(turns),len(inputs))
    require(board["battle"]["over"] or len(turns)==job["length"],"Incomplete sample")
    result = board["battle"]["result"] if board["battle"]["over"] else "unfinished"
    require(result in (*COLORS,"draw","unfinished"),"Unclassified result "+repr(result))
    meta = dict(plies=len(rows),winner=result,initial=balance(positions[0]),
                repeated=repetition([comparable(p) for p in positions]),
                placement=repetition([placement(p) for p in positions]),
                signal=sha([t["played"] for t in turns]),
                seeds={c:next(t["random_before"] for t in turns if t["played"]["color"]==c) for c in actors},
                ending={c:t["after"]["exit_reason"] for c,t in actors.items()},
                families={c:t["after"]["family"] for c,t in actors.items()})
    return meta,rows,inputs


def verify(godot,engine,temp,rows,inputs):
    # Use the pure game to enumerate immediate replies, including prompt
    # branches, and compare every submitted action and resulting position.
    facts,actions = risks(godot,temp,inputs)
    compare(len(rows),len(facts))
    for (k,(_,t,_)),r in zip(inputs.items(),rows):
        r["risks"] = facts[k]
        compare(t["settled"]["battle"]["result"],facts[k]["winner"])
    checked = review(godot,engine,temp,inputs)
    return dict(moves=actions,forecasts=checked)


def report(title,rows):
    # Material uses only surviving pieces on the board. It deliberately
    # assigns no extra material for granted moves or a Slime's cargo.
    actor = next(r["side"] for r in rows if r["book"])
    last = title["winner"]
    verdict = ("win" if last==actor else "loss") if last in COLORS else last
    examples = {}
    for label,predicate in (
        ("danger",lambda r:not r["risks"]["safe"]),("missed",lambda r:r["missed"]),
        ("late",lambda r:r["us"]>7_000_000),("error",lambda r:r["error"]),
        ("reversed",lambda r:r["reversed"]),("rook",lambda r:r["rook"]),
        ("minor",lambda r:r["develop"]),("choice",lambda r:r["choice"]),
        ("proof",lambda r:r["verified"] not in ("","none")),
        ("same_actor",lambda r: r["n"]>1 and rows[r["n"]-2]["side"]==r["side"])):
        examples[label] = [r["n"] for r in rows if predicate(r)]
    material = [title["initial"]["material"]]+[r["material"] for r in rows]
    lead = {c:max(((-1 if i else 1)*v,-n) for n,v in enumerate(material)) for i,c in enumerate(COLORS)}
    first_damage = {c:next((r["n"] for r in rows if r["hp"][i]<title["initial"]["hp"][i]),None)
                    for i,c in enumerate(COLORS)}
    return dict(title,advice=actor,outcome=verdict,samples=examples,
                raises={str(r["n"]):r["raises"] for r in rows if r["raises"]},
                peak={c:[v,-n] for c,(v,n) in lead.items()},first_hit=first_damage,
                orders={str(r["n"]):r["choice"] for r in rows if r["choice"]},
                proposals={str(r["n"]):[r["proposed"],r["reason"],r["hit"],r["recovery"]]
                           for r in rows if r["proposed"]},
                moves=[[r[k] for k in FIELDS] for r in rows])


FIELDS = ("side","move","depth","stop","work","us","material","hp")
SECTIONS = ("all","opening","later")


def aggregate(matches,rows):
    pairs = {}
    for k,a,b,side in schedule(read(PLAN)):
        sample = matches[k]
        compare(side,sample["advice"])
        group = pairs.setdefault(a+"-"+b,dict(order=[],results={},same_game=False))
        group["order"].append(side)
        group["results"][side] = sample["outcome"]
        group["same_game"] = matches[a+"-"+b+"-white"]["signal"]==matches[a+"-"+b+"-black"]["signal"]
    compare([2]*len(pairs),[len(p["results"]) for p in pairs.values()])
    compare(1,len({v for obs in matches.values() for v in obs["seeds"].values()}))
    total = [r for g in rows.values() for r in g]
    results = dict(games=len(matches),pairs=pairs,actions=len(total),
                   outcomes=Counter(m["outcome"] for m in matches.values()),
                   winners=Counter(m["winner"] for m in matches.values()),
                   actions_with_prompts=sum(bool(r["choice"]) for r in total),
                   choices=sum(len(r["choice"]) for r in total),
                   missed=sum(r["missed"] for r in total),unsafe=sum(not r["risks"]["safe"] for r in total),
                   repeats=[k for k,m in matches.items() if m["repeated"]],
                   exposed=[k for k,m in matches.items() if any(v[2] for v in m["proposals"].values())])
    for label in SECTIONS:
        results[label] = {}
        for enabled in (True,False):
            moves = [r for r in total if r["book"]==enabled and
                     (label=="all" or (r["n"]<=16)==(label=="opening"))]
            results[label]["on" if enabled else "off"] = dict(timing(moves),reversals=sum(r["reversed"] for r in moves),
                        rooks=sum(r["rook"] for r in moves),developed=sum(r["develop"] for r in moves),
                        recovery=sum(r["hit"] and r["recovery"] for r in moves),
                        extra_us=sum(r["answers"][-1]-r["us"] for r in moves if r["answers"]),
                        grants=sum(c["kind"]=="movement_type_grant" for r in moves for c in r["choice"]))
    return results


def examine(godot,book,direct,source,out):
    engine,_,player = players(book)
    seal,jobs = series(book,direct,source)
    header = dict(tool=digest(Path(__file__)),inputs=sha(seal),study=digest(PLAN),player=player,retained=digest(RETAINED),
                  observation=observation(),
                  checks={f:digest(Path("tools")/f) for f in
                          ("check_dupre_book_play.py","check_dupre_book_games.py","dupre_match_safety.py")})
    matches,evidence,raw = {},{},{}
    out.mkdir(exist_ok=True)
    for k,job in jobs.items():
        info,turns = restore(source,k,job)
        compare(seal["games"][k],info)
        title,rows,inputs = inspect(job,turns)
        leaf = out/(k+".json")
        if leaf.exists():
            d = read(leaf)
            compare([header,info],[d["header"],d["info"]])
            compare(len(rows),len(d["risks"]))
            for r,facts in zip(rows,d["risks"]): r["risks"] = facts
            evidence[k] = d["evidence"]
            compare(d["rows"],sha(rows))
        else:
            with tempfile.TemporaryDirectory(dir=out) as tmp:
                evidence[k] = verify(godot,engine,Path(tmp),rows,inputs)
            save(leaf,dict(header=header,info=info,evidence=evidence[k],rows=sha(rows),
                           risks=[r["risks"] for r in rows]))
        matches[k] = report(title,rows)
        raw[k] = rows
        print(k,title["plies"],title["winner"],title["repeated"],flush=True)
    result = dict(header=header,series=seal,fields=FIELDS,matches=matches,repeat=repeat(matches),
                  evidence=evidence,summary=aggregate(matches,raw))
    save(out/ARCHIVE.name,result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    print(examine(*(getattr(cli,k).resolve() for k in keys))["summary"]["outcomes"])

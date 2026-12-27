"""Investigate every game still running at the cap without awarding any further result."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path

from build_dupre_resistance import layout
from check_dupre_endings import TABLE,encode,table,value
from check_dupre_native import compare
from check_dupre_pairs import comparable,repetition
from dupre_advanced_arena import ROOT,SIDES,batch
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
import review_dupre_advanced_defenses as defense
from review_dupre_advanced_forecasts import SERIES

PLAN = ROOT/"unfinished.json"


def outline(p):
    """Ignore square changes except those of pawns. This is a descriptive counter only."""
    return {m["id"]:(m["color"],m["type"],m["current_hp"],sorted(m["granted_movement_types"]),
                     m["coordinate"] if m["type"].endswith("pawn") else None) for m in p["pieces"]}


def tail(history):
    key = outline(history[-1])
    n = 0
    for p in reversed(history[:-1]):
        if outline(p)!=key: break
        n+=1
    return n


def closing_loop(states):
    """An earlier, longer loop can hide a second one still active at the cap."""
    end = len(states)-1
    best = None
    for period in range(1,end//2+1):
        first = end-period
        while first>=0 and states[first]==states[first+period]:
            first-=1
        first+=1
        size = end-first
        if size<period*2 or best and size<=best["size"]: continue
        best = dict(start=first+1,period=period,size=size,copies=size//period,through=end,at_end=True)
    return best


def repeated(turns,positions,loop):
    records = Counter()
    if not loop or not loop["at_end"]: return dict(records)
    period = loop["period"]
    first = loop["start"]-1
    for i in range(first+period,len(turns)):
        compare(positions[i-period],positions[i])
        t = turns[i]
        if t["engine"]!="advanced": continue
        r,f = t["details"],t["forecast"]
        check = f.get("variation",{})
        tried = r.get("tried",[])
        effects = bool(t["public"]["autonomous_entities"])
        require(not (effects and tried),"Old history supplied during a hazard or pursuit")
        records["advanced"] += 1
        records["effects"] += effects
        records["history"] += bool(tried)
        records["no_history"] += not tried and not effects
        records["below_seven"] += f.get("depth",0)<7
        records["clock"] += f.get("stop")=="clock"
        records["attempts"] += bool(check and tried)
        records["limited"] += bool(check.get("limited") and tried)
        records["changed"] += bool(check.get("changed") and tried)
    return dict(records)


def cases(played,graded,series,cells):
    archive = graded/(series+"-checked.json")
    data = read(archive)
    log = read(played/"complete.json")
    compare([series,sha(log),read(played/"arena.json")],[data["series"],data["inputs"],data["arena"]])
    games = data["results"]["games"]
    compare(set(games),set(log["marks"]))
    rows,jobs = {},{}
    for tag,g in games.items():
        if g["winner"]!="unfinished": continue
        items = read(played/tag/"in.json")
        start, = items
        mark,(game,) = batch(played,tag,items)
        compare(log["marks"][tag],mark)
        turns = game["turns"]
        compare(g["signal"],sha([t["played"] for t in turns]))
        path = [start["position"]]+[t["settled"] for t in turns]
        p = path[-1]
        compare([20 if series=="returns" else 120,g["length"],False],
                [len(turns),len(turns),p["battle"]["over"]])
        states = list(map(comparable,path))
        loop = repetition(states)
        compare(g["repeated"],loop)
        compare(g["cycle"],bool(loop and loop["at_end"]))
        cycle = closing_loop(states)
        if g["cycle"]: compare(loop,cycle)
        exact = value(cells,p) if encode(p) is not None else None
        questions = {}
        for side in SIDES:
            q = goal(p,side,True,defense.WINDOW,limit=defense.LIMIT)
            key = questions[side] = sha(q)
            compare(q,jobs.setdefault(key,q))
        rows[tag] = dict(panel=tag.split(".")[1] if series=="regular" else g["pace"],players=g["players"],
                         final=sha(p),side=p["current_turn"],pieces=len(p["pieces"]),exact=exact,
                         cycle=cycle,original=g["cycle"],memory=repeated(turns,states,cycle),
                         tail=tail(path),questions=questions)
    return digest(archive),rows,jobs


def assess(rows,proofs):
    totals,memory = defaultdict(Counter),defaultdict(Counter)
    for r in rows.values():
        s = r["panel"]
        c = totals[s]
        c["unfinished"] += 1
        c["long_tail"] += r["tail"]>=16
        c["cycles"] += bool(r["cycle"])
        c["original"] += r["original"]
        c["both"] += bool(r["cycle"] and r["tail"]>=16)
        memory[s].update(r["memory"])
        win = []
        unknown = False
        for side,key in r["questions"].items():
            proof = proofs[key]
            compare([r["final"],side,defense.WINDOW],[proof["board"],proof["target"],proof["depth"]])
            if proof["status"]=="won": win.append(side)
            elif proof["status"]=="open": unknown=True
            else: compare("survives",proof["status"])
        require(len(win)<=1,"Contradictory winning proofs")
        exact = r["exact"]
        if exact is not None:
            c["solved"] += 1
            if not unknown:
                expected = [s for s in SIDES if (s==r["side"])==(exact>0)] if 0<abs(exact)<=defense.WINDOW else []
                compare(expected,win)
        if win:
            turn = r["players"][win[0]]
            c["force."+turn] += 1
            c["forced_in_cycle"] += bool(r["cycle"])
        else: c["unknown" if unknown else "neither"] += 1
    return {s:dict(results=dict(c),memory=dict(memory[s])) for s,c in totals.items()}


def review(godot,finder,resist,solutions,root,out,series):
    out.mkdir(exist_ok=True)
    check = layout(finder,resist)
    path = solutions/"classic.bin"
    compare(read(TABLE)["table"]["values"],digest(path))
    source,rows,tests = cases(root/("play-"+series),root/("grade-"+series),series,table(path))
    results,trace = defense.resolve(godot,resist,out,tests)
    summary = assess(rows,results)
    record = dict(plan=digest(PLAN),source=source,method=digest(Path(__file__)),series=series,
                  version=check["version"],driver=digest(Path(defense.__file__)),classic=digest(path),
                  window=defense.WINDOW,limit=defense.LIMIT,games=rows,replay=trace,proofs=results,summary=summary)
    save(out/("unfinished-"+series+".json"),record)
    print(series,summary,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","finder","resist","table","root","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--series",choices=SERIES,nargs="+",required=True)
    a = cli.parse_args()
    for k in a.series:
        review(a.godot.resolve(),a.finder.resolve(),a.resist.resolve(),a.table.resolve(),a.root.resolve(),
               a.out.resolve(),k)

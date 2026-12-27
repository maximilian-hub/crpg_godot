"""Compare opening the mortar lane with fresh opposing choices on Cannon 34."""
from pathlib import Path
import argparse

from build_dupre_engine import checked
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_engine_advance import SCRIPT, advance
from dupre_lab_package import version
from dupre_native_coverage import notation, request
from dupre_native_depth import compare_bounds
from dupre_planning_offense import CASE, RULES
from dupre_supplement import digest, read, require, save, sha
from time_dupre_planning import ROOT

ARCHIVE = ROOT/"pressure.json"
MAIN = ("d8d6","e8e7","a6e2","d8e7","@e8f5")


def source():
    return {p.name:digest(p) for p in [Path(__file__),Path("tools/dupre_engine_advance.py"),
        SCRIPT,Path("tools/dupre_planning_offense.py"),RULES]}


def sorted_roots(table):
    scores = {notation(r["action"]):int(r["value"]) for r in table}
    compare(len(table),len(scores))
    require(all(r["bound"]=="exact" for r in table),"Incomplete rankings")
    high = max(scores.values())
    firing = {k:v for k,v in scores.items() if k.startswith("@")}
    return dict(scores=scores,best=high,leaders=[k for k,v in scores.items() if v==high],
                shots=[k for k,v in firing.items() if v==max(firing.values())])


def verify(engine,folder):
    compare(version()["source"],checked(engine)["source"])
    p = read(folder/"board.json")
    record = read(folder/"roots.json")
    ordered = read(folder/"ordered.json")
    full = read(folder/"exact.json")
    compare(dict(protocol=digest(RULES),source=source()["dupre_planning_offense.py"],ordered=sha(ordered),
                 exact=sha(full),equal=compare_bounds(ordered,full),position=sha(p)),record)
    return p,full,ordered,record


def probes(engine,boards,depth):
    tests = [request(k,p,depth) for k,p in boards.items()]
    answers = run(engine,tests)
    for r in answers:
        require(r["status"]=="completed" and not r["stop"] and r["depth"]==depth,"Incomplete response")
    return dict(zip(boards,answers))


def compact(r):
    return dict(line=[notation(m) for m in r["line"]],value=int(r["value"]),work=r["resolutions"],search=sha(r))


def settle(godot,folder,boards,results):
    states = advance(godot,folder,{k:(p,results[k]["line"]) for k,p in boards.items()})
    for k,x in states.items(): compare(int(results[k]["value"]),x["score"])
    return states


def transcript(p,states,action):
    events = states["events"]
    removed = {e["data"]["piece_id"] for e in events if e["kind"]=="piece_destroyed"}
    pieces = {u["id"]:u["color"]+" "+u["type"] for u in p["pieces"]}
    return dict(action=notation(action),after=sha(states["position"]),
                lost=[pieces.get(k,k) for k in sorted(removed)],
                impact=any(e["kind"]=="arc_mortar_impact" for e in events),
                damage=[dict(side=pieces.get(e["data"]["piece_id"]),hp=e["data"]["current_hp"])
                        for e in events if e["kind"]=="piece_damaged"],
                prompts=states["turns"][0]["answers"],winner=states["result"])


def explore(godot,engine,folder,out):
    p,full,ordered,record = verify(engine,folder)
    out.mkdir()
    scores = [sorted_roots(t) for t in full["tables"]]
    roots = scores[-1]
    moves = {notation(r["action"]):r["action"] for r in full["tables"][-1]}
    names = list(dict.fromkeys([*MAIN,*roots["shots"]]))
    starts = advance(godot,out/"starts",{k:(p,[moves[k]]) for k in names})
    boards = {k:starts[k]["position"] for k in names}
    matched = probes(engine,boards,6)
    future = settle(godot,out/"remaining",boards,matched)
    for k in names:
        compare(roots["scores"][k],-int(matched[k]["value"]),k)
    # Test every tie for the strongest scored shot. After the resisting
    # reply, make a new decision and let Godot apply any actual impact.
    active = {k:boards[k] for k in ["d8d6","e8e7",*roots["shots"]]}
    resistance = probes(engine,active,7)
    opponent = settle(godot,out/"opposition",active,resistance)
    first = {k:r["line"][0] for k,r in resistance.items()}
    replies = advance(godot,out/"replies",{k:(p,[first[k]]) for k,p in active.items()},legal=True)
    plans = {k:r["position"] for k,r in replies.items()}
    answers = probes(engine,plans,7)
    played = settle(godot,out/"follow",plans,answers)
    second = {k:r["line"][0] for k,r in answers.items()}
    shot = "@e7d2"
    action, = [m for m in replies["e8e7"]["legal"] if notation(m)==shot]
    # Evaluate the specifically offered setup only after searching the
    # real response. The defense against it is a second fresh search.
    reply = dict(second,offered=action)
    plans["offered"] = plans["e8e7"]
    actual = advance(godot,out/"responses",{k:(plans[k],[m]) for k,m in reply.items()})
    escape = probes(engine,{"offered":actual["offered"]["position"]},7)
    line = settle(godot,out/"escape",{"offered":actual["offered"]["position"]},escape)
    choice = escape["offered"]["line"][0]
    exit_state = advance(godot,out/"exit",dict(offered=(actual["offered"]["position"],[choice])))
    cases = {k:dict(opponent=compact(resistance[k]),follow=compact(answers[k]),
                    reply=transcript(active[k],replies[k],first[k]),
                    result=transcript(plans[k],actual[k],m)) for k,m in second.items()}
    offered = dict(shot=transcript(plans["offered"],actual["offered"],action),defense=compact(escape["offered"]),
        result=transcript(actual["offered"]["position"],exit_state["offered"],choice))
    result = dict(sources=source(),roots=record,work=[ordered["resolutions"],full["resolutions"]],
                  scores=scores,matched={k:compact(r) for k,r in matched.items()},cases=cases,offered=offered,
                  transcript=sha([starts,future,opponent,replies,played,actual,line,exit_state]))
    save(out/ARCHIVE.name,result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","initial","out"): parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    data = explore(cli.godot.resolve(),cli.engine.resolve(),cli.initial.resolve(),cli.out.resolve())
    print(data["offered"])

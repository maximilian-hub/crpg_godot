"""Verify that remembering a familiar move never prevents the search from choosing it."""
import argparse
from pathlib import Path

from build_dupre_book import players
from build_dupre_loops import ROOT, layout
from check_dupre_horizon import ARCHIVE as LIMITS, parity
from check_dupre_native import compare
from dupre_engine_baseline import verified
from dupre_grants import advance, name, replay
from dupre_loops import CAPACITY, SCRIPT, command, compare_decisions, hinted
from dupre_match_safety import first
from dupre_native_controls import position, unit
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"limits.json"


def sole(side):
    opponent = "black" if side=="white" else "white"
    back = 7 if side=="white" else 0
    pieces = [unit("classic_king",side,back,0,has_moved=True),
              unit("classic_king",opponent,7-back,7,has_moved=True),
              unit("rook",opponent,7-back,1,has_moved=True)]
    return position(side,sorted(pieces,key=lambda v:v["coordinate"]))


def malformed(q,action,danger):
    move = action["action"]
    invalid = [None,False,1,{},[],[{}],[action]*(CAPACITY+1),[dict(option="queen")],
               [dict(action=dict(move,color="black"))],[dict(action=dict(move,kind=1))],
               [dict(action=dict(move,piece_id="missing"))],[dict(action=dict(move,path=[]))],
               [dict(action=dict(move,target=move["from"],path=[move["from"]]))]]
    return [dict(q,tried=value) for value in invalid]+[
        dict(q,tried=[action],opening=action),dict(q,tried=[action],exact=True),
        dict(request("clock",danger,3),tried=[action])]


def stress(godot,out,new,guard,boards):
    cases = {"sole."+side:sole(side) for side in ("white","black")}
    cases.update({k:boards[k] for k in ("knight_white","knight_black","queen_white","queen_black",
                                        "grant_white","grant_black","race")})
    lines,starts,data,finishes = {},{},{},{}
    corrupt = []
    for key,p in cases.items():
        depth = 4 if key.startswith("sole") else 5
        q = request(key,p,depth)
        before, = run_search(new,[q])
        m = before["line"][0]
        a = command(dict(m,color=p["current_turn"]))
        q2 = hinted(q,[a]*CAPACITY)
        after, = run_search(new,[q2])
        compare([before,after],run_search(guard,[q,q2]))
        result = compare_decisions(q2,before,after,lines)
        compare(before["value"],after["value"])
        if key.startswith("sole"):
            compare(m,after["line"][0])
            require(before["depth"]==depth and before["value"]>-990000,"Lost the defense")
            exact, = run_search(new,[dict(q,exact=True)])
            last = exact["tables"][-1]
            compare([m],[r["action"] for r in last if r["value"]>-990000])
            compare([m],[after["tables"][-1][-1]["action"]])
            for row in last:
                move = row["action"]
                tag = sha([p,move])
                starts[tag] = dict(id=tag,position=p,moves=[move],cost=50)
            if key=="sole.white": corrupt = malformed(q,a,boards["wraith43"])
        else:
            require(after["value"]>=999998,"Did not keep the forced win")
            # Both Quarterly boards have a second two-action win by
            # rook movement. Check both routes against the game itself.
            if key.startswith("grant_"):
                require(m.get("grant")=="knight" and after["line"][0]["kind"]==0 and
                        after["line"][0]["piece_id"]!=m["piece_id"],"Unexpected grant alternative")
            else: compare(m,after["line"][0])
            for choice in (before,after):
                move = choice["line"][0]
                tag = sha([p,move])
                starts[tag] = dict(id=tag,position=p,moves=[move],cost=50)
                finishes[tag] = dict(id=tag,position=p,moves=choice["line"],cost=50)
        data[key] = result
    compare([{"status":"unsupported"}]*len(corrupt),run_search(new,corrupt))
    compare([{"status":"unsupported"}]*len(corrupt),run_search(guard,corrupt))
    cuts = []
    for k,p in cases.items():
        if not k.startswith("sole"): continue
        q = request(k,p,4)
        b, = run_search(new,[q])
        repeated = command(dict(b["line"][0],color=p["current_turn"]))
        task = hinted(q,[repeated])
        full, = run_search(new,[task])
        budget = full["iterations"][2]["resolutions"]
        end = full["resolutions"]
        jobs = [dict(task,work=w) for w in (0,1,budget-1,budget,budget+1,end-1,end)]
        results = run_search(new,jobs)
        compare(results,run_search(guard,jobs))
        for cut,r in zip(jobs,results):
            compare(cut["work"],r["resolutions"])
            if cut["work"]==end: compare(full,r)
            else:
                compare("work",r["stop"])
                compare(full["iterations"][:r["depth"]],r["iterations"])
                if r["depth"]>=2: compare(full["line"][0],r["line"][0])
            cuts.append(sha(r))
    (out/"wins").mkdir()
    wins = advance(godot,out/"wins",list(finishes.values()))
    for r in wins:
        task = finishes[r["id"]]
        actor = task["position"]["current_turn"]
        compare(actor,r["result"])
        compare(1_000_000-len(task["moves"]),r["score"])
        require(all(t["actor"]==actor and all(c["owner"]==actor and c["searched"] for c in t["answers"])
                    for t in r["turns"]),"Opponent decision in retained win")
    facts,details,_ = first(godot,out,starts)
    for k,p in cases.items():
        if not k.startswith("sole"): continue
        safe = [tag for tag,s in starts.items() if s["position"]==p and facts[tag]["safe"]]
        compare([data[k]["experiment"]["board"]],safe)
    return dict(results=data,inputs=sha(cases),invalid=len(corrupt),stops=cuts,safety=details,
                finishes=len(wins),winners=sha(wins),replay=replay(godot,out,lines))


def check(godot,baseline,book,direct,trial,out):
    verified(baseline)
    version = layout(book,trial)
    boards = read(baseline/"boards.json")
    old = players(book)[0]/"checks"
    new = trial/"engine/checks"
    guard = trial/"guard/checks"
    out.mkdir()
    limits = stress(godot,out,new,guard,boards)
    regression = parity(old,new,boards,direct)
    # Match the JSON representation in the previous capacity experiment.
    regression["limits"] = {k:dict(v) for k,v in regression["limits"].items()}
    regression["memo"] = list(regression["memo"])
    ref = read(LIMITS)["regression"]
    compare(dict(ref,memo=[ref["memo"][0]]*2),regression)
    return dict(version=version,limits=limits,controls=regression,baseline=digest(LIMITS),script=digest(Path(__file__)),
                history=digest(SCRIPT))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","baseline","book","direct","trial","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = check(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,result)
    print(result["controls"])

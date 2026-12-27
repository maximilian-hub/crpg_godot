"""Test every tie in the rook decision against fresh searches with continuing effects."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from dupre_engine_advance import advance
from dupre_lab_package import version
from dupre_native_coverage import notation
from dupre_native_depth import compare_bounds
from dupre_planning_offense import untimed
from dupre_supplement import digest, read, require, save, sha
from review_dupre_corner import ARCHIVE as CORNER, ROOT, material
from review_dupre_offense import compact, probes, settle, sorted_roots, transcript
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"rook-results.json"
PROTOCOL = ROOT/"rook.json"


def board(corner):
    saved = read(corner/CORNER.name)
    compare(digest(Path("tools/review_dupre_corner.py")),saved["script"])
    actual = saved["cases"]["queen"]["turns"][0]
    row, = [r for r in integers(read(corner/"line0/grade.out")) if r["id"]=="queen"]
    compare(["@e1b7",actual["after"]],[actual["action"],sha(row["position"])])
    return row["position"]


def analyze(godot,engine,corner,out):
    compare(version()["source"],checked(engine)["source"])
    p = board(corner)
    out.mkdir()
    ordered = untimed(engine,p,7)
    full = untimed(engine,p,7,True)
    compare_bounds(ordered,full)
    earlier = read(corner/CORNER.name)["cases"]["queen"]["turns"][1]["search"]
    compare(earlier,compact(ordered))
    scores = [sorted_roots(t) for t in full["tables"]]
    leaders = scores[-1]["leaders"]
    moves = {notation(r["action"]):r["action"] for r in full["tables"][-1]}
    initial = advance(godot,out/"initial",{k:(p,[moves[k]]) for k in leaders})
    rook, = [u["id"] for u in p["pieces"] if u["color"]=="black" and u["coordinate"]==[0,0] and u["type"]=="rook"]
    boards = {k:r["position"] for k,r in initial.items()}
    control = probes(engine,boards,6)
    for k,r in control.items(): compare(-scores[-1]["best"],int(r["value"]),k)
    control_states = settle(godot,out/"control",boards,control)
    trials = {k:dict(root=transcript(p,initial[k],moves[k]),control=compact(control[k]),moves=[]) for k in leaders}
    for ply in range(11):
        decisions = probes(engine,boards,7)
        states = settle(godot,out/("estimate"+str(ply)),boards,decisions)
        if ply==10:
            for k,g in decisions.items():
                x = boards[k]
                trials[k].update(next=compact(g),assessment=sha(states[k]),remaining=x["autonomous_entities"],
                                 material=material(x),actor=x["current_turn"])
            break
        moves_now = {k:r["line"][0] for k,r in decisions.items()}
        next_boards = {}
        replay = advance(godot,out/("play"+str(ply)),{k:(boards[k],[m]) for k,m in moves_now.items()})
        for k,r in replay.items():
            after = r["position"]
            alive = any(u["id"]==rook for u in after["pieces"])
            trials[k]["moves"].append(dict(commit=transcript(boards[k],r,moves_now[k]),rook=alive,events=r["events"],
                                            analysis=compact(decisions[k]),replay=sha(states[k])))
            if r["result"]: trials[k].update(winner=r["result"],material=material(after))
            else: next_boards[k] = after
        boards = next_boards
        if not boards: break
    result = dict(position=sha(p),corner=digest(corner/CORNER.name),script=digest(Path(__file__)),protocol=digest(PROTOCOL),
                  ordered=sha(ordered),exact=sha(full),initial=material(p),control=sha(control_states),
                  scores=scores,games=trials)
    save(out/ARCHIVE.name,result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","trial","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    analyze(args.godot.resolve(),args.engine.resolve(),args.trial.resolve(),args.out.resolve())

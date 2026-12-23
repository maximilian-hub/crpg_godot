"""Exploratory Classic mirrors. Play each next decision on the board actually reached."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_mobility import ROOT, choose, identity, probe
from dupre_mobility_leaf import LINES
from dupre_native_coverage import complete, notation, request
from dupre_native_depth import run_search
from dupre_native_quarterly import Q
from dupre_supplement import read, require, save, sha
from run_dupre_native_search import group
from run_dupre_native_settlement import native


def game(arm, worker, leaf, starts):
    # The first two arms share the original evaluator. Only the offline
    # tie rule needs full windows. Resolve all moves with the control.
    search = leaf/"checks" if arm == "leaf" else worker/"checks"
    board = starts[0]
    trace = []
    for i, template in enumerate(starts):
        compare(template["current_turn"], board["current_turn"])
        compare(template["global_turn_number"], board["global_turn_number"])
        # The public stream seed is keyed to actor and turn alone.
        board = dict(board, random_states=template["random_states"])
        if arm == "control":
            compare(template, board)
        key = arm+"."+str(i)
        task = request(key, board)
        if arm == "root":
            task["exact"] = True
        result, = run_search(search, [task])
        require(complete(result, 5), key)
        replay, = native(worker/"replay", "replay", [dict(id=key, position=board, reject=[],
                                                          reject_options={}, lines={})])
        steps = replay["roots"]
        children, options = {}, []
        for step in steps:
            a = step["command"]["action"]
            child = step["state"]["position"]
            children[identity(a)] = step
            options.append(dict(action=a))
            # Temporary classification only for ordinary Classic decisions.
            # Independently reconstruct and check every final pick in Godot.
            castling = any(p["id"] == a["piece_id"] and p["type"] == "classic_king"
                           and abs(a["from"][1]-a["target"][1]) == 2 for p in board["pieces"])
            if (not castling and step["status"] == "completed" and not child["battle"]["over"]
                    and len(board["pieces"]) == len(child["pieces"])):
                options[-1]["child"] = child
        move = result["line"][0]
        if arm == "root":
            eligible = [m for m in options if "child" in m]
            counts = native(leaf/"checks", "mobility", [m["child"] for m in eligible])
            for m, pair in zip(eligible, counts):
                m["mobility"] = pair[int(board["current_turn"] == "black")]
            row = dict(id=key, moves=options, start=dict(count=0))
            move = choose(row, result["tables"][-1])["after"]
        step = children[identity(move)]
        require(step["status"] == "completed" and not step["state"]["position"]["battle"]["over"],
                "Unexpected prompt or end " + key)
        trace.append(dict(id=key, position=board, move=move, initial=result["line"][0],
                          table=result["tables"][-1] if arm == "root" else []))
        board = step["state"]["position"]
    return trace


def measure(godot, worker, leaf, out):
    starts = [r["public"] for g in read(worker/"openings/out.json") if g["id"] == "classic_king"
              for r in g["decisions"]]
    compare(16, len(starts))
    games = {}
    for arm in ("control", "root", "leaf"):
        games[arm] = game(arm, worker, leaf, starts)
        print(arm, " ".join(notation(v["move"]) for v in games[arm]), flush=True)
    compare([v["played"] for v in read(Q/"mirror.json")["games"]["classic_king"]["turns"]],
            [notation(v["move"]) for v in games["control"]])
    save(out/"games.json", games)
    return verify(godot, out, games)


def verify(godot, out, games):
    features = probe(godot, out, {"root": {r["id"]:r["position"] for r in games["root"]}}, "oracle")
    for r in games["root"]:
        pick = choose(features[r["id"]], r["table"])
        compare(pick["before"], r["initial"])
        compare(pick["after"], r["move"])
    tasks = [dict(id=t["id"], position=t["position"], lines={"played":[t["move"]]}, pair=True)
             for rows in games.values() for t in rows]
    answers = group(godot, out/"replay", tasks, LINES)
    children = {r["id"]:r["children"]["played"] for r in answers}
    for rows in games.values():
        for r, next_row in zip(rows, rows[1:]):
            child = children[r["id"]]
            compare(dict(child, random_states=next_row["position"]["random_states"]), next_row["position"])
    return dict(played={k:[notation(r["move"]) for r in rows] for k, rows in games.items()},
                games=sha(games), replay=sha(answers))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    for name in ("worker", "leaf", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd() not in out.parents and out != Path.cwd(), "Use a temporary folder")
    out.mkdir()
    result = measure(args.godot, args.worker.resolve(), args.leaf.resolve(), out)
    save(out/"mirror.json", result)
    compare(read(ROOT/"mirror.json"), result)

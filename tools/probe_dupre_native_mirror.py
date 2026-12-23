"""Development games on one live headless board per mirror pairing, with the book off."""
import argparse
import json
import os
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import check_play, complete, notation, request
from dupre_native_depth import compare_bounds, run_search
from dupre_native_quarterly import KING, Q
from dupre_supplement import digest, move, read, require, sha
from run_dupre_challenger import stable
from run_dupre_native_search import group
from time_dupre_native_quarterly import freeze

SCENE = "res://tools/dupre_native/quarterly/mirror.gd"
CLASSIC = "classic_king"
PLIES = 16


def analyze(exe,game,opened=None):
    rows = game["decisions"]
    require(len(rows)==PLIES and not game["end"]["battle"]["over"],"Review changed game length")
    tasks = [request(r["id"],r["public"]) for r in rows]
    raw = run_search(exe,tasks)
    if game["id"]==CLASSIC and opened is None:
        opened = run_search(exe,[dict(t,exact=True) for t in tasks])
    turns = []
    for i,(t,row,s) in enumerate(zip(tasks,rows,raw)):
        check_play(dict(t,ms=7000),row,s)
        require(complete(s,5) and row["elapsed_us"]<=7000000,"Review incomplete game")
        a = row["played"]
        require(a["color"]==t["position"]["current_turn"] and
                a["next"]==(rows[i+1]["public"] if i+1<len(rows) else game["end"])["current_turn"],
                "Actor drift")
        summary = dict(ply=i+1,side=a["color"],played=move(a),piece=a["piece_id"],
                       choices=a["choices"],score=int(s["value"]),legal=len(s["tables"][-1]),
                       forecast=[notation(m) for m in s["line"]],work=s["resolutions"])
        if opened is not None:
            compare_bounds(s,opened[i])
            # Ordering and upper bounds alone cannot identify exact ties.
            summary["best"] = [notation(r["action"]) for r in opened[i]["tables"][-1] if r["value"]==s["value"]]
            require(summary["best"][0]==summary["played"],"Different first exact leader")
        turns.append(summary)
    return dict(inputs=sha(tasks),game=sha(stable(game)),searches=sha(raw),
                exact=sha(opened) if opened else None,turns=turns)


def evidence(games):
    return dict(sources={str(p):digest(p) for p in (Q/"checks.json",Path(SCENE[6:]),
                Path("tools/probe_dupre_native_mirror.py"),Path("scripts/state/chess_position_presets.gd"))},
                seed=90210,book=False,depth=5,ms=7000,plies=PLIES,games=games)


def probe(godot,previous,verified,out):
    out.mkdir(parents=True)
    freeze(godot,previous,verified)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(verified/"ext/search.gdextension")
    games = {}
    for name in (CLASSIC,KING):
        game, = group(godot,out/name,[dict(id=name,plies=PLIES)],SCENE,"play")
        games[name] = analyze(verified/"checks",game)
        print(name,[r["played"] for r in games[name]["turns"]],flush=True)
    data = evidence(games)
    (out/"mirror.json").write_text(json.dumps(data,indent=2)+"\n")
    compare(read(Q/"mirror.json"),data,"recorded games")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    for flag in ("coverage","verified","out"):
        ap.add_argument("--"+flag,required=True,type=Path)
    args = ap.parse_args()
    path = args.out.resolve()
    require(Path.cwd() not in path.parents and path!=Path.cwd(),"Use a temporary directory")
    probe(args.godot,args.coverage.resolve(),args.verified.resolve(),path)

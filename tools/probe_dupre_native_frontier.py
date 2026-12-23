"""Would the player actually play the last move of an earlier Classic forecast?"""
import argparse
import json
import os
from pathlib import Path

from check_dupre_native import RULES, compare
from dupre_native_coverage import COVERAGE, INVENTORY, OPENINGS, check_play, complete, request
from dupre_native_depth import PLAYER, play_request, run_search
from dupre_supplement import digest, move, read, require, sha
from run_dupre_native_coverage import CHECKS
from run_dupre_native_search import group
from time_dupre_native_coverage import freeze, schedule


def probe(godot,folder,out):
    out.mkdir(parents=True)
    boards = read(folder/"boards.json")
    freeze(godot,folder,schedule(boards),boards)
    results = read(COVERAGE/"timing.json")["cases"]
    repeat = read(COVERAGE/"repeat.json")["cases"]
    tests = []
    for name in OPENINGS:
        lines = {d:results[name][d]["line"] for d in ("3","5")}
        for d,line in lines.items():
            compare(line,repeat[name][d]["line"])
            require(len(line)==int(d),"Terminal extension or truncated forecast")
        tests.append(dict(id=name,position=boards[name],lines=lines))
    # Obtain boards from the original legal line in Godot. The fresh search
    # gets no prefix, prior score, proposed continuation or refutation.
    prepared = group(godot,out/"positions",tests,RULES)
    tasks = []
    facts = {}
    for r in prepared:
        for d,steps in r["lines"].items():
            require(len(steps)==int(d) and all(s["status"]=="completed" for s in steps),"Unsettled line")
            tag = r["id"]+"."+d
            p = steps[-2]["state"]["position"]
            require(p["current_turn"]==boards[r["id"]]["current_turn"],"Changed turn")
            tasks.append(request(tag,p,int(d)))
            facts[tag] = dict(forecast=move(steps[-1]["command"]["action"]))
    # The live CPU recomputes public stream seeds for each new root.
    public = group(godot,out/"snapshots",tasks,INVENTORY)
    for t,r in zip(tasks,public):
        compare(dict(t["position"],random_states=r["position"]["random_states"]),r["position"],r["id"])
        t["position"] = r["position"]
        facts[t["id"]]["public"] = sha(r["position"])
    exe = folder/"checks"
    ordinary = run_search(exe,tasks)
    opened = run_search(exe,[dict(t,exact=True) for t in tasks])
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(folder/"ext/search.gdextension")
    batch = list(map(play_request,tasks))
    rows = group(godot,out/"fresh",batch,PLAYER,"play")
    for t,r,s,exact in zip(batch,rows,ordinary,opened):
        check_play(t,r,s)
        require(complete(s,t["depth"]) and s["value"]==exact["value"],"Incomplete comparison")
        f = facts[t["id"]]
        table = exact["tables"][-1]
        old, = [v for v in table if move(v["action"])==f["forecast"]]
        require(old["bound"]=="exact" and old["value"]<=s["value"],"Missing comparison")
        f.update(played=move(r["played"]),fresh_value=s["value"],forecast_value=old["value"],
                 line=[move(a) for a in s["line"]],roots=len(table),comparison=sha(exact))
        print(t["id"],f["forecast"],f["forecast_value"],f["played"],f["fresh_value"])
    report = dict(checks=digest(CHECKS),source=digest(Path(__file__)),inputs=sha(tests),results=facts)
    (out/"frontier.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--verified",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    args = ap.parse_args()
    probe(args.godot,args.verified.resolve(),args.out.resolve())

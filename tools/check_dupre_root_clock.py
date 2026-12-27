"""Replay every submitted ordering trial and compare the actual wait at common pace."""
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_deeper_timed import turns
from dupre_engine_advance import advance
from dupre_lab_play import confirm, replay
from dupre_native_coverage import notation
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_timed import MIDDLE, PROOF, immediate, route, stats
from time_dupre_planning import labs
from time_dupre_root_order import (BATCHES, CONTROL, PACK, PACKED, PLAYERS, PROFILES,
                                   TARGETS, TRAPS, arguments, collect)


def samples(boards,mode,games):
    requests = []
    cases = []
    for game in games:
        k = game["id"]
        p = boards[k]
        for i,r in enumerate(turns(game)):
            requests.append((p,r,TARGETS[mode]))
            cases.append((k,i))
            p = r.get("after",r["settled"])
    return requests,cases


def pursuit(game,initial,expected):
    # Hold the attacker and interval fixed. A different king path
    # is a recorded change, and must survive the same activations.
    path,commands = [],[]
    k = game["id"]
    defender = k.split(".")[1]
    compare(defender,initial["current_turn"])
    length = int(k[0])
    for r in game["turns"]:
        cmd = route(r)
        commands.append(cmd)
        path.append(notation(cmd))
        if "reply" not in r: continue
        compare(expected["moves"][len(path)],r["reply"])
        king, = [piece for piece in r["settled"]["pieces"] if piece["type"]=="wraith_king"]
        row,col = king["coordinate"]
        target = [row,7-col]
        require(col in (3,4) and king["color"]!=defender,"Unexpected attacker")
        reply = {"piece_id":king["id"],"kind":0,"from":[row,col],"target":target,"path":[target]}
        compare(r["reply"],notation(reply))
        path.append(r["reply"])
        commands.append(reply)
    end = r.get("after",r["settled"])
    survived = len(path)==length and not end["battle"]["over"] and end["current_turn"]==defender
    return (initial,commands),end,dict(moves=path,unchanged=path==expected["moves"],
                                       survived=survived,winner=end["battle"]["result"])


def escapes(godot,grade,trials,boards):
    fixed = read(PROOF)["long"]["follow"]
    jobs,ends,results = {},{},{}
    for (name,batch,mode),games in trials.items():
        for g in games:
            k = g["id"]
            if k not in TRAPS: continue
            key = "/".join((name,batch,mode,k))
            job,end,summary = pursuit(g,boards[k],fixed[k+"/7"])
            tag = sha(job)
            jobs[tag] = job
            compare(end,ends.setdefault(tag,end))
            results[key] = dict(summary,route=tag)
    compare(len(TRAPS)*len(trials),len(results))
    rows = advance(godot,grade/"escapes",jobs)
    for tag,row in rows.items(): compare(ends[tag],row["position"])
    return results


def panel(rows):
    cases = {}
    for case in dict.fromkeys(r["case"] for r in rows):
        plays = [r for r in rows if r["case"]==case]
        compare(3,len(plays))
        cases[case] = dict(moves=[r["move"] for r in plays],depths=[r["depth"] for r in plays],
                           times_us=[r["commit_us"] for r in plays],work=[r["work"] for r in plays])
    middles = Counter(t["case"] for t in rows if t["depth"]>=7 and t["case"] in MIDDLE and t["commit_us"]<=7_000_000)
    return dict(original=stats([r for r in rows if r["case"] in PACKED]),pack=stats(rows),cases=cases,
                middles=[k for k in MIDDLE if middles[k]>=2])


def summarize(batches):
    results = {}
    for player in PLAYERS:
        results[player] = {}
        for mode in PROFILES:
            all_rows = [r for batch in BATCHES for r in batches["/".join((player,batch,mode))]]
            roots = [r for r in all_rows if not r["index"] and r["case"] in PACK]
            compare(72,len(roots))
            report = panel(roots)
            report["all"] = stats(all_rows)
            report["batches_us"] = [sum(r["commit_us"] for r in roots if r["batch"]==batch) for batch in BATCHES]
            report["rook"] = [r["move"] for r in all_rows if r["case"]=="summon"]
            results[player][mode] = report
    return results


def problems(batches,safety):
    problems = []
    for key,rows in batches.items():
        for r in rows:
            k = r["case"]
            issue = []
            if r["commit_us"]>7_000_000 or r["player"]!="worker" or r["reason"]: issue.append("delivery")
            check = safety[r["after"]]
            if check["losses"] or (check["winner"] and check["winner"] not in (r["actor"],"draw")):
                issue.append("exposure")
            if k in ("win44","race") and r["winner"]!=r["actor"]: issue.append("immediate")
            if k in ("later.white","later.black") and r["verification"]!="reply_win": issue.append("short")
            for sample,move in (("cannon158","d3a6"),("promotion","c6c7"),("charge48","@h8b8"),("quarterly100","e1e2")):
                if k==sample and r["move"]!=move: issue.append("review")
            if k.startswith("knight_") and not r["move"].endswith("=knight"): issue.append("underpromotion")
            if issue: problems.append(dict(trial=key,case=k,action=r["move"],flags=issue))
    return problems


def check(godot,out,base,arms,package,baseline,corner,grade):
    labs(godot,base,package)
    boards,players,trials,seal = collect(out,base,arms,package,baseline,corner)
    batches,proofs,lines,safety = {},{},{},{}
    grade.mkdir()
    for (name,batch,mode),games in trials.items():
        requests,cases = samples(boards,mode,games)
        verified = confirm(players[name],requests,proofs,lines)
        compare(len(cases),len(verified))
        for (case,i),t,(_,r,_) in zip(cases,verified,requests):
            tag = sha([r["settled"],t["actor"]])
            safety[tag] = dict(id=tag,position=r["settled"],actor=t["actor"])
            t.update(after=tag,case=case,index=i,partial=r["forecast"].get("pair"),batch=batch)
        batches["/".join((name,batch,mode))] = verified
    checks = immediate(godot,grade,safety)
    results = summarize(batches)
    routes = escapes(godot,grade,trials,boards)
    issues = problems(batches,checks)
    for tag,r in routes.items():
        if not r["survived"] or (tag.startswith(CONTROL+"/") and not r["unchanged"]):
            issues.append(dict(trial=tag,flags=["pursuit"],moves=r["moves"]))
    report = dict(script=digest(Path(__file__)),seal=seal,batches=batches,profiles=results,
                  replay=replay(godot,grade,proofs,lines),safety=checks,escapes=routes,issues=issues)
    save(grade/"timed.json",report)
    print(report["issues"],report["replay"])
    for k,v in results.items():
        print(k,{name:row["pack"] for name,row in v.items()})


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--grade",type=Path,required=True)
    args = parser.parse_args()
    check(*(getattr(args,k).resolve() for k in ("godot","out","base","arms","package","baseline","corner","grade")))

"""Reopen the exact root windows in the quiet rook sequence, then renew the defense."""
import argparse
from pathlib import Path

from build_dupre_book import players
from check_dupre_book import compare_iteration
from check_dupre_book_play import question
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_engine_advance import advance
from dupre_native_coverage import complete, notation, request
from dupre_pace import TARGETS
from dupre_repertoire import ROOT
from dupre_supplement import digest, read, require, save, sha
from review_dupre_corner import material
from review_dupre_offense import compact, probes, settle, sorted_roots
from time_dupre_book_games import CLOCK, play

PLAN = ROOT/"rook.json"
REPORT = ROOT/"rook-results.json"


def grade(godot,book,direct,source,out):
    header,series = play(book,direct,source)
    compare(sha(header),read(CLOCK)["seal"])
    engine,_,version = players(book)
    spec = read(PLAN)
    game = series[spec["source"]]
    recorded = read(CLOCK)["results"][spec["source"]]["rows"]
    out.mkdir()
    controls,games,requests,starts = {},{},{},{}
    for n in spec["primaries"]:
        t = game["turns"][n-1]
        original = recorded[n-1]
        prefix = str(n)+"/"
        p = t["public"]
        q = question(t,TARGETS[game["pace"]])
        require("opening" in q and original["reason"]=="search_preferred_other","Missing comparison")
        original_request = request(str(n),p,7)
        advised,plain,exact = run(engine,[q,original_request,dict(original_request,exact=True)])
        scores = [sorted_roots(table) for table in exact["tables"]]
        for r in (advised,plain,exact):
            require(complete(r,7),"Short opening decision")
            for roots,truth,it in zip(r["tables"],exact["tables"],r["iterations"]):
                if r is exact:
                    compare(max(t["value"] for t in truth),it["score"])
                    require(any(t["action"]==it["line"][0] and t["value"]==it["score"] for t in truth),
                            "Full window principal move was not optimal")
                else:
                    compare_iteration(roots,truth,it)
            requests[prefix+str(len(requests))] = p,r["line"]
        best = scores[-1]
        compare(original["move"],notation(advised["line"][0]))
        require(original["move"] in best["leaders"],"Played a suboptimal move at the same depth")
        moves = {notation(r["action"]):r["action"] for r in exact["tables"][-1]}
        for k in best["leaders"]: starts[prefix+k] = p,[moves[k]]
        controls[str(n)] = dict(position=sha(p),scores=scores,proposed=original["proposed"],play=compact(advised),
                                control=compact(plain),full=compact(exact),
                                prior=[notation(r["line"][0]) for r in advised["iterations"]],
                                tied_upper=sum(t["bound"]=="upper" and t["value"]==best["best"]
                                               for t in advised["tables"][-1]))
    replay = advance(godot,out/"reference",requests)
    for label,t in replay.items(): compare(controls[label.split("/")[0]]["scores"][-1]["best"],t["score"])
    boards = advance(godot,out/"moves",starts)
    replies = {k:t["position"] for k,t in boards.items()}
    prior = probes(engine,replies,6)
    for key,r in prior.items():
        compare(-controls[key.split("/")[0]]["scores"][-1]["best"],int(r["value"]))
    after = settle(godot,out/"control",replies,prior)
    fresh = probes(engine,replies,7)
    challenge = settle(godot,out/"challenge",replies,fresh)
    for k,r in fresh.items():
        p = challenge[k]["position"]
        games[k] = dict(control=compact(prior[k]),renewed=compact(r),black=-int(r["value"]),
                        hp={h["color"]:h["current_hp"] for h in p["pieces"] if h["type"]=="classic_king"},
                        balance=material(p),winner=p["battle"]["result"])
    return dict(tool=digest(Path(__file__)),protocol=digest(PLAN),player=version,input=digest(CLOCK),
                roots=controls,games=games,check=sha([replay,boards,after,challenge]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = grade(*(getattr(args,k).resolve() for k in keys))
    save(args.out/REPORT.name,result)
    print("Compared",len(result["games"]),"leaders")

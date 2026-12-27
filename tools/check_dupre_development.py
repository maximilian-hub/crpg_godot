"""Verify root-order experiments against every known opening score and renewed choice."""
import argparse
from pathlib import Path

from build_dupre_book import players
from build_dupre_development import ROOT, engines
from check_dupre_book import compare_iteration
from check_dupre_book_play import question
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_grants import name, replay
from dupre_native_coverage import complete, request
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from review_dupre_book_rook import PLAN, REPORT
from review_dupre_offense import compact, sorted_roots
from time_dupre_book_games import CLOCK, play

DIAGNOSIS = ROOT/"diagnosis.json"


def inspect(ref,candidate,exact,p,archive,number,lines):
    # Only the order of equal-priority moves can change from iteration four.
    compare(ref["iterations"][:3],candidate["iterations"][:3])
    compare(ref["tables"][:3],candidate["tables"][:3])
    require(complete(candidate,7),"Short diagnostic")
    compare([7,7],[len(candidate["tables"]),candidate["attempted"]])
    for table,truth,it in zip(candidate["tables"],exact["tables"],candidate["iterations"]):
        compare_iteration(table,truth,it)
        lines[sha([p,it["score"],it["line"]])] = p,it,False
    compare([candidate["iterations"][-1]["score"],candidate["iterations"][-1]["line"]],
            [candidate["value"],candidate["line"]])
    move = name(candidate["line"][0])
    old = name(ref["line"][0])
    cases = archive["games"]
    def score(action): return cases[str(number)+"/"+action]["black"]
    return dict(compact(candidate),change=candidate["resolutions"]-ref["resolutions"],
                former=old,prior=score(old),renewed=score(move),
                path=[name(it["line"][0]) for it in candidate["iterations"]])


def qualifies(arm):
    for frame,rook in ((12,"h8g8"),(14,"g8h8")):
        row = arm[str(frame)]["on"]
        if row["renewed"]<row["prior"]: return False
        require(row["former"]==rook,"Lost the excursion from the control")
    return any(arm[str(n)]["on"]["line"][0]!=arm[str(n)]["on"]["former"] for n in (12,14))


def grade(godot,book,trials,direct,source,out):
    controls,series = play(book,direct,source)
    compare(sha(controls),read(CLOCK)["seal"])
    archive = read(REPORT)
    engine,_,version = players(book)
    compare(version,archive["player"])
    candidates = engines(trials,book)
    spec = read(PLAN)
    game = series[spec["source"]]
    out.mkdir()
    lines,limited = {},{}
    results = {k:{} for k in candidates}
    for n in spec["primaries"]:
        t = game["turns"][n-1]
        p = t["public"]
        known = archive["roots"][str(n)]
        compare(known["position"],sha(p))
        on,off = question(t,TARGETS[game["pace"]]),request(str(n),p,7)
        require("opening" in on,"Missing book action")
        tiny = [dict(on,work=w) for w in (0,1,32)]
        ref,plain,exact,*baseline = run(engine,[on,off,dict(off,exact=True),*tiny])
        compare(known["scores"],[sorted_roots(table) for table in exact["tables"]])
        compare(known["play"],compact(ref))
        compare(known["control"],compact(plain))
        for k,player in candidates.items():
            fresh,free,*early = run(player,[on,off,*tiny])
            compare(baseline,early)
            limited[k+"/"+str(n)] = sha(early)
            results[k][str(n)] = dict(on=inspect(ref,fresh,exact,p,archive,n,lines),
                                      off=inspect(plain,free,exact,p,archive,n,lines))
    keep = [k for k,rows in results.items() if qualifies(rows)]
    return dict(builds=read(trials/"builds.json"),tool=digest(Path(__file__)),input=digest(REPORT),
                results=results,limits=limited,follow=keep,replay=replay(godot,out,lines))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    args = ("godot","book","trials","direct","source","out")
    for key in args: parser.add_argument("--"+key,type=Path,required=True)
    cli = parser.parse_args()
    data = grade(*(getattr(cli,k).resolve() for k in args))
    save(cli.out/DIAGNOSIS.name,data)
    print(data["follow"],data["replay"])

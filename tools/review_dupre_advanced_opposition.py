"""Give changed Advanced decisions the same unadvised control defenses after settlement."""
import argparse
from collections import defaultdict
from pathlib import Path

from build_dupre_book import players
from check_dupre_native import compare
from review_dupre_alternatives import challenge, original, review
from dupre_supplement import digest, read, require, save, sha


def paired(rows):
    # A different route may converge on the same child. Retain it as a
    # disagreement and let renewed play report the tie. Count all distinct
    # clock-dependent answers, including when an answer is shared.
    groups = defaultdict(lambda:{"openings":{},"advanced":{}})
    for k,t in rows.items():
        require("board" in t,"No verified submission on "+k)
        branch = groups[t["case"],t["pace"]][t["player"]]
        risks = {key:t[key] for key in ("safe","winner","material","hp","retained")}
        result = dict(move=t["move"],board=t["board"],risks=risks)
        compare(result,branch.setdefault(t["action"],result))
    unique = {}
    for (k,mode),sets in groups.items():
        x,y = sets.values()
        require(x and y,"Unpaired position")
        for a,v in x.items():
            for b,w in y.items():
                if a==b:
                    compare(v,w)
                    continue
                code = sha([k,a,b])
                prior = unique.setdefault(code,dict(key=k,players={review.CONTROL:v,"experiment":w},samples=[]))
                compare(prior["players"],{review.CONTROL:v,"experiment":w})
                prior["samples"].append(mode)
    return unique


def contests(data,section):
    if section=="visits":
        tests = data["changed"]
        compare("prior",review.CONTROL)
    else:
        compare(data["verified"],sha(data["rows"]))
        tests = paired(data["rows"])
        actors = {}
        for r in data["rows"].values(): compare(r["side"],actors.setdefault(r["case"],r["side"]))
        for q in tests.values(): q["actor"] = actors[q["key"]]
    return tests


def test(godot,book,source,out,section):
    file = source/(section+"-checked.json")
    data = read(file)
    boards = read(source/"positions.json")
    compare(data["positions"],sha(boards))
    tests = contests(data,section)
    out.mkdir(exist_ok=True)
    engine,_,version = players(book)
    report = challenge(godot,engine,out,tests,boards,original,"experiment") if tests else {}
    result = dict(method=digest(Path(__file__)),source=digest(file),opponent=version["source"],
                  pairs=tests,report=report)
    save(out/(section+"-opposition.json"),result)
    print(report.get("summary",{}),flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","source","out"): cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--section",choices=("visits","clock","opening","middles"),required=True)
    args = cli.parse_args()
    test(args.godot.resolve(),args.book.resolve(),args.source.resolve(),args.out.resolve(),args.section)

"""Verify both colors of Charge and Rage, terminal search and the Charge 48 proof."""
import argparse
from copy import deepcopy
from pathlib import Path

from build_dupre_engine import ROOT as ENGINE, checked
from check_dupre_native import compare
from dupre_engine_baseline import verified
from dupre_engine_cases import (all_actions, files, group, leaf_checks, native, resource,
                                stats, verify, walk)
from dupre_minotaur import ROOT, SEED, controls, generated, pairs
from dupre_supplement import read, require, save, sha
from run_dupre_mixed import probe

LOCK = ROOT/"protocol.json"
ARCHIVE = ROOT/"rules.json"
PROOF = ROOT/"proof.json"
REPLIES = ROOT/"replies.gd"
OPENINGS = ENGINE/"openings.gd"


def sources():
    return files([LOCK,Path(__file__),Path("tools/dupre_minotaur.py"),OPENINGS,REPLIES,
                  Path("scripts/core/pure/minotaur_core_rules.gd")])


def openings(godot,out):
    jobs = [dict(id="start."+a+"."+b,white=a,black=b) for a,b in pairs()]
    return {r["id"]:r["position"] for r in group(godot,out/"armies",jobs,resource(OPENINGS))}


def proof(godot,out,board):
    row, = group(godot,out/"objections",[dict(id="charge48",position=board)],resource(REPLIES))
    roots = row["roots"]
    compare(22,len(roots))
    safe, = [r for r in roots if not r["immediate"]]
    compare(["@h8b8",66,96],[safe[k] for k in ("first","primaries","answers")])
    compare(["f7d6","f7d8"],sorted(r["move"] for r in safe["forced"]))
    for line in safe["forced"]:
        compare(23,len(line["replies"]))
        require(all(t["answer"]["move"].startswith(line["move"][2:]) for t in line["replies"]),
                "A different piece delivered the final blow")
    if PROOF.exists(): compare(read(PROOF),row)
    save(out/"proof.json",row)
    return dict(actions=len(roots),replies=sum(t["primaries"] for t in roots),
                outcomes=sum(t["answers"] for t in roots),steps=row["steps"],transcript=sha(row))


def rollbacks(exe,rows):
    cases,expected = [],[]
    for row in rows:
        if row["id"].split(".")[0] not in ("mirror","chain","wave","contact_short","pass_end","overlap"): continue
        step = next(t for t in row["roots"] if any(
            e["kind"]=="automatic_reaction_started" for e in t["events"]))
        state = deepcopy(row["initial"])
        state["sequence"] = 2147483647
        cases.append(probe(state,[step]))
        expected.append([dict(command=step["command"],events=[],status="unsupported",unchanged=True)])
    compare(12,len(cases))
    compare(expected,native(exe,"samples",cases))
    return dict(cases=len(cases),inputs=sha(cases))


def assertions(rows):
    cases = {r["id"]:stats(r) for r in rows if not r["id"].startswith(("mix.","start."))}
    for color in ("white","black"):
        def key(label): return label+"."+color
        for label in ("contact_short","contact_win","chase","wave","raise","damage","spike","pass_chase"):
            require(cases[key(label)]["automatic"]>0,key(label))
        for label in ("contact_wall","stunned","suppress","pass_both"):
            compare(0,cases[key(label)]["automatic"])
        for label in ("trap","contact_loss"):
            compare(1,len(cases[key(label)]["losses"]))
        for label in ("chain","blast","pass_win","contact_win","lethal"):
            compare(1,len(cases[key(label)]["wins"]))
        for label in ("chain","mirror"):
            compare(6,cases[key(label)]["automatic"])
        for label in ("wave","raise","pass_win","pass_both","pass_chase","pass_end"):
            require(cases[key(label)]["passes"]>0,key(label))
        compare({"split":52},cases[key("wave")]["prompts"])
        pair = next(r for r in rows if r["id"]==key("pass_end"))
        require(any(sum(e["kind"]=="battle_finished" for e in t["events"])==2
                    for t in pair["roots"]),"Review the pass-pursuit exception "+color)
    compare([],cases["charge48"]["wins"])
    compare(1,len(cases["win44"]["wins"]))
    return cases


def check(godot,baseline,engine,sanitized,out):
    verified(baseline)
    out.mkdir()
    boards = read(baseline/"boards.json")
    starts = openings(godot,out)
    save(out/"starts.json",starts)
    cases = [dict(id=k,position=v,lines={}) for k,v in
             [("charge48",boards["charge48"]),("win44",boards["win44"]),*starts.items()]]
    cases += controls()+generated()
    report = dict(sources=sources(),seed=SEED,inputs=sha(cases),openings=sha(starts))
    report["proof"] = proof(godot,out,boards["charge48"])
    print(len(cases),"boards",report["proof"],flush=True)
    rows = all_actions(godot,out,cases)
    report["cases"] = assertions(rows)
    report.update(verify(engine,sanitized,rows,rollbacks))
    report["leaves"] = leaf_checks(godot,out,rows)
    compare(report["source"],checked(engine)["source"])
    compare(report["sources"],sources())
    if ARCHIVE.exists():
        old = read(ARCHIVE)
        for k in ("proof","inputs","openings","cases","optimized","sanitized"): compare(old[k],report[k])
    save(out/"rules.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","baseline","engine","sanitized","out"): parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    data = check(*(p.resolve() for p in (args.godot,args.baseline,args.engine,args.sanitized,args.out)))
    print(data["leaves"]["children"]["found"],"immediate wins on replies")

"""Isolate regular Dupré's Think time with and without unsupported-roster routing."""
import argparse
from pathlib import Path
import json

from run_dupre_slime_desktop import (ARCHIVE as DESKTOP, PREVIEW, ROOT, compare, digest, read,
                                     require, run, save, sha, stage, substitute, verify)

ARCHIVE = ROOT/"regular.json"


def sources():
    return {str(p):digest(p) for p in [ROOT/"regular.gd",Path("scripts/ai/dupre_ai_brain.gd"),
                                      Path("scripts/ai/lemay_ai_brain.gd"),
                                      Path("scripts/ai/dupre_move_policy.gd"),DESKTOP,
                                      Path("tools/probe_dupre_wraith_desktop.py")]}


def check(report):
    compare(report["sources"],sources())
    compare(["fallback","direct","direct","fallback","fallback","direct"],
            [row["route"] for row in report["results"]])
    for row in report["results"]:
        t = row["trace"]
        require(row["budget_ms"]==300 and row["max_gap_us"]>0 and
                0<t["begin_search"]<=t["ranking"]<=t["selection"]<=t["root_preparation"]<=
                t["reply_search"]<=t["thought_changed"]<=row["elapsed_us"],"Incomplete Think trace")


def measure(godot,handoff,desktop,out):
    out = out.resolve()
    require(Path.cwd() not in out.parents and out!=Path.cwd() and not out.exists(),"Use a fresh temporary directory")
    reference = read(DESKTOP)
    verify(reference)
    cases = read(desktop/"after/cases.json")
    compare(reference["inputs"],sha(cases))
    stage(godot,handoff,out,False)
    substitute(ROOT/"regular.gd",out/"check.gd",
               [("res://"+str(PREVIEW/"check.gd"),str(out/"base.gd"))])
    save(out/"cases.json",{"wraith42":cases["wraith42"]})
    game = run(godot,out,False,False)
    report = dict(sources=sources(),results=game["results"],raw=sha(game))
    check(report)
    (out/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
    for row in report["results"]:
        t = row["trace"]
        print(row["route"],"Think",row["elapsed_us"],"ranking",t["selection"]-t["ranking"],"max gap",row["max_gap_us"])


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",required=True)
    for k in ("handoff","desktop","out"): p.add_argument("--"+k,type=Path,required=True)
    args = p.parse_args()
    measure(args.godot,args.handoff,args.desktop,args.out)

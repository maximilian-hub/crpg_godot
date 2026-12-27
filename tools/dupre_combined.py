"""Capture complete, repeatable results for the combined eight-king search."""
import argparse
from pathlib import Path

from build_dupre_combined import engines
from check_dupre_grants import controls
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_finish import controls as wins
from dupre_native_coverage import request
from dupre_proofs import verified
from dupre_root_order import CONDITIONS, positions, search
from dupre_strategy import LABEL, bind, evidence
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import OPTIONS
from time_dupre_grants import panel
from time_dupre_transfer import panels

SETS = ("extras",*CONDITIONS)


def roster(baseline,corner,public):
    tests,_ = positions(baseline,corner,public)
    cases = panels()
    cases.update(panel())
    extras = {k:v["position"] for k,v in cases.items()}
    extras.update({"short."+k:p for k,p in wins().items()})
    extras.update({"grant."+k:p for k,p in controls().items()})
    tests.update(extras=extras)
    return tests


def collect(folder,baseline,corner,public,out):
    out.mkdir()
    _,engine,_ = engines(folder)
    tests = roster(baseline,corner,public)
    log = dict(version=read(folder/"builds.json"),script=digest(Path(__file__)),
               inputs={k:sha(v) for k,v in tests.items()},searches={})
    for key in SETS:
        positions = tests[key]
        if key=="extras":
            tasks = [request(k,p,7) for k,p in positions.items()]
            results = dict(zip(positions,run(engine,tasks)))
        else:
            results = search(engine,tests,key)
        compare(list(positions),list(results))
        save(out/(key+".json"),results)
        log["searches"][key] = sha(results)
        print(key,len(results),sum(r.get("resolutions",0) for r in results.values()),
              sum(r.get("verification")==LABEL for r in results.values()),flush=True)
    save(out/"index.json",log)


def sealed(folder,tests,out):
    engines(folder)
    log = read(out/"index.json")
    compare([read(folder/"builds.json"),digest(Path(__file__)),{k:sha(v) for k,v in tests.items()}],
            [log[k] for k in ("version","script","inputs")])
    result = {k:read(out/(k+".json")) for k in SETS}
    compare(log["searches"],{k:sha(v) for k,v in result.items()})
    return result


def attest(r,tree):
    move = r["line"][0]
    if "grant" not in move: return bind(r,tree)
    # The winning tree must choose the actor's submitted movement, and
    # cannot depend on another response by the same side. The same
    # option sequence is separately checked by the command oracle.
    s = tree["summary"]
    owned = {k:n for k,n in s["answers"].items() if k.startswith(tree["side"]+"/")}
    compare({tree["side"]+"/movement_type_grant":1},owned)
    require(move["kind"]==1 and move["grant"] in OPTIONS and
            len(tree["tokens"])>1 and tree["tokens"][1]==OPTIONS.index(move["grant"])+1,
            "Winning strategy for a different grant")
    remaining = {k:v for k,v in s["answers"].items() if k not in owned}
    bind(r,dict(tree,summary=dict(s,answers=remaining)))


def prove(godot,out,rows):
    tests,answers = {},{}
    for k,(p,r) in rows.items():
        claim = evidence(p,r)
        if claim: tests[k],answers[k] = claim
    if not tests: return {}
    proofs = verified(godot,out,tests,answers)
    for k,t in proofs.items(): attest(rows[k][1],t)
    return proofs


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("folder","baseline","corner","public","out"): parser.add_argument("--"+k,type=Path,required=True)
    return parser


def args_of(args):
    return [getattr(args,k).resolve() for k in ("folder","baseline","corner","public","out")]


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    collect(*args_of(args))

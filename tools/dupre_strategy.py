"""Build an isolated proof experiment and check published strategies in the pure rules."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import ROOT as ENGINE, SRC, build, checked, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_native_coverage import route_key
from dupre_proofs import goal, verified
from dupre_supplement import digest, read, require, save, sha

ROOT = ENGINE/"strategy"
POLICY = ROOT/"protocol.json"
PATCH = ROOT/"prover.patch"
PARENT = ENGINE/"finish/checks.json"
LABEL = "strategy_win"


def prepare(parent,dest):
    compare(read(PARENT)["source"],sha(files(parent)))
    shutil.copytree(parent,dest)
    apply(dest,PATCH)
    before,after = files(parent),files(dest)
    compare(["search.cpp","search.hpp","search_wire.cpp"],[k for k,v in after.items() if before.get(k)!=v])
    return sha(after)


def build_trial(godot,parent,out):
    out.mkdir()
    src = out/"src"
    expected = prepare(parent,src)
    a = build(out/"engine",src,godot=godot)
    b = build(out/"guard",src,sanitize=True)
    compare([expected]*2,[a["source"],b["source"]])
    return expected


def evidence(p,r):
    # Replaying a strategy for a different primary cannot justify the
    # move actually chosen. The pure rules derive the legal index anew.
    n = r.get("strategy_work",0)
    require(0<=n<=min(65536,max(64,(r["resolutions"]-n)//4)),"Unbounded proof cost")
    if r["verification"]!=LABEL:
        require(not {"strategy","strategy_size"}.intersection(r),"Unpublished proof leaked")
        return
    require(r["status"]=="completed" and not r["stop"] and not r.get("proof"),"Incomplete proof")
    d = r["depth"]
    length = len(r["line"])
    compare([d,d],[r["attempted"],len(r["iterations"])])
    require(3<=d<7 and 3<=length<=min(7,d+1) and r["value"]==1000000-length and
            0<len(r["strategy"])==r["strategy_size"]<=n,"Invalid strategy depth or size")
    compare([r["line"],r["value"]],[r["iterations"][-1]["line"],r["iterations"][-1]["score"]])
    require(any(t["action"]==r["line"][0] and t["value"]==r["value"] and t["bound"]=="exact"
                for t in r["tables"][-1]),"Unscored first action")
    require("promotion" not in r["line"][0],"Claimant promotion")
    return goal(p,p["current_turn"],True,length,limit=n),dict(status="candidate",work=n,tokens=r["strategy"])


def bind(r,tree):
    first, = tree["summary"]["roots"]
    compare(route_key(r["line"][0]),route_key(first["action"]))
    require(all(not k.startswith(tree["side"]+"/") for k in tree["summary"]["answers"]),
            "Proof depends on the claimant's response policy")
    compare(r["strategy_size"],tree["summary"]["all"]+tree["summary"]["selected"])


def prove(godot,out,board_rows):
    tests,answers = {},{}
    for k,(p,r) in board_rows.items():
        claim = evidence(p,r)
        if claim: tests[k],answers[k] = claim
    if not tests: return {}
    results = verified(godot,out,tests,answers)
    for k,tree in results.items(): bind(board_rows[k][1],tree)
    return results


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--parent",type=Path,default=SRC)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    print(build_trial(args.godot.resolve(),args.parent.resolve(),args.out.resolve()))

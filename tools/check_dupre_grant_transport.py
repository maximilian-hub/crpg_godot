"""Quarterly move identity after the game exports a fresh position."""
import argparse
from collections import Counter
from pathlib import Path

import build_dupre_guided_grants as build
import check_dupre_guided_grants as trial
from check_dupre_native import compare
from dupre_forcing import clean
from dupre_supplement import digest,require,sha
from time_dupre_advanced_regular import stamp


def change_order(b,owner,offset):
    """The board and the identities stay the same. Only insertion order changes."""
    pool = [p for p in b["pieces"] if p["color"]==owner]
    later = iter(pool[offset:]+pool[:offset])
    return dict(b,pieces=[next(later) if p["color"]==owner else p for p in b["pieces"]])


def exercise(godot,out,b,depth,portable,owner):
    orders = [change_order(b,owner,i) for i in range(sum(p["color"]==owner for p in b["pieces"]))]
    cases = {str(i):trial.check.hint(v,depth,portable) for i,v in enumerate(orders)}
    rows = dict(zip(cases,trial.check.run(out,"verify",list(cases.values()))))
    require(all(r["status"]=="completed" for r in rows.values()),"Continuation lost under reordering")
    grades = trial.trace(godot,out,cases,rows)
    report = {}
    seen = Counter()
    for k,r in rows.items():
        p = r["extension_win"]
        trial.packets.inspect_resume(out,cases[k],r,p["tokens"])
        ref = grades[k]
        s = trial.reconcile(r,ref)
        compare([depth,portable,rows["0"]["line"]],
                [p["depth"],ref["restarts"][0]["portable"],r["line"]])
        compare(grades["0"]["summary"]["answers"],s["answers"])
        seen[sha(p["tokens"])] += 1
        report[k] = dict(actions=s["actions"],choices=s["prompts"],proof=sha(p["tokens"]),
                         leaves=s["leaves"],order=sha(orders[int(k)]["pieces"]))
    return dict(tests=report,variants=len(seen),answers=grades["0"]["summary"]["answers"],
                command=rows["0"]["line"][0],portable=sha(portable),board=sha(b))


def review(godot,root,out):
    build_info = build.build(godot,out)
    jobs,events,origin = trial.inputs(root,"regular")
    label = "quarterly_initiative.start.white"
    key = events[label+"/"+label+".52"]["case"]
    q = jobs[key]
    first, = trial.check.run(out,"confirm",[q])
    proof = first["extension_win"]
    replay = trial.trace(godot,out,{key:q},{key:first})[key]
    trial.reconcile(first,replay)
    node = replay["restarts"][5]
    before = proof["tokens"][node["first"]:node["last"]]
    portable = node["portable"]
    b = clean(node["position"])
    compare([7,4,103,106,"knight",dict(id="piece_35",square=[5,5])],
            [proof["latest"],node["ply"],before[0],portable[0],replay["grants"]["5"],replay["recipients"]["5"]])
    require(before[1:]==portable[1:],"Changed more than the intended target")
    changed = [before,portable[:-1],portable+[1],[portable[0],0]+portable[2:]]
    attempts = [trial.check.hint(b,3,line) for line in changed]
    invalid = trial.check.run(out,"verify",attempts)
    require(all(x["status"]=="open" and "line" not in x for x in invalid),"Incorrect suffix accepted")
    acting = exercise(godot,out,b,3,portable,"white")
    compare(["knight",[5,5]],[acting["command"]["grant"],acting["command"]["target"]])
    require(acting["variants"]>1,"No change in the local grant number")

    # The original attack also has defensive grants with unequal subtrees.
    # Shift only the opposing pieces and independently replay every version.
    defending = exercise(godot,out,q["position"],7,replay["restarts"][0]["portable"],"black")
    require(defending["variants"]>1,"No change in the defense subtrees")
    compare(36,defending["answers"]["black/movement_type_grant"])
    result = dict(build_info,method=digest(Path(__file__)),source=origin,case=key,
                  referee=digest(trial.TRACE),invalid=len(invalid),acting=acting,defending=defending)
    stamp(out/"transport-checked.json",dict(result,check=sha(result)),True)
    for v in (acting,defending):
        print(len(v["tests"]),"orders",v["variants"],"local proofs",v["answers"],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","root","out"):
        cli.add_argument("--"+key,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    review(args.godot,args.root,args.out)

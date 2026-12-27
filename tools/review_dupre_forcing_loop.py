"""Check both sides of the decision to keep shuffling the queen."""
import argparse
from collections import defaultdict
from pathlib import Path

from check_dupre_native import compare
from check_dupre_pairs import comparable
from dupre_advanced_arena import ROOT as ADV, batch
import dupre_classic_proof as base
from dupre_forcing import ROOT
from dupre_supplement import digest, read, require, sha
import dupre_classic_pawns as pawns
from time_dupre_advanced_regular import stamp

PLAN = ROOT/"loop.json"
SOURCE = ROOT/"mirrors-checked.json"


def positions(root):
    p = read(PLAN)
    report = read(SOURCE)
    tag = p["source"]
    grade = ADV/"mirrors-checked.json"
    played = root/"play-mirrors"
    compare([False,"mirrors",digest(grade),digest(SOURCE)],
            [report["reset"],report["series"],report["source"],digest(root/"forcing"/SOURCE.name)])
    log = read(played/"complete.json")
    summary = read(grade)
    compare(summary["inputs"],sha(log))
    jobs = read(played/tag/"in.json")
    mark,(game,) = batch(played,tag,jobs)
    compare(log["marks"][tag],mark)
    turns = game["turns"]
    compare([tag,"unfinished",summary["results"]["games"][tag]["signal"]],
            [game["id"],summary["results"]["games"][tag]["winner"],sha([t["played"] for t in turns])])
    seen = defaultdict(list)
    for event in report["events"].values():
        if event["observed"] == "won": continue
        compare([tag,"white","openings",False],[event[k] for k in ("tag","side","player","prompt")])
        n = event["index"]
        turn = turns[n-1]
        before,after = map(base.clean,(turn["public"],turn["settled"]))
        r = report["proofs"][event["board"]]
        compare([sha(before),base.name(turn["selected"]),[],r["latest"],r["first"],"black"],
                [event["board"],event["played"],turn["played"]["choices"],event["steps"],event["first"],after["current_turn"]])
        seen[comparable(before)].append((n,before,after,event))
    cases = {}
    for code,group in sorted(seen.items(),key=lambda it:min(t[0] for t in it[1])):
        n,before,after,e = min(group,key=lambda t:t[0])
        for _,b,a,v in group:
            compare([code,comparable(after),e["steps"],e["played"],e["first"]],
                    [comparable(b),comparable(a),v["steps"],v["played"],v["first"]])
        cases[str(n)] = dict(board=before,child=after,steps=e["steps"],played=e["played"],first=e["first"],
                             visits=sorted(t[0] for t in group))
    compare(p["entries"],list(map(int,cases)))
    return cases


def solve(godot,folder,header,label,board,steps):
    q = base.goal(board,"white",True,steps,limit=read(base.PLAN)["work"])
    trial = base.attempt(folder,header,q,label)
    print("Proposed",label,base.costs(trial),flush=True)
    require(trial["status"] in base.EXACT,"Incomplete "+label)
    compare(trial,base.propose(folder/"sanitized",{label:q})[label])
    proof = pawns.verify(godot,folder,header,label,q,trial)
    print("Verified",label,proof["status"],proof["first"],proof["actions"],flush=True)
    return dict(board=sha(board),depth=steps,trial=base.costs(trial),proof=proof)


def review(godot,folder,root):
    header = pawns.checked(godot,folder)
    cases = positions(root)
    rows = {}
    for k,v in reversed(list(cases.items())):
        result = solve(godot,folder,header,"after-"+k,v["child"],v["steps"]-1)
        rows[k] = dict(result,**{f:v[f] for f in ("visits","played","first","steps")})
    stamp(folder/"loop-checked.json",dict(header,study=digest(Path(__file__)),protocol=digest(PLAN),
                                         games=digest(SOURCE),inputs=sha(cases),after=rows),True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot","root","out"): parser.add_argument("--"+arg,type=Path,required=True)
    args = parser.parse_args()
    review(args.godot.resolve(),args.out.resolve(),args.root.resolve())

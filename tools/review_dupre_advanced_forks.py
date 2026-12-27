"""Ask if the actual winner after a tied departure can force it by the same finish from either move."""
import argparse
from pathlib import Path

from build_dupre_book import players
from build_dupre_resistance import layout
from check_dupre_native import compare
from dupre_advanced_arena import SIDES
from dupre_proofs import goal
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_consequences as study
from review_dupre_advanced_saves import prove

LIMIT = 10_000_000


def deadlines(row):
    """Keep the target and the deadline identical when comparing moves."""
    return sorted({(r["result"],r["plies"]) for r in row["branches"].values() if r["result"] in SIDES})


def request(branch,moves,target,finish):
    position = branch["past"][1]
    require(not position["battle"]["over"] and finish>1,"Terminal fork")
    # These hints only affect the order of generated moves in the proof search.
    hints = [moves[r["check"]]["moves"][0] for r in branch["steps"][1:finish]]
    return goal(position,target,True,finish-1,limit=LIMIT,guide=hints)


def review(godot,root,finder,resist,book,build,series):
    out = root/"consequences"
    src = out/("consequences-"+series+".json")
    report = read(src)
    compare(digest(study.ROOT/src.name),digest(src))
    compare([digest(Path(study.__file__)),digest(study.PLAN)],[report["script"],report["plan"]])
    starts,header = study.begin(root,series)
    compare([header["inputs"],set(starts)],[report["inputs"],set(report["positions"])])
    cases = report["positions"]
    selected = {k:c for k,c in starts.items() if deadlines(cases[k])}
    code = dict(advanced=build/"engine/checks",openings=players(book)[0]/"checks")
    hashes = {k:digest(p) for k,p in code.items()}
    compare(report["drivers"],hashes)
    ref = layout(finder,resist)
    condition = dict(inputs=digest(src),script=digest(Path(__file__)),limit=LIMIT,referee=ref["version"])
    states,_,_,moves = study.play(godot,code,hashes,out/series,selected,read(study.PLAN)["limit"])
    jobs,results,rows = {},{},{}
    for k,c in selected.items():
        row = cases[k]
        for branch in study.BRANCHES:
            old = row["branches"][branch]
            fresh = states[k,branch]
            summary = study.summary(fresh["past"],c["side"],c["cycle"])
            compare(summary,{name:old[name] for name in summary})
            compare(fresh["steps"],[{field:v for field,v in m.items() if field not in ("safe","hp")}
                                    for m in old["moves"]])
        for target,n in deadlines(row):
            code = k+"."+target+"."+str(n)
            requests = {}
            for branch in study.BRANCHES:
                q = request(states[k,branch],moves,target,n)
                h = sha(q)
                compare(q,jobs.setdefault(h,q))
                requests[branch] = h
            rows[code] = dict(game=c["game"],start=c["start"],target=target,finish=n,tests=requests)
    for k,q in jobs.items():
        print("Deadline",q["depth"],q["side"],k[:12],flush=True)
        prove(godot,resist,out/"verified", {k:q},results)
        print(k[:12],results[k]["status"],results[k]["work"],flush=True)
    save(out/("forks-"+series+".json"),dict(condition,rows=rows,results=results))
    print(series,len(cases),"returns",len(rows),"paired questions",flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","finder","resist","book","build"): cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--series",choices=read(study.PLAN)["panels"],nargs="+",required=True)
    args = cli.parse_args()
    for arm in args.series:
        review(*(getattr(args,k).resolve() for k in ("godot","root","finder","resist","book","build")),arm)

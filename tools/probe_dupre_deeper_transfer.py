"""Optional regression on the hash-locked public inputs from the first playtest review.

No match discovery, private streams, labels, human choices or names. The
327 decisions are correlated within seven games. This is a development
check, separate from prospective trials and the benchmark of human wins.
"""
import argparse
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_deeper import REFERENCE, load
from dupre_deeper_order import check_build, equal, trial
from dupre_supplement import digest, read, save, sha
from dupre_wraith_wins import OPENING, searches
from run_dupre_deeper_order import ARCHIVE as WORK, ROOT
from run_dupre_wraith_horizon import replay

ARCHIVE = ROOT/"transfer.json"


def inputs(public):
    raw = read(public)
    compare(read(OPENING)["public_roots"],sha(raw))
    keys = [str(i) for i in range(1,8)]
    games = {k:[] for k in keys}
    boards = {}
    for i,(label,p) in enumerate(raw.items()):
        group,frame = label.split(".")
        k = "dev."+str(i)
        games[group].append((int(frame),k))
        boards[k] = p
    compare(327,len(boards))
    compare(read(REFERENCE)["scan"]["development"]["inputs"],sha(boards))
    return boards,{g:[k for _,k in sorted(rows)] for g,rows in games.items()}


def control(proof,boards,cached):
    ref = read(REFERENCE)["comparison"]["development"]["results"]
    if cached:
        data = read(cached)
    else:
        load(proof)
        data = searches(proof/"five/checks",boards)
    compare(ref,sha(data))
    return data


def profile(results,before,keys):
    old,new = [sum(r[k]["resolutions"] for k in keys) for r in (before,results)]
    ratios = [results[k]["resolutions"]/before[k]["resolutions"] for k in keys]
    return dict(n=len(keys),control=old,work=new,less=sum(v<1 for v in ratios),
                more=sum(v>1 for v in ratios),median=round(median(ratios),6),
                worst=round(max(ratios),6),best=round(min(ratios),6))


def compare_sample(godot,folder,engines,boards,games,base):
    lines = {}
    arms = {}
    for arm,src in engines.items():
        build = check_build(src)
        rows = trial(src/"checks",boards)
        changes = 0
        for k,r in rows.items():
            equal(base[k],r,k,5)
            for index,it in enumerate(r["iterations"]):
                if it["line"]!=base[k]["iterations"][index]["line"]:
                    label = sha([boards[k],it["line"],it["score"]])
                    lines[label] = (label,boards[k],it,50)
                    changes += 1
        save(folder/(arm+".json"),rows)
        arms[arm] = dict(build=build,checks=sha(rows),summary=profile(rows,base,list(boards)),changes=changes,
                         games={g:profile(rows,base,keys) for g,keys in games.items()})
        print(arm,arms[arm]["summary"],flush=True)
    return dict(arms=arms,control=sha(base),public=sha(boards),groups=sha(games),
                replay=replay(godot,folder,list(lines.values())) if lines else {})


def run(godot,proof,comparison,public,cached,folder):
    boards,games = inputs(public)
    base = control(proof,boards,cached)
    folder.mkdir()
    engines = {k:comparison/k for k in ("siblings","pv")}
    for arm,path in engines.items(): compare(read(WORK)["builds"][arm],check_build(path))
    result = compare_sample(godot,folder,engines,boards,games,base)
    result["sources"] = {str(p):digest(p) for p in (WORK,REFERENCE,OPENING,Path("tools/probe_dupre_deeper_transfer.py"))}
    if ARCHIVE.exists(): compare(read(ARCHIVE),result)
    save(folder/"transfer.json",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","proof","comparison","public","out"): parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--cached",type=Path,help="Optional five-ply release results, digest checked")
    args = parser.parse_args()
    print(run(args.godot.resolve(),args.proof.resolve(),args.comparison.resolve(),args.public,
              args.cached,args.out.resolve())["replay"])

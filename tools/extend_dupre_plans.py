"""Complete coverage of longer horizons in the frozen public pool."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_proofs import checked
from dupre_supplement import digest, read, save, sha
from find_dupre_plans import PANEL, PROTOCOL, ROOT, SELECTION, certify, inputs, screen

EXTRA = ROOT/"additional.json"
ARCHIVE = ROOT/"additional-selection.json"
POSITIONS = ROOT/"additional-positions.json"


def collect(godot,finder,public,out,*,resume=None):
    ps,games = inputs(public)
    build = checked(finder)
    before = read(SELECTION)
    compare(before["finder"],build)
    compare([sha(ps),sha(read(PANEL)),digest(PROTOCOL),digest(Path("tools/find_dupre_plans.py"))],
            [before[k] for k in ("inputs","positions","protocol","script")])
    out.mkdir()
    if resume:
        # Only a completed search with a matching original referee input
        # may skip the search. Always repeat the independent validation.
        previous = read(resume/"referee/grade.json")
    selected,used,results = {},set(),{}
    protocol = read(PROTOCOL)
    for depth,pieces,limit in zip(protocol["horizons"],protocol["pieces"],protocol["limits"]):
        old = before["reports"][str(depth)]
        if depth!=3:
            extra = {k:p for k,p in ps.items() if k not in used and len(p["pieces"])>pieces}
            compare(len(ps),len(extra)+old["attack"]["count"]+len(used))
            # Use small resumable groups on the expensive horizon.
            reports,matches = [],{}
            for i in range(0,len(extra),16):
                batch = dict(list(extra.items())[i:i+16])
                if resume:
                    checkpoint = read(resume/(str(depth)+"."+str(i)+".json"))
                    result,found = checkpoint["result"],checkpoint["found"]
                    compare([sha(batch),len(batch),len(found)],[result["boards"],result["attack"]["count"],result["count"]])
                else:
                    result,found = screen(finder,batch,depth,limit)
                reports.append(result)
                matches.update(found)
                save(out/(str(depth)+"."+str(i)+".json"),dict(result=result,found=found))
                print(depth,i,len(batch),result["attack"]["work"],len(found),flush=True)
            results[str(depth)] = dict(batches=reports,candidates=list(matches))
            used.update(matches)
            for group,order in games.items():
                ordered = [k for k in order if k in matches]
                if ordered:
                    k = ordered[0]
                    selected[k] = dict(matches[k],depth=depth,group=group)
        used.update(k for keys in old["candidates"].values() for k in keys)
    if resume:
        from dupre_proofs import question
        from find_dupre_plans import opposite
        replayed = []
        for k,r in selected.items():
            p = ps[k]
            for kind in ("force","survive"):
                side = p["current_turn"]
                win = kind=="force"
                config = dict(position=p,depth=r["depth"]-int(not win),win=win,side=side if win else opposite(side))
                replayed.append(question(k+"/"+kind,config,r[kind]["tokens"]))
        compare(sha(previous),sha(replayed))
    proofs = certify(godot,out/"referee",selected,ps)
    boards = {k:dict(position=ps[k],depth=r["depth"],group=r["group"]) for k,r in selected.items()}
    report = dict(script=digest(Path(__file__)),protocol=digest(EXTRA),previous=digest(SELECTION),
                  reports=results,proofs=proofs,positions=sha(boards))
    save(out/POSITIONS.name,boards)
    save(out/ARCHIVE.name,report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","finder","public","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--resume",type=Path,help="Completed search whose referee run was interrupted")
    args = parser.parse_args()
    collect(*(getattr(args,k).resolve() for k in keys),resume=args.resume)

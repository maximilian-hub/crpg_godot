"""Compare four implementations at the exact same work and stable results."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_nodes import ARMS, ARCHIVE as QUALIFIED, TIMED, ROOT, setup, positions, request
from dupre_supplement import digest, read, require, save, sha
from time_dupre_cost import LIMIT, PLAYERS as LABELS, schedule, summary, timed

ARCHIVE = ROOT/"nodes-timed.json"


def rotate(engines,groups,tasks,metadata,out,reference=None):
    """Retain the balanced order, raw timings and result comparisons across trials."""
    compare(4,len(engines))
    names = dict(zip(LABELS,engines))
    header = dict(inputs=sha(tasks),drivers={k:digest(exe) for k,exe in engines.items()},
                  order=names,script=digest(Path(__file__)),**metadata)
    out.mkdir(exist_ok=True)
    records = []
    expected = {} if reference is None else dict(reference)
    for i,g,tag in schedule(groups):
        player = names[tag]
        f = out/("%s-%s-%s.json"%(i,g,player))
        key = dict(cycle=i,arm=player,group=g,header=sha(header))
        if not f.exists(): save(f,dict(**key,**timed(engines[player],tasks[g])))
        r = read(f)
        compare(key,{k:r[k] for k in key})
        outcome = [r["results"],r["transitions"]]
        compare(expected.setdefault(g,outcome),outcome,player+"/"+g)
        compare(groups[g],list(r["final"]))
        require(min(r["cpu"],r["elapsed"])>0,"Missing clock reading")
        records.append(dict(r,arm=tag))
        print(i,g,player,r["cpu"],r["elapsed"],flush=True)
    stats = {names[k]:r for k,r in summary(records,groups).items()}
    print({k:[r["median_cpu"],r["median_elapsed"],r["faster"]] for k,r in stats.items()})
    return dict(header=header,groups=groups,runs=[dict(r,arm=names[r["arm"]]) for r in records],
                reference=expected,summary=stats)


def measure(baseline,book,direct,source,previous,tests,out):
    record = setup(previous,tests)
    compare(read(QUALIFIED)["record"],record)
    _,boards = positions(baseline,book,direct,source)
    engines = dict(prior=previous/"both/checks",**{k:tests/k/"checks" for k in ARMS})
    earlier = read(TIMED)
    groups = earlier["groups"]
    tasks = {g:[request(k,boards[k],7,work=LIMIT) for k in keys] for g,keys in groups.items()}
    compare([earlier["header"]["inputs"],earlier["header"]["limit"]],[sha(tasks),LIMIT])
    header = dict(qualified=digest(QUALIFIED),previous=digest(TIMED),limit=LIMIT)
    report = rotate(engines,groups,tasks,header,out,earlier["reference"])
    save(out/ARCHIVE.name,report)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("baseline","book","direct","source","previous","tests","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    measure(*(getattr(args,k).resolve() for k in keys))

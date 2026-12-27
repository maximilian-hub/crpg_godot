"""Measure fully matched native work under rotated orders on the same machine."""
import argparse
from pathlib import Path
import resource
from statistics import median
from time import perf_counter_ns

from check_dupre_native import compare
from dupre_cost import ARCHIVE as QUALIFIED, ARMS, ROOT, WORK, positions, ready, request
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import MIDDLE
from run_dupre_native_settlement import native

ARCHIVE = ROOT/"cost-timed.json"
PLAYERS = ("prior",*ARMS)
LIMIT = 1000000


def schedule(groups):
    # Every configuration precedes every other once per four rounds,
    # including the warm-up imbalance from being first in a block.
    n = len(PLAYERS)
    compare(4,n)
    for cycle in range(8):
        keys = list(groups)
        offset = cycle%len(keys)
        keys = keys[offset:]+keys[:offset]
        if cycle>=4: keys.reverse()
        for k in keys:
            j = list(groups).index(k)
            order = [PLAYERS[(cycle+j+i)%n] for i in (0,1,3,2)]
            if cycle>=4: order.reverse()
            for arm in order:
                yield cycle,k,arm


def process():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime


def timed(exe,tasks):
    cpu = process()
    start = perf_counter_ns()
    answers = native(exe,"search",[{k:v for k,v in q.items() if k!="id"} for q in tasks])
    wall = (perf_counter_ns()-start)//1000
    used = round((process()-cpu)*1000000)
    times = {t["id"]:r["iterations"][-1]["elapsed_us"] for t,r in zip(tasks,answers)}
    return dict(elapsed=wall,cpu=used,final=times,results=sha(stable(answers)),
                transitions=sum(r["resolutions"] for r in answers))


def summary(rows,groups):
    record = {}
    for arm in PLAYERS:
        by_cycle = [[r for r in rows if r["arm"]==arm and r["cycle"]==i] for i in range(8)]
        cpu = [sum(r["cpu"] for r in batch) for batch in by_cycle]
        wall = [sum(r["elapsed"] for r in batch) for batch in by_cycle]
        times = {k:median(r["final"][k] for b in by_cycle for r in b if k in r["final"])
                 for keys in groups.values() for k in keys}
        scores = {k:median(r["cpu"] for b in by_cycle for r in b if r["group"]==k) for k in groups}
        record[arm] = dict(cpu=cpu,elapsed=wall,median_cpu=median(cpu),median_elapsed=median(wall),groups=scores,
                           final=times)
        prior = record["prior"]
        record[arm].update(faster=sum(b<a for a,b in zip(prior["cpu"],cpu)),
                           earlier=sum(v<prior["final"][k] for k,v in times.items()),
                           later=sum(v>prior["final"][k] for k,v in times.items()))
    return record


def measure(baseline,book,direct,source,builds,tests,out):
    record = ready(book,builds,tests)
    compare(read(QUALIFIED)["record"],record)
    kinds,boards = positions(baseline,book,direct,source)
    compare(read(WORK)["kinds"],kinds)
    engines = dict(prior=builds/"passage/engine/checks",**{k:tests/k/"checks" for k in ARMS})
    groups = {}
    for k,label in kinds.items():
        group = "middle" if k in MIDDLE else label
        groups.setdefault(group,[]).append(k)
    compare(6,len(groups["middle"]))
    questions = {k:[request(i,boards[i],7,work=LIMIT) for i in keys] for k,keys in groups.items()}
    header = dict(qualified=digest(QUALIFIED),script=digest(Path(__file__)),
            checks={k:digest(f) for k,f in engines.items()},inputs=sha(questions),limit=LIMIT)
    out.mkdir(exist_ok=True)
    reference,rows = {},[]
    for cycle,k,arm in schedule(groups):
        file = out/(str(cycle)+"-"+k+"-"+arm+".json")
        if not file.exists():
            r = timed(engines[arm],questions[k])
            save(file,dict(header=sha(header),group=k,arm=arm,cycle=cycle,**r))
        sample = read(file)
        compare([sha(header),k,arm,cycle],[sample[f] for f in ("header","group","arm","cycle")])
        values = [sample["results"],sample["transitions"]]
        compare(reference.setdefault(k,values),values,k)
        require(min(sample["elapsed"],sample["cpu"])>0,"No elapsed time")
        compare(groups[k],list(sample["final"]))
        rows.append(sample)
        print(cycle,k,arm,sample["cpu"],sample["elapsed"],flush=True)
    stats = summary(rows,groups)
    save(out/ARCHIVE.name,dict(header=header,groups=groups,runs=rows,reference=reference,summary=stats))
    print({k:[r["median_cpu"],r["median_elapsed"],r["faster"]] for k,r in stats.items()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("baseline","book","direct","source","builds","tests","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    measure(*(getattr(args,k).resolve() for k in keys))

"""Measure the actual two decisions, prompt and battle end on each verified board."""
import argparse
from pathlib import Path

from build_dupre_book import players
from build_dupre_planned import ROOT, layout
from check_dupre_native import compare
from check_dupre_planned import REPORT, GUARDS
from dupre_book_play import STEPS, tasks
from dupre_opening_trial import SOURCE, prepare, run_rounds, verify_player
from dupre_supplement import digest, read, require, save, sha
from guard_dupre_planned import controls
from time_dupre_book import PROFILES
from time_dupre_grants import CACHE, TESTED

PLAN = ROOT/"timing.json"
ARMS = ("opening","proof")
CLOCK = ROOT/"timed.json"


def fixtures(book,trial,baseline):
    build = layout(book,trial)
    proof,guard = read(REPORT),read(GUARDS)
    compare([build,build,sha(guard)],[proof["build"],guard["build"],proof["safety"]])
    boards = controls(baseline)
    compare(proof["inputs"],sha([dict(id=k,position=p,depth=7,work=-1,ms=-1,witness=True) for k,p in boards.items()]))
    return boards,dict(opening=players(book)[0],proof=trial/"engine")


def schedule(boards):
    keys = list(boards)
    for cycle in range(3):
        names = keys[cycle*3:]+keys[:cycle*3]
        if cycle==1: names.reverse()
        for i,pace in enumerate(PROFILES[::1 if cycle%2==0 else -1]):
            jobs = tasks({k:boards[k] for k in names},dict(depth=7))
            for job in jobs:
                job.update(context=dict(seed=23017),white=False,black=False,length=2)
            for arm in ARMS[::1 if (cycle+i)%2==0 else -1]:
                yield arm,pace,"turns"+str(cycle),jobs


def header(engines,boards,out):
    cohorts = {k:verify_player(out/k,engine) for k,engine in engines.items()}
    return dict(proof=digest(REPORT),plan=digest(PLAN),script=digest(Path(__file__)),approach=digest(SOURCE),
                builds=cohorts,driver=digest(STEPS),jobs=sha(list(schedule(boards))))


def play(godot,base,package,book,trial,baseline,out):
    boards,engines = fixtures(book,trial,baseline)
    out.mkdir()
    for k,e in engines.items(): prepare(godot,base,package,book,e,out/k)
    stamp = header(engines,boards,out)
    results = {}
    for arm,pace,batch,jobs in schedule(boards):
        k = "/".join((arm,pace,batch))
        require(k not in results,"Duplicate batch")
        print(k,flush=True)
        results[k] = run_rounds(godot,out/arm,pace,batch,jobs)
    compare(stamp,header(engines,boards,out))
    data = dict(header=stamp,results=results)
    save(out/"complete.json",data)
    return sha(data)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","base","package","book","trial","baseline","out")
    for k in paths:
        if k=="package": parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
        else: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(play(*(getattr(args,k).resolve() for k in paths)))

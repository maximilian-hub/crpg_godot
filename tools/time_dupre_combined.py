"""Make and seal real controller decisions before selecting any new resistance."""
import argparse
from pathlib import Path

from build_dupre_combined import ROOT, engines
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_play import play, read_games
from dupre_grants import CONTROLLER, OBSERVER, confirm_stage, stage
from dupre_lab_package import CACHE, TESTED
from dupre_supplement import digest, read, require, save, sha
from time_dupre_grants import TIMING, batch_run, panel
from time_dupre_planning import labs
from time_dupre_root_order import BATCHES as ROTATIONS, PROFILES, jobs, roster, stamp
from time_dupre_transfer import BATCHES, order, ordinary, panels, seal

POLICY = ROOT/"clock.json"
ARCHIVE = ROOT/"timed.json"


def schedule():
    for i,(old,batch) in enumerate(zip(ROTATIONS,BATCHES)):
        for mode in PROFILES[::1 if i%2==0 else -1]: yield old,batch,mode


def distinct():
    plans,grants = panels(),panel()
    compare({"grant.0"},set(plans)&set(grants))
    for k in set(plans)&set(grants):
        for field in ("position","depth"): compare(plans[k][field],grants[k][field])
    tests = {**plans,**grants}
    compare([31,15,45],[len(plans),len(grants),len({sha(v["position"]) for v in tests.values()})])
    return tests


def configure(godot,out,base,package,engine):
    builds = stage(godot,out,base,package,engine)
    for mode,build in builds.items():
        apply(out/mode,TIMING)
        build["driver"] = stamp(out/mode)
    save(out/"builds.json",builds)
    return builds


def sources():
    files = (POLICY,CONTROLLER,OBSERVER,TIMING,Path(__file__),Path("tools/dupre_grants.py"),
             Path("tools/time_dupre_transfer.py"),Path("tools/time_dupre_root_order.py"),
             Path("tools/dupre_engine_play.py"),Path("tools/time_dupre_grants.py"))
    return {p.name:digest(p) for p in files}


def start(godot,base,package,folder,baseline,corner,out,*,rebuild=None):
    labs(godot,base,package)
    _,engine,_ = engines(folder)
    boards = roster(baseline,corner)
    tests = distinct()
    saved = sources()
    cfg = configure(godot,rebuild or out,base,package,engine)
    if rebuild: confirm_stage(out,engine,rebuild)
    live = None if rebuild else godot
    meta = dict(release=package.name,builds=cfg,worker=read(folder/"builds.json"),sources=saved,
                boards=sha(boards),studies=sha(tests),samples={})
    timed,exam = {},{}
    for old,batch,mode in schedule():
        name = "pack."+old
        calls = jobs(boards,cfg[mode],old)
        if live:
            print(mode,name,flush=True)
            play(godot,out,name,mode,calls)
        pack = read_games(out,name,mode,calls)
        initial = {k:tests[k]["position"] for k in order(tests,batch)}
        if live: print(mode,"plans",batch,flush=True)
        game = batch_run(out,mode,"plans."+batch,cfg[mode],initial,live)
        meta["samples"][batch+"/"+mode] = dict(pack=sha(pack),jobs=sha(calls),plans=sha(game))
        timed[mode,batch],exam[mode,batch] = pack,game
    compare(saved,sources())
    seal(out,"initial",meta,bool(live))
    if live: print("Initial commitments sealed",digest(out/"initial.json"),flush=True)
    records = {b:exam["maximum",b] for b in BATCHES}
    lines = ordinary(out,cfg["maximum"],tests,records,godot=live)
    if live: print("Fresh play sealed",digest(out/"ordinary.json"),flush=True)
    return boards,tests,timed,exam,lines,meta


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("godot","base","folder","baseline","corner","out"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


def args_of(args):
    return [getattr(args,k).resolve() for k in ("godot","base","package","folder","baseline","corner","out")]


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    start(*args_of(args))

"""Execute attacks and defenses at both real lab paces from the verified positions."""
import argparse
from pathlib import Path

from build_dupre_grant_bound import stamp as version
from check_dupre_grants import studies
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_play import play, read_games, tasks
from dupre_grants import CONTROLLER, OBSERVER, stage
from dupre_lab_package import CACHE, TESTED
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grant_defenses import ARCHIVE as DEFENSE, defenses
from find_dupre_grants import ARCHIVE, ROOT
from time_dupre_planning import labs
from time_dupre_root_order import PROFILES, configure, stamp
from time_dupre_transfer import BATCHES, order, remaining, seal

POLICY = ROOT/"clock.json"
TIMING = ROOT/"timing.patch"
PLAYERS = ("policy","search")
REFERENCE = ROOT/"quiet.json"


def panel():
    return {**studies(),**defenses()}


def schedule():
    for i,batch in enumerate(BATCHES):
        for profile in (PROFILES if i%2==0 else PROFILES[::-1]):
            offset = (i+int(profile=="balanced"))%2
            for name in PLAYERS[offset:]+PLAYERS[:offset]:
                yield batch,profile,name


def configure_both(godot,base,arm,package,dest):
    dest.mkdir()
    setups = {}
    for name,fn,engine in (("policy",configure,base),("search",stage,arm/"engine")):
        folder = dest/name
        cfg = fn(godot,folder,base,package,engine)
        for mode,b in cfg.items():
            apply(folder/mode,TIMING)
            b["driver"] = stamp(folder/mode)
        save(folder/"builds.json",cfg)
        setups[name] = cfg
    return setups


def inspect(folder,config):
    for name,cfg in config.items():
        target = folder/name
        compare(cfg,read(target/"builds.json"))
        for mode,b in cfg.items():
            sub = target/mode
            compare(b["driver"],stamp(sub))
            for p,h in b["controller"].items(): compare(h,digest(sub/"ordered"/p))


def batch_run(folder,mode,batch,cfg,boards,godot):
    jobs = tasks(boards,cfg)
    if godot: play(godot,folder,batch,mode,jobs)
    return dict(zip(boards,read_games(folder,batch,mode,jobs)))


def collect(godot,base,package,branch,arm,out,*,review=None):
    labs(godot,base,package)
    tested = version(branch,arm)
    compare(tested,read(REFERENCE)["version"])
    tests = panel()
    configs = configure_both(godot,base,arm,package,review if review else out)
    inspect(out,configs)
    sources = {f.name:digest(f) for f in (POLICY,TIMING,REFERENCE,CONTROLLER,OBSERVER,DEFENSE,ARCHIVE,
                                         Path(__file__),Path("tools/dupre_grants.py"))}
    results = {}
    runtime = None if review else godot
    for batch,mode,arm_name in schedule():
        boards = {k:tests[k]["position"] for k in order(tests,batch)}
        if runtime: print(arm_name,batch,mode,flush=True)
        results[arm_name,batch,mode] = batch_run(out/arm_name,mode,batch,configs[arm_name][mode],boards,runtime)
    meta = dict(release=package.name,sources=sources,players=configs,tests=sha(tests),
                games={"/".join(k):sha(v) for k,v in results.items()})
    seal(out,"initial",meta,runtime is not None)
    mode = "maximum"
    lines = {name:{k:[] for k in tests} for name in PLAYERS}
    for i in range(1,max(t["depth"] for t in tests.values())):
        for name in PLAYERS[::1 if i%2 else -1]:
            last = results[name,BATCHES[0],mode] if i==1 else {k:v[-1] for k,v in lines[name].items() if v}
            boards = remaining(tests,last,i)
            if not boards: continue
            if runtime: print(name,"continuation",i,flush=True)
            games = batch_run(out/name,mode,"next."+str(i),configs[name][mode],boards,runtime)
            for k,r in games.items(): lines[name][k].append(r)
    played = dict(initial=digest(out/"initial.json"),steps=sha(lines))
    seal(out,"fresh",played,runtime is not None)
    return results,lines,dict(initial=meta,fresh=played)


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("godot","base","branch","arm","out"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


def args_of(args):
    return [getattr(args,k).resolve() for k in ("godot","base","package","branch","arm","out")]


if __name__=="__main__":
    params = arguments(__doc__).parse_args()
    collect(*args_of(params))

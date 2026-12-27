"""Paired lab controller timing. Keep the two installed pace settings intact."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import LIB
from check_dupre_emergency import controller
from check_dupre_native import compare
from dupre_deeper_timed import BATCHES, PACKED, TRAPS, order
from dupre_engine_baseline import verified
from dupre_engine_play import play, read_games, stage, tasks
from dupre_lab_package import CACHE, TESTED
from dupre_pace import TARGETS
from dupre_root_order import ARMS, CONTROL, ROOT, engines
from dupre_supplement import digest, read, require, save, sha
from review_dupre_rook import board
from time_dupre_planning import labs

POLICY = ROOT/"clock.json"
PROFILES = ("maximum","balanced")
PLAYERS = (CONTROL,*ARMS)
PACK = (*PACKED,"win44","charge48")
ADDITIONAL = ("later.white","later.black","summon")


def roster(baseline,corner):
    verified(baseline)
    cases = dict(read(baseline/"boards.json"),summon=board(corner))
    return {k:cases[k] for k in (*PACK,*TRAPS,*ADDITIONAL)}


def schedule():
    spec = read(POLICY)
    compare([list(PLAYERS),list(PROFILES)],[spec["players"],spec["profiles"]])
    for i,batch in enumerate(BATCHES):
        for profile in PROFILES[::1 if i%2==0 else -1]:
            offset = (i+int(profile=="balanced"))%len(PLAYERS)
            for name in PLAYERS[offset:]+PLAYERS[:offset]:
                yield batch,profile,name


def configure(godot,folder,base,package,engine):
    # Install an experimental library in a temporary harness. Both
    # controllers use the same packaged ticket, guard and emergency rules.
    builds = stage(godot,folder,base,PROFILES)
    for mode,desc in builds.items():
        dest = folder/mode
        shutil.copyfile(engine/LIB,dest/LIB)
        value = controller(dest,dict(desc,library=digest(dest/LIB)),package/"ordered")
        path = dest/"player.gd"
        if mode=="balanced":
            factory = "return Guard.new()"
            old = path.read_text()
            compare(1,old.count(factory))
            path.write_text(old.replace(factory,"var fresh := Guard.new()\n\tfresh.balanced = true\n\treturn fresh"))
        builds[mode] = dict(value,driver=stamp(dest))
    save(folder/"builds.json",builds)
    return builds


def stamp(folder):
    # Temporary absolute preload paths are not part of the experiment.
    return {p.name:sha(p.read_text().replace(str(folder),"<driver>")) for p in sorted(folder.glob("*.gd"))}


def validate(folder,build,engine,package,profile):
    compare([digest(engine/LIB)]*2,[build["library"],digest(folder/LIB)])
    compare(stamp(folder),build["driver"])
    compare(TARGETS[profile],build["target"])
    for file,h in build["controller"].items():
        compare([h,h],[digest(folder/"ordered"/file),digest(package/"ordered"/file)])
    compare(profile=="balanced","fresh.balanced = true" in (folder/"player.gd").read_text())


def jobs(boards,build,batch):
    calls = tasks({k:boards[k] for k in order(list(boards),batch)},build)
    for job in calls:
        if job["id"] in TRAPS: job.update(rounds=int(job["id"][0])//2)
    return calls


def collect(out,base,arms,package,baseline,corner,*,godot=None):
    tests = roster(baseline,corner)
    players = engines(base,arms)
    if godot:
        labs(godot,base,package)
        out.mkdir()
        for name,engine in players.items(): configure(godot,out/name,base,package,engine)
    configs = {n:read(out/n/"builds.json") for n in PLAYERS}
    for mode in PROFILES:
        canonical = configs[CONTROL][mode]
        for n in PLAYERS:
            b = configs[n][mode]
            compare(canonical,dict(b,library=canonical["library"]))
            validate(out/n/mode,b,players[n],package,mode)
    trials = {}
    seal = dict(script=digest(Path(__file__)),protocol=digest(POLICY),release=package.name,
                players=read(arms/"arms.json"),builds=configs,boards=sha(tests),runs={})
    for batch,mode,name in schedule():
        inputs = jobs(tests,configs[name][mode],batch)
        if godot:
            print(name,batch,mode,flush=True)
            play(godot,out/name,batch,mode,inputs)
        games = read_games(out/name,batch,mode,inputs)
        tag = "/".join((name,batch,mode))
        seal["runs"][tag] = dict(inputs=sha(inputs),outputs=sha(games))
        trials[name,batch,mode] = games
    if godot: save(out/"seal.json",seal)
    compare(seal,read(out/"seal.json"))
    return tests,players,trials,seal


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("out","base","arms","baseline","corner","godot"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    collect(*(getattr(args,k).resolve() for k in ("out","base","arms","package","baseline","corner")),
            godot=args.godot.resolve())

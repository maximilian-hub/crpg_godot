"""Commit and seal both planning arms before generating any resistance."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import LIB, checked
from check_dupre_emergency import controller
from check_dupre_native import compare
from dupre_engine_play import play, read_games, stage, tasks
from dupre_lab_package import CACHE, ROOT as LAB, TESTED
from dupre_supplement import digest, read, require, save, sha
from install_dupre_lab import approved, verify
from run_dupre_m4 import initialize, verify_inputs

ROOT = LAB.parent/"planning"
PROTOCOL = ROOT/"protocol.json"
SPEC = read(PROTOCOL)
PANEL = SPEC["panel"]
PACE = "maximum"
SEAL = "decisions.json"
ORIGINAL = ROOT/SEAL


def protocol():
    parent = read(SPEC["parent"])
    compare([2,PANEL,4,7000,3],[parent[k] for k in ("version","panel","cap","ms","repeats")])
    compare([4,7],SPEC["arms"])
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in (PROTOCOL,TESTED,Path(__file__),Path(SPEC["parent"]),Path(SPEC["original"]))}


def positions(out):
    base = out/"original"
    verify_inputs(base)
    boards = {k:read(base/(k+".json"))["position"] for k in PANEL}
    compare(read(SPEC["original"])["positions"],{k:sha(p) for k,p in boards.items()})
    return boards


def labs(godot,engine,package):
    meta = approved()
    verify(godot,package,meta)
    info = checked(engine)
    compare([meta["version"][k] for k in ("source","worker")],[info["source"],info["worker"]["library"]])
    return meta


def prepare(godot,engine,package,out,cap):
    build = stage(godot,out,engine,[PACE])[PACE]
    target = out/PACE
    # Use the actual signed file, even for the four-ply counterfactual.
    shutil.copyfile(package/LIB,target/LIB)
    build = controller(target,dict(build,library=digest(target/LIB),depth=cap),package/"ordered")
    if cap!=7:
        path = target/"ordered/ticket.gd"
        old = path.read_text()
        compare(1,old.count("const MAX_DEPTH := 7"))
        path.write_text(old.replace("const MAX_DEPTH := 7","const MAX_DEPTH := "+str(cap)))
        build["ticket"] = build["controller"]["ticket.gd"] = digest(path)
    save(out/"builds.json",{PACE:build})
    return build


def inspect(folder,cap,package):
    build = read(folder/"builds.json")[PACE]
    compare([cap,0,digest(package/LIB),digest(package/LIB)],
            [build["depth"],build["target"],build["library"],digest(folder/PACE/LIB)])
    compare({"ticket.gd","guard.gd","slime.gd","base.gd"},set(build["controller"]))
    for k,v in build["controller"].items():
        path = folder/PACE/"ordered"/k
        compare(v,digest(path))
        src = (package/"ordered"/k).read_text()
        if k=="ticket.gd":
            compare(v,build["ticket"])
            src = src.replace("const MAX_DEPTH := 7","const MAX_DEPTH := "+str(cap))
        compare(src,path.read_text())
    return build


def schedule():
    arms = tuple(SPEC["arms"])
    for i in range(3):
        for cap in arms[::1 if i%2==0 else -1]:
            yield cap,"trial"+str(i),PANEL[i:]+PANEL[:i]


def original(out,package,*,seal=False):
    boards = positions(out)
    builds = {str(c):inspect(out/str(c),c,package) for c in SPEC["arms"]}
    cases,results = {},{}
    for cap,batch,names in schedule():
        jobs = tasks({k:boards[k] for k in names},builds[str(cap)])
        rows = read_games(out/str(cap),batch,PACE,jobs)
        tag = str(cap)+"/"+batch
        cases[tag] = dict(inputs=sha(jobs),results=sha(rows))
        results[cap,batch] = dict(zip(names,rows))
    record = dict(protocol=protocol(),release=package.name,positions={k:sha(v) for k,v in boards.items()},
                  builds=builds,decisions=cases)
    path = out/SEAL
    if seal:
        require(not path.exists(),"Keep the initial decisions")
        save(path,record)
    compare(read(path),record)
    return results


def collect(godot,engine,package,out):
    labs(godot,engine,package)
    out.mkdir()
    initialize(out/"original",str(godot))
    boards = positions(out)
    before = protocol()
    builds = {cap:prepare(godot,engine,package,out/str(cap),cap) for cap in SPEC["arms"]}
    for cap,batch,names in schedule():
        jobs = tasks({k:boards[k] for k in names},builds[cap])
        play(godot,out/str(cap),batch,PACE,jobs)
    compare(before,protocol())
    original(out,package,seal=True)
    print("Sealed",digest(out/SEAL))


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("godot","engine","out"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    collect(*(getattr(args,k).resolve() for k in ("godot","engine","package","out")))

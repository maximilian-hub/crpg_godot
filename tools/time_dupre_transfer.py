"""Play independently solved setups in the real lab controllers, then continue from each move."""
import argparse
from pathlib import Path

from check_dupre_native import compare
import compose_dupre_plans as synthetic
from dupre_lab_package import CACHE, TESTED
from dupre_supplement import digest, read, require, save, sha
import extend_dupre_plans as extra
from find_dupre_plans import PANEL, ROOT, SELECTION
from time_dupre_planning import PACE, inspect, labs, play, prepare, read_games, tasks

PROTOCOL = ROOT/"protocol.json"
TIMED = ROOT/"trials.json"
BATCHES = ("forward","reverse","alternate")


def panels():
    blocks = ((PANEL,SELECTION),(extra.POSITIONS,extra.ARCHIVE),(synthetic.PANEL,synthetic.ARCHIVE))
    result = {}
    for path,evidence in blocks:
        data = read(path)
        report = read(evidence)
        compare(sha(data),report["positions"])
        for k,item in data.items():
            require(k not in result,"A position cannot count twice")
            p = item["position"]
            d = item["depth"]
            require(d in (3,5,7),"Unfrozen horizon")
            for label,win in (("force",True),("survive",False)):
                att = report["proofs"][k+"/"+label]
                compare([d-int(not win),win,sha(p),win],[att["depth"],att["win"],att["board"],
                                                          p["current_turn"]==att["side"]])
                require(att["summary"]["leaves"]>0 and att["summary"]["latest"]==att["depth"],"Inexact bounds")
            result[k] = dict(item,public=path!=synthetic.PANEL)
    require(result and len(result)==len({sha(v["position"]) for v in result.values()}),"Duplicate positions")
    return result


def protocol():
    paths = (PROTOCOL,PANEL,SELECTION,extra.POSITIONS,extra.ARCHIVE,synthetic.PANEL,synthetic.ARCHIVE,
             Path(__file__),Path("tools/time_dupre_planning.py"),Path("tools/dupre_engine_play.py"),TESTED)
    return {p.name:digest(p) for p in paths}


def order(items,name):
    keys = list(items)
    if name=="forward": return keys
    if name=="reverse": return keys[::-1]
    compare("alternate",name)
    return keys[1::2]+keys[::2]


def gather(godot,folder,build,batch,boards):
    # The driver only passes a public position and limits to the worker.
    if not boards: return {}
    jobs = tasks(boards,build)
    if godot: play(godot,folder,batch,PACE,jobs)
    games = read_games(folder,batch,PACE,jobs)
    return dict(zip(boards,games))


def seal(out,label,stamp,create):
    path = out/(label+".json")
    if create:
        require(not path.exists(),"Preserve the recorded commitments")
        save(path,stamp)
    compare(read(path),stamp)


def initial(out,build,items,*,godot=None):
    before = protocol()
    result = {}
    for batch in BATCHES:
        boards = {k:items[k]["position"] for k in order(items,batch)}
        result[batch] = gather(godot,out,build,"initial."+batch,boards)
    compare(before,protocol())
    stamp = dict(sources=before,build=build,inputs=sha(items),games={k:sha(v) for k,v in result.items()})
    seal(out,"initial",stamp,godot is not None)
    return result


def remaining(items,games,already):
    # A forced pass can give the actor another turn. Never flip the
    # player by arithmetic or replace a genuine early defeat.
    return {k:r["settled"] for k,r in games.items()
            if items[k]["depth"]>already and not r["settled"]["battle"]["over"]}


def follow(out,build,items,start,kind,skip,*,godot=None):
    result = {}
    for batch in BATCHES:
        boards = start[batch]
        lines = {k:[] for k in boards}
        for i in range(skip,max(t["depth"] for t in items.values())):
            if not boards: break
            name = f"{kind}.{batch}.{i}"
            games = gather(godot,out,build,name,boards)
            for k,r in games.items(): lines[k].append(r)
            boards = remaining(items,games,i+1)
        result[batch] = lines
    stamp = dict(initial=digest(out/"initial.json"),starts=sha(start),steps=skip,
                 games={k:sha(v) for k,v in result.items()})
    seal(out,kind,stamp,godot is not None)
    return result


def ordinary(out,build,items,records,*,godot=None):
    starts = {b:remaining(items,r,1) for b,r in records.items()}
    return follow(out,build,items,starts,"ordinary",1,godot=godot)


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("out","godot","engine"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


def trial(godot,engine,package,out):
    labs(godot,engine,package)
    items = panels()
    build = prepare(godot,engine,package,out,7)
    inspect(out,7,package)
    records = initial(out,build,items,godot=godot)
    print("Sealed",len(items)*len(BATCHES),"initial decisions",digest(out/"initial.json"),flush=True)
    ordinary(out,build,items,records,godot=godot)
    print("Sealed fresh continuations",digest(out/"ordinary.json"),flush=True)


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    trial(args.godot.resolve(),args.engine.resolve(),args.package.resolve(),args.out.resolve())

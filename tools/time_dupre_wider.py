"""Compare end-to-end decision times on the archived audit panel and later depth sample."""
import argparse
from pathlib import Path
import platform

from build_dupre_combined import engines
from check_dupre_gain import AUDIT, ROOT
from check_dupre_native import compare
from dupre_engine_cases import resource
from dupre_engine_play import play, read_games, tasks
from dupre_grants import confirm_stage
from dupre_lab_package import CACHE, TESTED
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import (LOCK, MANIFEST, digest, invoke, load_inputs, read, require, runtime,
                              save, sha, validate)
from run_dupre_audit import PANEL
from run_dupre_wraith_targets import integers
from time_dupre_combined import PROFILES, configure, labs, sources
from time_dupre_transfer import BATCHES, order, seal

POLICY = ROOT/"wider.json"
PREVIOUS = Path("tools/dupre_supplement_baseline.json")
FIXTURES = Path("tests/fixtures/dupre_replay")
REGULAR = ROOT/"regular.gd"
ARMS = tuple(read(POLICY)["arms"])
CAPS = dict(four=4,five=5,balanced=7,maximum=7)
EXTRA = ("fork14","mortar119")


def audit():
    spec = read(POLICY)
    compare([spec["anchor"],spec["supplement"]],[digest(AUDIT),digest(PREVIOUS)])
    reference = read(AUDIT)
    rows = read(PREVIOUS)
    compare(reference["build"]["head"],rows["build"]["head"])
    compare(digest(LOCK),rows["build"]["lock"])
    compare(list(PANEL),list(reference["panel"]))
    result = {}
    for k,a in reference["panel"].items():
        saved = read(FIXTURES/(k+".json"))
        p = saved.get("position",saved)
        compare(a["position_sha256"],sha(p))
        result[k] = dict(id=k,position=p,context=dict(seed=90210))
    return result


def roster(godot,path,engine):
    path.mkdir()
    m,inputs = load_inputs(False)
    original = audit()
    named = {r["id"]:r for r in validate(godot,path,m,inputs)}
    compare([original[k]["position"] for k in ("minotaur_last_defense_frame48","queen_hit_before_frame_20")],
            [named[k]["position"] for k in ("charge48","queen20")])
    sets = {"audit":list(PANEL),"pilot":[t["id"] for t in m["cases"] if t["depth"]],"defense":list(EXTRA)}
    all_rows = {**original,**{k:named[k] for k in (*sets["pilot"],*sets["defense"])}}
    compare([8,8,2],[len(t) for t in sets.values()])
    compare(18,len({sha(t["position"]) for t in all_rows.values()}))
    # Request no work, simply require the current engine to accept
    # the exact control inputs before starting any clocks.
    tests = [request(k,r["position"],4,0) for k,r in all_rows.items()]
    result = run_search(engine/"checks",tests)
    compare(18,len(result))
    supported = {}
    for k,q in zip(all_rows,result):
        require(q["status"] in ("unsupported","unverified_fallback"),"Unknown coverage "+k+" "+q["status"])
        if q["status"]!="unsupported": supported[k] = all_rows[k]
    inventory = dict(inputs=sha(all_rows),probes=sha(result),digest={k:sha(r["position"]) for k,r in all_rows.items()},
                     groups=sets,supported=list(supported),unsupported=[k for k in all_rows if k not in supported])
    save(path/"inventory.json",inventory)
    return inventory,supported


def schedule(items):
    compare(set(ARMS),set(CAPS)|{"live"})
    for i,b in enumerate(BATCHES):
        # Start, middle, finish for the regular control across the three rotations.
        first = (0,3,1)[i]
        for a in ARMS[first:]+ARMS[:first]:
            yield b,a,[items[k] for k in order(items,b)]


def prepare(godot,base,package,engine,out):
    out.mkdir()
    cfg = {}
    for key in ("both","four","five"):
        path = out/key
        builds = configure(godot,path,base,package,engine)
        if key!="both":
            b = builds["maximum"]
            src = path/"maximum/ordered/ticket.gd"
            original = src.read_text()
            compare(1,original.count("const MAX_DEPTH := 7"))
            src.write_text(original.replace("const MAX_DEPTH := 7","const MAX_DEPTH := "+str(CAPS[key])))
            b["depth"] = CAPS[key]
            b["ticket"] = b["controller"]["ticket.gd"] = digest(src)
            save(path/"builds.json",builds)
        cfg[key] = builds
    return cfg


def signature():
    files = (POLICY,REGULAR,AUDIT,PREVIOUS,MANIFEST,LOCK,Path(__file__),Path("tools/dupre_supplement.gd"),
             Path("tools/dupre_supplement.py"),Path("tools/time_dupre_combined.py"))
    return dict(files={str(p.resolve().relative_to(Path.cwd())):digest(p) for p in files},controllers=sources(),
                host=platform.platform(),runtime=runtime())


def one(godot,out,arm,batch,jobs,cfg):
    label = arm+"."+batch
    if arm=="live":
        folder = out/label
        calls = [dict(t,ms=7000,work=4096) for t in jobs]
        if godot:
            folder.mkdir()
            invoke(godot,folder,"play",calls,script=resource(REGULAR))
        compare(calls,read(folder/"play.json"))
        games = integers(read(folder/"play.out"))
    else:
        key,mode = ("both",arm) if arm in PROFILES else (arm,"maximum")
        folder = out/key
        calls = [dict(j,context=t["context"]) for t,j in zip(jobs,tasks({q["id"]:q["position"] for q in jobs},cfg[key][mode]))]
        if godot: play(godot,folder,label,mode,calls)
        games = read_games(folder,label,mode,calls)
    compare([t["id"] for t in jobs],[r["id"] for r in games])
    return dict(inputs=sha(calls),outputs=sha(games)),{r["id"]:r for r in games}


def collect(godot,base,package,folder,out,*,rebuild=None):
    labs(godot,base,package)
    _,engine,_ = engines(folder)
    before = signature()
    destination = rebuild or out
    cfg = prepare(godot,base,package,engine,destination)
    covers,items = roster(godot,destination/"boards",engine)
    if rebuild:
        compare(covers,read(out/"boards/inventory.json"))
        for key in cfg: confirm_stage(out/key,engine,rebuild/key)
    runs,records = {},{}
    for batch,arm,jobs in schedule(items):
        if not rebuild: print("Playing",arm,batch,len(jobs),flush=True)
        info,rows = one(None if rebuild else godot,out,arm,batch,jobs,cfg)
        records[arm,batch] = rows
        runs[arm+"/"+batch] = info
    compare(before,signature())
    header = dict(release=package.name,build=read(folder/"builds.json"),versions=before,controllers=cfg,
                  positions=covers,games=runs)
    seal(out,"decisions",header,not rebuild)
    return header,items,records


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("godot","base","folder","out"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


def args_of(args):
    return [getattr(args,k).resolve() for k in ("godot","base","package","folder","out")]


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    data,_,_ = collect(*args_of(args))
    print("Sealed",len(data["games"]),"batches",sha(data))

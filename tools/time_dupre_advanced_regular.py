"""Measure Advanced against the actual regular game CPU with both colors and fresh armies."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_horizon import replace
from check_dupre_native import compare
from dupre_advanced import ROOT
from dupre_advanced_arena import SCRIPT as ARENA, SIDES, batch, driver, task
from dupre_advanced_cases import tactics
from dupre_advanced_package import validate
from dupre_book_play import boards
from dupre_engine_cases import group,resource
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced import PAIRS,positions

PLAN = ROOT/"regular.json"
QUIET = ROOT/"quiet.gd"
DRIVER = ROOT/"regular.gd.in"
ARCHIVE = ROOT/"regular-checked.json"
SUPPLEMENT = Path("tools/dupre_supplement.gd")
STARTS = ("start","quiet")


def script(out,package):
    # Retain the same observation of the new player and actual game. A regular
    # opponent chooses its own responses, which can differ from our forecast.
    parent = driver(out,"advanced",dict(advanced=package))
    text = (out/"advanced.gd").read_text()
    condition = '(who=="openings" and c.kind==&"raise_dead")'
    text = replace(text,condition,'who=="regular"')
    base = out/"regular_base.gd"
    code = replace(DRIVER.read_text(),"<player>",str(base))
    for path,expected in ((base,text),(out/"duel.gd",code)):
        if not path.exists(): path.write_text(expected)
        compare(expected,path.read_text())
    return dict(parent=parent,arena=digest(ARENA),observer=digest(DRIVER),game=digest(SUPPLEMENT),
                base=sha(text.replace(str(package),"<release>")),code=sha(code.replace(str(base),"<base>")))


def line(moves):
    commands = []
    for move in moves.split():
        require(len(move)==4 and move[0] in "abcdefgh" and move[2] in "abcdefgh","Invalid route")
        commands.extend([move,move[0]+str(9-int(move[1]))+move[2]+str(9-int(move[3]))])
    compare(16,len(commands))
    return " ".join(commands)


def prepare(godot,direct):
    preset = boards(direct)
    plan = read(PLAN)
    kings = read(PAIRS)["mirrors"]
    compare(set(kings),set(plan["quiet"]))
    cases = [dict(id=k,position=preset[k+"."+k+".start"],moves=line(plan["quiet"][k])) for k in kings]
    with TemporaryDirectory() as tmp:
        rows = integers(group(godot,Path(tmp)/"boards",cases,resource(QUIET)))
    compare(kings,[r["id"] for r in rows])
    starts = {}
    for q,r in zip(cases,rows):
        k = r["id"]
        compare([],r["attacked"],k)
        compare(list(SIDES)*8,[m["color"] for m in r["moves"]])
        compare([[]]*16,[m["choices"] for m in r["moves"]])
        for field,p in (("start",q["position"]),("quiet",r["position"])):
            compare(["white",False,32],[p["current_turn"],p["battle"]["over"],len(p["pieces"])])
            compare([k+"_king"]*2,[t["type"] for t in p["pieces"] if t["type"].endswith("_king")])
            starts[k+"."+field] = p
    compare(16,len({sha(v) for v in starts.values()}))
    return starts,dict(script=digest(QUIET),plan=digest(PLAN),line=sha(rows),positions={k:sha(v) for k,v in starts.items()})


def setup(key,p,side,seed,book,limit):
    job = task(key,p,"advanced","maximum",seed,book=book,length=limit)
    job["players"] = {c:"advanced" if c==side else "regular" for c in SIDES}
    return job


def schedule(starts,*,pilot=False):
    plan = read(PLAN)
    compare([71503,120],[plan["first_seed"],plan["limit"]])
    if pilot:
        rows = {k:starts[k] for k in ("classic.start","cannon.quiet")}
        rows.update(tactics())
        rows.update({k:p for k,p in positions().items() if k in ("grant_white","queen_black")})
        for k,p in rows.items():
            for side in SIDES:
                name = "pilot."+k+"."+side
                yield name,setup(name,p,side,52193,k=="classic.start",2)
        return
    for i,king in enumerate(read(PAIRS)["mirrors"]):
        for j in (0,1) if i%2==0 else (1,0):
            panel = STARTS[j]
            initial = starts[king+"."+panel]
            for side in SIDES[::1 if (i+j)%2==0 else -1]:
                name = ".".join([king,panel,side])
                yield name,setup(name,initial,side,plan["first_seed"]+2*i+j,j==0,plan["limit"])


def stamp(path,data,write):
    if write and not path.exists(): save(path,data)
    compare(data,read(path))


def sealed(godot,package,direct,out,*,pilot=False,play=False,observer=None):
    manifest = validate(package,godot)
    if play: out.mkdir(exist_ok=True)
    starts,origins = prepare(godot,direct)
    tests = dict(schedule(starts,pilot=pilot))
    compare(14 if pilot else 32,len(tests))
    regular = {p.as_posix():digest(p)for p in sorted(Path("scripts/ai").rglob("*.gd"))}
    summary = dict(release=package.name,rules=manifest["rules"],version=manifest["tested"],
                   godot=manifest["godot"],regular=sha(regular),runner=digest(Path(__file__)),
                   inputs=origins,observer=script(out,package),pilot=pilot,order=list(tests),tasks=sha(tests))
    stamp(out/"arena.json",summary,play)
    marks = {}
    for label,job in tests.items():
        receipt,rows = batch(out,label,[job],godot=godot if play else None)
        marks[label] = receipt
        row, = rows
        if observer: observer(label,job,row["turns"])
    compare(regular,{p.as_posix():digest(p)for p in sorted(Path("scripts/ai").rglob("*.gd"))})
    compare(manifest,validate(package,godot))
    record = dict(identity=sha(summary),marks=marks)
    stamp(out/"complete.json",record,play)
    return summary,record


def arguments(doc,*,review=False):
    parser = argparse.ArgumentParser(description=doc)
    for key in ("godot","package","direct","out")+(("played","build","table","finder","resist") if review else ()):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--pilot",action="store_true")
    args = vars(parser.parse_args())
    return {k:(v.resolve() if isinstance(v,Path) else v)for k,v in args.items()}


if __name__=="__main__":
    _,data = sealed(**arguments(__doc__),play=True)
    print(len(data["marks"]),sha(data))

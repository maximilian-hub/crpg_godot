"""Seal paired clock, opening, tactical and direct-play data before reviewing outcomes."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_advanced_arena import MODES, PLAN, ROOT, SIDES, VERSIONS, batch, prepare, task
from dupre_advanced_budget import defenses
from dupre_advanced_cases import groups, load, tactics
import dupre_advanced_middles as middles
import dupre_advanced_returns as visits
from dupre_book_play import boards
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import PLAN as PAIRS, schedule
from time_dupre_combined import ARCHIVE as PRIOR, distinct
from time_dupre_transfer import order, panels

DUELS = ("games","mirrors")
SERIES = ("smoke","clock","opening","plans",*DUELS,"returns","middles","roster","pinned")
HISTORICAL = ROOT.parent/"gain/wider-results.json"
ORDER = ("forward","reverse","alternate")


def positions():
    result = {q["id"]:q["position"] for q in load()["work"]+defenses()}
    compare(61,len(result))
    return result


def buckets():
    return {**{k:label for label,keys in groups().items() for k in keys},
            **{q["id"]:"defense" for q in defenses()}}


def split(rows,n):
    for i in range(0,len(rows),n): yield i//n+1,rows[i:i+n]


def solo(rows,cycle,group,seed,tag):
    # Rotate the two releases and the two profiles, including who starts
    # each process. A position gets the same place in the paired process.
    arms = [(ver,mode) for i,mode in enumerate(MODES) for ver in VERSIONS[::1 if not i else -1]]
    # Four consecutive blocks cover each ordinal position and each
    # adjacent pair once. There are seven blocks per round on the clock.
    shift = (group-1-cycle)%4
    for i in (0,1,3,2):
        version,pace = arms[(shift+i)%4]
        jobs = [task(name,p,version,pace,seed,book=book) for name,p,book in rows]
        yield "-".join([tag,version,pace,str(group)]),jobs


def clock(plan,*,middle=False):
    if middle:
        cases = {k:v["position"] for k,v in middles.load().items()}
    else:
        cases = positions()
        compare(set(cases),set(buckets()))
    for cycle in range(plan["rounds"]):
        names = list(cases)
        cut = cycle*17
        keys = names[cut:]+names[:cut]
        if cycle==1: keys.reverse()
        for number,b in split(keys,plan["batch"]):
            rows = [(k,cases[k],False) for k in b]
            yield from solo(rows,cycle,number,23017,"round"+str(cycle+1))


def pinned(plan):
    from time_dupre_wider import audit
    early = audit()
    previous = read(HISTORICAL)["inputs"]["positions"]
    keys = [k for k in previous["groups"]["audit"] if k in previous["supported"]]
    compare(3,len(keys))
    for k in keys: compare(previous["digest"][k],sha(early[k]["position"]))
    for cycle in range(plan["rounds"]):
        rows = [(k,early[k]["position"],False) for k in keys[cycle:]+keys[:cycle]]
        yield from solo(rows,cycle,1,23017,"round"+str(cycle+1))


def opening(plan,starts):
    pairs = read(PAIRS)
    matchups = [[k,k] for k in pairs["mirrors"]]+pairs["mixed"]+[q[::-1] for q in pairs["mixed"]]
    compare(16,len(matchups))
    rows = []
    for i,(a,b) in enumerate(matchups):
        for first,side in (("start","white"),("d2d4" if i%2 else "e2e4","black")):
            key = ".".join([a,b,first])
            p = starts[key]
            compare(side,p["current_turn"])
            for book in ((True,False) if (i+int(side=="black"))%2 else (False,True)):
                rows.append((key+(".on" if book else ".off"),p,book))
    for number,b in split(rows,8):
        yield from solo(b,0,number,plan["seed"],"book")


def roster(plan,starts):
    kings = read(PAIRS)["mirrors"]
    compare(8,len(set(kings)))
    spec = plan["roster"]
    compare(["maximum",16],[spec["pace"],spec["length"]])
    for i,white in enumerate(kings):
        for j,black in enumerate(kings):
            label = white+"."+black
            start = starts[label+".start"]
            compare("white",start["current_turn"])
            seed = spec["first_seed"]+i*len(kings)+j
            for player in VERSIONS[::1 if (i+j)%2==0 else -1]:
                yield label+"-"+player,[task(label,start,player,spec["pace"],seed,book=True,length=spec["length"])]


def challenges():
    tests = distinct()
    studies = read(PRIOR)["studies"]
    cases = studies["cases"]
    compare(set(panels()),{v["case"] for v in cases.values()})
    compare(31,len(cases))
    for row in cases.values():
        reply = row["response"]
        if not reply: continue
        q = tests[row["case"]]
        compare(True,row["proof"]["reply"]["verified"])
        compare(row["proof"]["reply"]["board"],sha(reply["position"]))
        compare(q["position"]["current_turn"],reply["position"]["current_turn"])
        tests["alt."+row["case"]] = dict(position=reply["position"],depth=q["depth"]-2)
    compare(72,len(tests))
    return tests


def plans(plan):
    tests = challenges()
    for i,ordering in enumerate(ORDER):
        for pace in MODES[::1 if i%2==0 else -1]:
            for number,b in split(order(tests,ordering),6):
                jobs = [task(k,tests[k]["position"],"advanced",pace,23017,length=tests[k]["depth"]) for k in b]
                yield "-".join([ordering,pace,str(number)]),jobs


def games(plan,starts):
    pairs = read(PAIRS)
    for pace in ("balanced","maximum"):
        for label,a,b,side in schedule(pairs):
            if pace=="maximum" and (a!=b or a not in plan["maximum"]): continue
            players = {s:"advanced" if s==side else "openings" for s in SIDES}
            p = starts[".".join([a,b,"start"])]
            key = pace+"-"+label
            yield key,[task(key,p,players,pace,plan["seed"],book=True,length=plan["limit"])]


def mirrors(plan,starts):
    seeds = plan["mirrors"]["seeds"]
    compare([8,8,False,120],[len(seeds),len(set(seeds)),plan["seed"] in seeds,plan["limit"]])
    p = starts["classic.classic.start"]
    compare("white",p["current_turn"])
    for i,seed in enumerate(seeds):
        for side in SIDES[::1 if i%2==0 else -1]:
            players = {s:"advanced" if s==side else "openings" for s in SIDES}
            key = f"mirror-{seed}-{side}"
            yield key,[task(key,p,players,"maximum",seed,book=True,length=plan["limit"])]


def smoke(plan):
    starts = tactics()
    cases = positions()
    for k in ("grant_white","queen_black","rook.white","passers.black","save.cannon-cannon-black"):
        starts[k] = cases[k]
    for side in SIDES:
        actual = {s:"advanced" if s==side else "openings" for s in SIDES}
        jobs = [task(k,p,actual,"balanced",plan["seed"],length=2) for k,p in starts.items()]
        yield "probes-"+side,jobs


def returns(plan):
    cases = {k:v["position"] for k,v in visits.load().items() if k!="pawn94"}
    cases.update(tactics())
    panel = positions()
    for k in ("rook.white","rook.black","save.cannon-cannon-black"): cases[k] = panel[k]
    compare(14,len(cases))
    for i,(k,p) in enumerate(cases.items()):
        for ix,pace in enumerate(MODES[::1 if i%2==0 else -1]):
            for version in VERSIONS[::1 if (i+ix)%2==0 else -1]:
                tag = "-".join([version,pace,k])
                yield tag,[task(k,p,version,pace,23017,length=plan["segment"])]


def lineup(arm,direct):
    plan = read(PLAN)
    if arm=="smoke": return smoke(plan)
    if arm=="plans": return plans(plan)
    if arm=="returns": return returns(plan)
    if arm=="clock": return clock(plan)
    if arm=="pinned": return pinned(plan)
    if arm=="middles": return clock(middles.plan(),middle=True)
    if arm=="opening": return opening(plan,boards(direct))
    if arm=="roster": return roster(plan,boards(direct))
    if arm=="games": return games(plan,boards(direct))
    if arm=="mirrors": return mirrors(plan,boards(direct))
    raise ValueError("Unknown series")


def sealed(godot,book,table,build,package,direct,out,arm,*,play=False,observer=None):
    mixed = arm=="smoke" or arm in DUELS
    header = prepare(godot,book,table,build,package,out,mixed=mixed)
    trials = dict(lineup(arm,direct))
    cases = sum(map(len,trials.values()))
    compare(dict(smoke=16,clock=732,opening=256,plans=432,games=32,returns=56,middles=576,roster=128,
                 pinned=36,mirrors=16)[arm],cases)
    schedule = dict(rig=sha(header),tasks=sha(trials),order=sha(list(trials)),
                    code=digest(Path(__file__)),series=arm,positions=cases)
    if arm=="middles": schedule["population"] = digest(middles.ARCHIVE)
    path = out/"schedule.json"
    if play and not path.exists(): save(path,schedule)
    compare(schedule,read(path))
    marks = {}
    for k,jobs in trials.items():
        receipt,records = batch(out,k,jobs,godot=godot if play else None)
        marks[k] = receipt
        if observer: observer(k,jobs,records)
    compare(header,prepare(godot,book,table,build,package,out,mixed=mixed))
    report = dict(schedule=schedule,marks=marks)
    path = out/"complete.json"
    if play and not path.exists(): save(path,report)
    compare(report,read(path))
    return header,report


def options(doc,review=False):
    parser = argparse.ArgumentParser(description=doc)
    keys = ("godot","book","table","build","package","direct","out")
    for name in keys: parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--series",choices=SERIES,required=True)
    if review: parser.add_argument("--played",type=Path,required=True)
    args = parser.parse_args()
    paths = [getattr(args,k).resolve() for k in keys]
    require(paths[4].is_dir(),"Specify an assembled package")
    return [*paths,args.series]+([args.played.resolve()] if review else [])


if __name__=="__main__":
    _,result = sealed(*options(__doc__),play=True)
    print(result["schedule"]["series"],len(result["marks"]),sha(result))

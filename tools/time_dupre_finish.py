"""Matched seven-second controller comparison for wins against all replies."""
import argparse
from pathlib import Path
import shutil
from statistics import median

from build_dupre_engine import LIB, checked
from check_dupre_finish import BEFORE
from check_dupre_native import compare
from dupre_deeper_timed import BATCHES, order
from dupre_engine_baseline import verified
from dupre_engine_cases import resource
from dupre_engine_play import play,read_games,stage,tasks
from dupre_finish import ARCHIVE as CHECKS, PUBLIC, ROOT, controls, public
from dupre_lab_play import confirm, replay
from dupre_pace import TARGETS
from dupre_supplement import digest,read,require,save,sha

ARCHIVE = ROOT/"play.json"
PROTOCOL = ROOT/"clock.json"
PROVED = (PUBLIC,"later.white","later.black")
PLAIN = ("charge48","knight.white","knight.black","italian")


def roster(godot,baseline,out):
    boards = read(baseline/"boards.json")
    data = {**boards,**controls(),PUBLIC:public(godot,out,boards)}
    return {k:data[k] for k in PROVED+PLAIN}


def configure(godot,out,engine,prior):
    builds = stage(godot,out,engine,TARGETS)
    if prior:
        for name,value in builds.items():
            lib = out/name/LIB
            shutil.copyfile(prior/LIB,lib)
            value["library"] = digest(lib)
        save(out/"builds.json",builds)
    return builds


def schedule():
    for i,k in enumerate(BATCHES):
        modes = list(TARGETS)
        for j,mode in enumerate(modes[i:]+modes[:i]):
            for name in (("before","after") if (i+j)%2==0 else ("after","before")):
                yield name,k,mode


def report(rows):
    d = {}
    for arm in ("before","after"):
        d[arm] = {}
        for mode in TARGETS:
            cohort = [row for k in BATCHES for row in rows["/".join((arm,k,mode))]["rows"]]
            stats = {}
            for case in PROVED+PLAIN:
                part = [v for v in cohort if v["id"]==case]
                compare(3,len(part))
                stats[case] = dict(median_us=median(t["commit_us"] for t in part),work=median(t["work"] for t in part),
                                   depth=[t["depth"] for t in part],moves=[t["move"] for t in part],
                                   proof=[t["verified_replies"] for t in part])
                for v in part:
                    require(v["player"]=="worker" and not v["reason"] and v["commit_us"]<=7_000_000,
                            "Unexpected late or emergency choice")
                    compare(case in PROVED and arm=="after",v["verification"]=="reply_win")
                    if case==PUBLIC: require(v["move"] in ("f7d6","f7d8"),"Missed forced win")
                    if case=="charge48": compare("@h8b8",v["move"])
                    if arm=="after" and case in PROVED:
                        compare([3,999997],[v["depth"],v["value"]])
            d[arm][mode] = stats
    for mode in TARGETS:
        for case in PLAIN:
            a,b = (d[arm][mode][case] for arm in ("before","after"))
            compare([a[k] for k in ("depth","moves","work")],[b[k] for k in ("depth","moves","work")])
    return d


def compare_clock(godot,baseline,before,source,engine,out,grade):
    verified(baseline)
    versions = dict(before=checked(before,source),after=checked(engine))
    compare(read(BEFORE)["source"],versions["before"]["source"])
    compare(read(CHECKS)["source"],versions["after"]["source"])
    if not grade:
        out.mkdir()
        boards = roster(godot,baseline,out/"public")
        save(out/"positions.json",boards)
        for label in versions: configure(godot,out/label,engine,before if label=="before" else None)
    boards = read(out/"positions.json")
    if grade: compare(roster(godot,baseline,out/"regenerated"),boards)
    structures = {label:read(out/label/"builds.json") for label in versions}
    planned = {}
    for arm,batch,mode in schedule():
        b = structures[arm][mode]
        compare(versions[arm]["worker"]["library"],b["library"])
        compare(structures["after"][mode]["ticket"],b["ticket"])
        jobs = order(tasks(boards,b),batch)
        planned[(arm,batch,mode)] = jobs
        if not grade: play(godot,out/arm,batch,mode,jobs)
    proofs,lines,batches = {},{},{}
    for (arm,batch,mode),jobs in planned.items():
        games = read_games(out/arm,batch,mode,jobs)
        requests = [(j["position"],r,TARGETS[mode]) for j,r in zip(jobs,games)]
        results = confirm(before if arm=="before" else engine,requests,proofs,lines)
        batches["/".join((arm,batch,mode))] = dict(rows=results,inputs=sha(jobs),transcript=sha(games))
    paths = (CHECKS,PROTOCOL,Path(__file__),Path("tools/dupre_lab_play.py"),Path("tools/dupre_engine_play.py"))
    result = dict(sources={resource(p):digest(p) for p in paths},builds=structures,positions=sha(boards),
                  batches=batches,summary=report(batches),replay=replay(godot,out,proofs,lines))
    save(out/"play.json",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","before","source","engine","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--grade",action="store_true")
    cli = parser.parse_args()
    result = compare_clock(*(getattr(cli,k).resolve() for k in keys),cli.grade)
    for arm,rows in result["summary"].items():
        for label,data in rows.items(): print(arm,label,data[PUBLIC])
    print(result["replay"])

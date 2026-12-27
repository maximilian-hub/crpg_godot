"""Compare the separate controller reserve, the worker with no work, and ordinary play."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from check_dupre_reserve import ARCHIVE as RISKS, ORACLE, ROOT, batch, index
from dupre_deeper_timed import prior
from dupre_engine_cases import group, resource
from dupre_engine_play import check_games, play, read_games, stage, tasks
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import record
from run_dupre_wraith_worker import check_row, route
from time_dupre_minotaur import LINES

NAME = "maximum"
ARCHIVE = ROOT/"play.json"


def trials(boards,arm):
    base = tasks(boards,arm)
    for label,changes in (("expire",dict(ms=0)),("zero",dict(work=0)),("normal",{})):
        yield label,[dict(t,id=label+"/"+t["id"],**changes) for t in base]


def prepare(godot,out,engine):
    build = stage(godot,out,engine,[NAME])[NAME]
    observer = out/NAME/"observer.gd"
    prior.substitute(observer,observer,[
        ("brain.think_budget_msec == 7000 and brain.max_reply_leaves == -1",
         'brain.think_budget_msec == (0 if id.begins_with("expire/") else 7000) and '
         'brain.max_reply_leaves == (0 if id.begins_with("zero/") else -1)'),
        ("job.deadline - job.began == 7000000","job.deadline - job.began == 1000 * brain.think_budget_msec")])
    return build


def assess(godot,out,engine,answers,boards,build):
    lines = {}
    report = dict(source=checked(engine)["source"],script=digest(Path(__file__)),parent=digest(RISKS),
                  observer=digest(out/NAME/"observer.gd"),build=build,results={})
    for label,jobs in trials(boards,build):
        games = read_games(out,label,NAME,jobs)
        if label=="normal":
            check_games(out,label,NAME,jobs,engine,lines)
        if label=="zero":
            ref = batch(engine/"checks",[request(t["id"],t["position"],7,0) for t in jobs])
        results = {}
        for i,(k,game) in enumerate(zip(boards,games)):
            t = answers[k]
            r = stable(game)
            if label=="zero":
                check_row(r,boards[k],ref[i])
            elif label=="expire":
                check_row(r,boards[k],{},"deadline")
            else:
                require(r["actual"]=="worker" and game["commit_us"]<=7_000_000,"Unexpected replacement "+k)
            row = record(game)
            a = t["actions"][index([item["action"] for item in t["actions"]],route(r))]
            compare(a["winner"],row["winner"])
            row["holds"] = a["survives"]
            row["avoidable"] = not row["holds"] and any(a["survives"] for a in t["actions"])
            results[k] = row
        report["results"][label] = dict(rows=results,raw=sha(games),
             immediate=sum(r["winner"] not in ("","draw",r["actor"]) for r in results.values()),
             holds=sum(r["holds"] for r in results.values()),avoidable=sum(r["avoidable"] for r in results.values()))
    inputs = [dict(id=k,position=p,moves=it["line"],cost=cost) for k,p,it,cost in lines.values()]
    decoded = group(godot,out/"replay",inputs,resource(LINES))
    for r in decoded:
        step = lines[r["id"]][2]
        compare([int(step["score"]),len(step["line"])],[r["score"],len(r["turns"])])
    report["replay"] = dict(lines=len(decoded),actions=sum(len(r["turns"]) for r in decoded),truth=sha(decoded))
    save(out/"play.json",report)
    return report


def check(godot,out,engine,risks,grade):
    ref = read(RISKS)
    compare(ref,read(risks/"checks.json"))
    compare(ref["source"],checked(engine)["source"])
    boards = read(risks/"positions.json")
    compare(ref["boards"],sha(boards))
    truth = read(risks/"answers/grade.out")
    compare(ref["answers"],sha(truth))
    # A model Cannon exports the default scheduled cooldown explicitly,
    # even if the authored pure position left the field empty. Confirm
    # the same complete action and outcome sets before using that form.
    changed = []
    for k,p in boards.items():
        for u in p["pieces"]:
            if u["type"]=="cannon_king" and u["custom"]=={}:
                u["custom"] = {"scheduled_arc_cooldown":4}
                changed.append(k)
    compare(["1844","1847"],changed)
    if not grade:
        build = prepare(godot,out,engine)
        jobs = [dict(id=k,position=boards[k]) for k in changed]
        group(godot,out/"defaults",jobs,resource(ORACLE))
        compare([t for t in truth if t["id"] in changed],read(out/"defaults/grade.out"))
        for label,jobs in trials(boards,build): play(godot,out,label,NAME,jobs)
    compare([t for t in truth if t["id"] in changed],read(out/"defaults/grade.out"))
    return assess(godot,out,engine,{t["id"]:t for t in truth},boards,read(out/"builds.json")[NAME])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","out","engine","risks")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--grade",action="store_true")
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys),cli.grade)
    for label,r in result["results"].items():print(label,r["immediate"],r["holds"],r["avoidable"])

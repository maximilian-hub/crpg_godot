"""Play past the match cutoff only when the player's own certificate runs longer."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import check_dupre_conversions as matches
from check_dupre_native import compare
from dupre_forcing import ROOT
from dupre_grants import name
from dupre_report_stamp import stamp
from dupre_supplement import digest,read,require,sha

arena = matches.arena
PRIOR = ROOT/"conversion-checked.json"


def extensions(report):
    # Preserve every original result. The second trial cannot improve the
    # score at the old deadline, even if it reproduces that exact game.
    jobs = {}
    for key,r in report["results"].items():
        if r.get("finding")!="beyond": continue
        arm,tag = key.split("/",1)
        compare(["trial","unfinished",r["bound"]],[arm,r["outcome"],r["actions"]])
        due = min(x["due"] for x in r["claims"])
        compare(due,r["deadline"])
        require(r["bound"]<due<=120,"Invalid extension")
        jobs[tag] = due
    return jobs


def prefix(old,new):
    def sequence(ts):
        return [dict(action=t["played"],settled=t["settled"],
                     proof=t["forecast"].get("extension_win",{}).get("tokens",[])) for t in ts]
    a,b = sequence(old),sequence(new[:len(old)])
    return dict(original=sha(a),repeat=sha(b),matched=a==b)


def run(args,tmp):
    prior = read(PRIOR)
    compare(prior.pop("check"),sha(prior))
    folder = args.lab/"conversion"
    compare(digest(PRIOR),digest(folder/PRIOR.name))
    cases = extensions(prior)
    compare({"quarterly_initiative.start.white.53.balanced":9},cases)
    plan = read(matches.PLAN)
    original,_ = matches.sources(args.root)
    queue = [item for item in matches.orders(original,plan["seed"]) if item[2]["id"] in cases]
    compare(2*len(cases),len(queue))
    stage = args.lab/"later"
    stage.mkdir(exist_ok=True)
    driver = arena.prepare(args.godot,args.book,args.table,args.build,args.package,tmp/"base")
    enemy,ctrl = arena.duel(args.godot,args.book,arena.control(),args.root/"play-games")
    candidate = matches.worker.stage(args.godot,args.lab,tmp/"candidate")
    compare([prior["baseline"],prior["opponent"],prior["trial"]],[driver,ctrl,candidate])
    header = dict(phase="3d.3n.7n.1",baseline=driver,opponent=ctrl,trial=candidate,cutoffs=cases,
                  prior=digest(PRIOR),grader=digest(Path(matches.__file__)),script=digest(Path(__file__)))
    games,marks,earlier = {},{},{}
    for arm,key,old in queue:
        tag = old["id"]
        uid = arm+"/"+tag
        receipt,(first,) = arena.batch(folder/arm,tag,[old])
        compare(prior["marks"][uid],receipt)
        q = dict(old,length=cases[tag])
        path = stage/arm
        path.mkdir(exist_ok=True)
        active = tmp/arm
        active.mkdir(exist_ok=True)
        who = args.package if arm=="installed" else tmp/"candidate"
        version = arena.driver(active,"duel",dict(advanced=who,openings=enemy))
        meta = dict(header,arm=arm,driver=version)
        stamp(active/"arena.json",meta,True)
        stamp(path/"arena.json",meta,args.mode=="play")
        if args.mode=="play" and not (path/tag).exists():
            arena.batch(active,tag,[q],godot=args.godot)
            (active/tag).rename(path/tag)
        marks[uid],(record,) = arena.batch(path,tag,[q])
        moves = record["turns"]
        earlier[uid] = dict(prefix(first["turns"],moves),moves=[name(t["selected"]) for t in moves])
        print(uid,earlier[uid],flush=True)
        games[uid] = arm,key,q,moves
    if args.mode=="grade":
        matches.grade(args,tmp,stage,games,dict(header,marks=marks,earlier=earlier),False)
        result = read(stage/"conversion-checked.json")
        for key,summary in result["results"].items():
            require(summary.get("finding") not in ("missed","beyond"),"Incomplete extension at "+key)
            print(key,summary["actions"],summary["outcome"],summary.get("finding","ordinary"))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("play","grade"))
    for key in ("godot","root","build","lab","table","book","package"):
        cli.add_argument("--"+key,type=lambda p:Path(p).resolve(),required=True)
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.root) as t: run(args,Path(t))

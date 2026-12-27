"""Repeat the 7q.3 games long enough to see the practical effect of each defense."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_advanced_trials import inputs
import check_dupre_defense_games as earlier
from check_dupre_later_finish import prefix
from check_dupre_native import compare
from dupre_advanced_scores import game
from dupre_forcing import ROOT
from dupre_grants import name
from dupre_report_stamp import stamp
from dupre_supplement import digest,read,require,sha

PLAN = ROOT/"defense-distance.json"
PREVIOUS = ROOT/"defense-games-checked.json"
arena,live = earlier.arena,earlier.live


def extend(config,q):
    side = q["id"].split(".")[0]
    compare("advanced",q["players"][side])
    extra = config["cap"]-config["action"][side]
    require(extra>q["length"],"End must pass the old deadline")
    return dict(q,length=extra)


def audit(args,tmp,records):
    summary = {}
    for who,pending in records.items():
        details = []
        control = who=="openings"
        for i in range(0,len(pending),64):
            folder = tmp/(who+"-"+str(i))
            folder.mkdir()
            block = {k:pending[k] for k in list(pending)[i:i+64]}
            info,facts,_ = live.audit(args.godot,args.book if control else args.build,args.table,
                                      folder,block,control=control,arena=True)
            compare(sum(bool(q and (t["forecast"]["depth"] or t["forecast"]["verification"]=="tablebase"))
                        for p,t,q in block.values()),len(facts))
            details.append(dict(info,signals=sha(facts),calls=len(block)))
        summary[who] = details
    return summary


def run(args,tmp):
    proof = read(PREVIOUS)
    compare(proof.pop("check"),sha(proof))
    before = args.root/"defense-games"
    compare([digest(PREVIOUS),digest(earlier.PLAN),digest(Path(earlier.__file__))],
            [digest(before/PREVIOUS.name),proof["plan"],proof["method"]])
    config = read(PLAN)
    compare([120,dict(white=65,black=76)],[config["cap"],config["action"]])
    cases,paths = earlier.starts(args,tmp)
    jobs = list(earlier.schedule(cases))
    compare([12,sha(jobs),paths],[len(proof["results"]),proof["jobs"],proof["inputs"]])
    build = arena.prepare(args.godot,args.book,args.table,args.build,args.package,tmp/"base")
    opposite,opponent = arena.duel(args.godot,args.book,arena.control(),args.root/"play-games")
    driver = arena.driver(tmp,"duel",dict(advanced=args.package,openings=opposite))
    compare([build,opponent,driver],[proof["release"],proof["control"],proof["driver"]])
    version = dict(plan=digest(PLAN),earlier=digest(PREVIOUS),driver=driver,script=digest(Path(__file__)),
                   setup=digest(Path(earlier.__file__)),replay=digest(Path(live.__file__)),
                   inputs=sha([extend(config,q) for _,q in jobs]))
    out = args.root/"defense-distance"
    if args.mode=="play": out.mkdir(exist_ok=True)
    stamp(tmp/"arena.json",version,True)
    stamp(out/"arena.json",version,args.mode=="play")
    results = {}
    checks = {k:{} for k in arena.VERSIONS}
    stats = {k:Counter() for k in arena.VERSIONS}
    cfg = build["profile"]
    for key,old in jobs:
        q = extend(config,old)
        tag = q["id"]
        receipt,(start,) = arena.batch(before,tag,[old])
        short = proof["results"][tag]
        compare([sha(receipt),sha([t["played"] for t in start["turns"]])],[short["receipt"],short["events"]])
        if args.mode=="play" and not (out/tag).exists():
            arena.batch(tmp,tag,[q],godot=args.godot)
            (tmp/tag).rename(out/tag)
        mark,(new,) = arena.batch(out,tag,[q])
        turns = new["turns"]
        side = cases[key]["side"]
        prior = prefix(start["turns"],turns)
        full = game(q,turns)
        last = config["action"][side]+len(turns)
        require(last<=config["cap"],"Passed turn cap")
        results[tag] = dict(full,prefix=prior,earlier=short["result"],move=key,side=side,
                            last=last,receipt=mark,moves=[name(t["selected"]) for t in turns])
        print(tag,full["result"],last,"prefix",prior["matched"],flush=True)
        for i,item in enumerate(inputs(q,turns,cfg["caps"],bool(cfg["memory"]))):
            t = item[1]
            who = t["engine"]
            checks[who][tag+"/"+str(i)] = item
            c = stats[who]
            c["actions"] += 1
            c["choices"] += len(t["answers_us"])
            c["us"] += t["commit_us"]
            c["late"] += int(t["commit_us"]>7000000)
            c["emergency"] += int(t["actual"]!="worker")
            c["fallback"] += int(t["forecast"].get("status")=="unverified_fallback")
    compare(set(proof["results"]),set(results))
    if args.mode=="grade":
        doc = dict(version,results=results,totals=stats,audit=audit(args,tmp,checks))
        stamp(out/"defense-distance-checked.json",dict(doc,check=sha(doc)),True)
        print(stats,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("play","grade"))
    for k in ("godot","root","build","table","book","package"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.root) as scratch:
        run(args,Path(scratch))

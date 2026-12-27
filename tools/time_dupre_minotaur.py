"""Clock the Minotaur build in the real CPU player and challenge its new forecasts."""
import argparse
from pathlib import Path

from build_dupre_engine import ROOT as ENGINE, checked
from check_dupre_minotaur import ROOT, LOCK, PROOF, ARCHIVE as RULES, openings, sources
from check_dupre_native import compare
from dupre_deeper_timed import BATCHES, order
from dupre_engine_baseline import verified
from dupre_engine_cases import group, resource
from dupre_engine_play import TARGETS, check_games, play, stage, tasks
from dupre_minotaur import controls
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_timed import stats

PLAN = ROOT/"play-protocol.json"
LINES = ENGINE/"lines.gd"
NEXT = ENGINE/"continue.gd"
ARCHIVE = ROOT/"play.json"


def panel(godot,baseline,rules,engine,out):
    verified(baseline)
    report = read(rules/"rules.json")
    compare(sources(),report["sources"])
    compare(checked(engine)["source"],report["source"])
    if RULES.exists(): compare(read(RULES),report)
    decisions = read(rules/"proof.json")
    compare(report["proof"]["transcript"],sha(decisions))
    if PROOF.exists(): compare(read(PROOF),decisions)
    starts = openings(godot,out)
    compare(report["openings"],sha(starts))
    public = read(baseline/"boards.json")
    original = {k:public[k] for k in ("charge48","win44")}
    defense, = [r for r in decisions["roots"] if not r["immediate"]]
    options = [dict(id=t["move"],position=public["charge48"],moves=[defense["first"],t["move"]])
               for t in defense["forced"]]
    # Post-discovery test. Challenge both proofs with each king escape,
    # including positions absent from the saved principal variation.
    for t in defense["forced"]:
        moves = [r["move"] for r in t["replies"] if r["move"].startswith("b8")]
        compare(["b8b7","b8c7","b8c8"],sorted(moves))
        for move in moves:
            options.append(dict(id="dodge."+t["move"]+"."+move,position=public["charge48"],
                                moves=[defense["first"],t["move"],move]))
    answers = group(godot,out/"setup",options,resource(NEXT))
    challenges = {r["id"]:r["position"] for r in answers}
    for r in controls():
        if r["id"].split(".")[0] in ("lethal","chain","trap","contact_loss","contact_win"):
            challenges[r["id"]] = r["position"]
    return dict(original=original,challenges=challenges,openings=starts)


def schedule(builds,positions):
    names = tuple(TARGETS)
    for i,batch in enumerate(BATCHES):
        boards = positions["original"]
        for name in names[i:]+names[:i]:
            yield batch,name,tasks({k:boards[k] for k in order(list(boards),batch)},builds[name],
                                   responses=["charge48"])
    for name in names:
        yield "challenges",name,tasks(positions["challenges"],builds[name],responses=["f7d6","f7d8"])
    boards = positions["openings"]
    yield "openings","balanced",tasks(boards,builds["balanced"],responses=list(boards))


def measure(godot,baseline,rules,engine,out):
    builds = stage(godot,out,engine,tuple(TARGETS))
    positions = panel(godot,baseline,rules,engine,out)
    save(out/"positions.json",positions)
    for batch,name,jobs in schedule(builds,positions): play(godot,out,batch,name,jobs)


def check_moves(rows):
    outcomes = {}
    for row in rows:
        k = row["case"]
        i = row["index"]
        move = row["move"]
        require(row["player"]=="worker" and not row["reason"] and row["calls"]==1,k+" emergency")
        require(row["commit_us"]<=7000000,k+" late")
        if k=="charge48":
            if i==0:
                compare("@h8b8",move)
                compare(-999996,row["value"])
            else:
                require(move in ("f7d6","f7d8"),"Missed forcing move")
                compare(999997,row["value"])
        elif k.startswith("dodge."):
            compare(["white",1,"won"],[row["winner"],row["depth"],row["verification"]],k)
            compare(k[-2:],move[-2:])
        elif k=="win44" or k.startswith(("chain.","lethal.","contact_win.")) or (i and k in ("f7d6","f7d8")):
            compare([row["actor"],1,"won"],[row["winner"],row["depth"],row["verification"]],k)
            if k=="win44": compare("e8e1",move)
            elif not i: require(move.startswith("@"),"Winning action was not Charge")
        elif k.startswith(("trap.","contact_loss.")):
            require(row["winner"] in ("",row["actor"],"draw"),"Walked into a lethal charge")
        outcomes.setdefault(k,[]).append(i)
    for k,actual in outcomes.items():
        compare([0,1] if k in ("charge48","f7d6","f7d8") or k.startswith("start.") else [0],actual,k)


def grade(godot,baseline,rules,engine,out):
    builds = read(out/"builds.json")
    review = out/"replay"
    review.mkdir()
    positions = panel(godot,baseline,rules,engine,review)
    compare(read(out/"positions.json"),positions)
    summary,lines = {},{}
    for batch,name,jobs in schedule(builds,positions):
        r = check_games(out,batch,name,jobs,engine,lines)
        check_moves(r["rows"])
        r["summary"] = stats(r["rows"])
        summary[batch+"/"+name] = r
    forecasts = list(lines.values())
    records = group(godot,review/"lines",
                    [dict(id=k,position=p,cost=c,moves=it["line"]) for k,p,it,c in forecasts],resource(LINES))
    for r,(_,_,it,_) in zip(records,forecasts):
        compare(int(it["score"]),r["score"],r["id"])
        compare(len(it["line"]),len(r["turns"]))
    evidence = dict(builds=builds,batches=summary,positions=sha(positions),rules=digest(rules/"rules.json"),
                    sources={resource(p):digest(p) for p in [LOCK,PLAN,NEXT,LINES,Path(__file__),
                             Path("tools/dupre_engine_play.py")]},
                    replay=dict(lines=len(records),actions=sum(len(r["turns"]) for r in records),transcript=sha(records)))
    save(out/"play.json",evidence)
    return evidence


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","baseline","rules","engine","out"): parser.add_argument("--"+k,required=True,type=Path)
    parser.add_argument("--grade",action="store_true")
    args = parser.parse_args()
    paths = [p.resolve() for p in (args.godot,args.baseline,args.rules,args.engine,args.out)]
    if not args.grade: measure(*paths)
    print(grade(*paths)["replay"])

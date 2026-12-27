"""Investigate a concrete conversion after the first departure from a Minotaur loop."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import layout
from check_dupre_loop_pairs import ARCHIVE as GAMES
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as BASE
from check_dupre_resistance import check,query
from check_dupre_split_escape import actions
from dupre_engine_cases import ORACLE
from dupre_grants import name
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore

PLAN = GAMES.parent/"conversion.json"
ARCHIVE = GAMES.parent/"conversion-checked.json"
GAME = "quarterly_initiative-minotaur-white"


def outcomes(step,path=()):
    """White answers all prompts on 95. Check that assumption on the real tree."""
    if step["status"]=="completed":
        yield path,step["state"]["position"]
        return
    c = step["state"]["choice"]
    compare("white",c["owner"])
    compare(c["options"],[v["command"]["option"] for v in step["answers"]])
    for child in step["answers"]:
        yield from outcomes(child,path+(str(child["command"]["option"]),))


def goal_available(step,kind):
    if step["status"]=="completed":
        b = step["state"]["position"]["battle"]
        return b["result"]=="black"
    c = step["state"]["choice"]
    compare(c["options"],[v["command"]["option"] for v in step["answers"]])
    if kind=="promotion" and c["owner"]=="black" and c["kind"]=="promotion":
        return any(a["command"]["option"]=="queen" and a["status"]=="completed" and
                   a["state"]["position"]["battle"]["result"] in ("","black") for a in step["answers"])
    rule = any if c["owner"]=="black" else all
    return rule(goal_available(child,kind) for child in step["answers"])


def alternatives(godot,out,played):
    p = played[93]["settled"]
    table = actions(godot,out/"alternatives",{"reply":p,"take":played[95]["settled"]})
    capture, = [a for a in table["take"] if name(a["command"]["action"])=="f2e1"]
    compare("completed",capture["status"])
    child = capture["state"]["position"]
    compare("black",child["current_turn"])
    boards,rows = {},{}
    for i,step in enumerate(table["reply"]):
        move = name(step["command"]["action"])
        for path,p in outcomes(step):
            key = sha([i,path])
            rows[key] = dict(move=move,choices=list(path),board=sha(p),end=p["battle"]["result"])
            if p["battle"]["over"]: continue
            compare("black",p["current_turn"])
            boards[key] = p
    replies = actions(godot,out/"promotion",boards)
    for k,v in rows.items():
        candidates = replies.get(k,[])
        v["immediate"] = [name(a["command"]["action"]) for a in candidates if goal_available(a,"win")]
        v["queen"] = [name(a["command"]["action"]) for a in candidates
                      if a["status"]=="pending" and a["state"]["choice"]["kind"]=="promotion"
                      and goal_available(a,"promotion")]
        v["prevents"] = not (v["queen"] or v["immediate"] or v["end"]=="black")
    return dict(legal=len(table["reply"]),outcomes=len(rows),surviving=len(replies),
                threats=sum(len(v) for v in replies.values()),exits=sum(v["prevents"] for v in rows.values()),
                answers=rows,playback=sha([table,replies])),child


def records(folder,file):
    job, = read(folder/GAME/"in.json")
    seal,turns = restore(folder,GAME,job)
    compare(seal,read(file)["series"]["games"][GAME])
    return turns


def audit(godot,finder,trial,prior,played,out):
    version = layout(finder,trial)
    original = records(prior,BASE)
    game = records(played,GAMES)
    change = read(GAMES)["comparisons"][GAME]["difference"]
    compare([94,"visits",104],[change["turn"],change["cause"],len(game)])
    compare(["d3e4","e3e2"],[name(t[93]["played"]) for t in (original,game)])
    compare(original[92]["settled"],game[92]["settled"])
    compare(["f3f2","e2e1=queen","f2g2"],[name(v["played"]) for v in game[94:97]])
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        checkmates,taken = alternatives(godot,Path(temp),game)
    print("White replies",checkmates["legal"],checkmates["outcomes"],"preventing promotion or win",checkmates["exits"])
    tests = {str(n):query(game,n) for n in range(104,94,-1)}
    tests["take"] = goal(taken,"black",True,7,limit=2_000_000)
    tests["prior"] = goal(original[93]["settled"],"black",True,10,guide=[t["played"] for t in original[94:104]])
    meta = dict(version=version["version"],prior=digest(BASE),memory=digest(GAMES),plan=digest(PLAN),
                oracle=digest(ORACLE),script=digest(Path(__file__)),solver=digest(Path(check.__code__.co_filename)))
    verified = {}
    for key,q in tests.items():
        path = out/(key+".json")
        if not path.exists():
            row = check(godot,trial,out,key,q)
            save(path,dict(meta=meta,proof=row,digest=sha(row)))
        data = read(path)
        row = data["proof"]
        compare([meta,sha(q),sha(row)],[data["meta"],row["question"],data["digest"]])
        verified[key] = row
    if verified["97"]["status"]=="won": require(verified["take"]["status"]!="survives","Conflicting proofs")
    save(out/ARCHIVE.name,dict(meta=meta,promotion=checkmates,cases=verified))
    print({k:v["status"] for k,v in verified.items()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","finder","trial","prior","played","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in paths))

"""Verify the real Split defense at every prompt, move and subsequent reply."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_book_play import note,question
from check_dupre_native import compare
from check_dupre_pairs import timing
from check_dupre_response_pairs import answers
import dupre_flight as flight
import dupre_grants as prior
from dupre_match_safety import risks
from dupre_pace import TARGETS
from dupre_supplement import digest,read,require,save,sha
from dupre_trial_records import TOOL as GRADER,predictions
from play_dupre_split_segment import ARCHIVE,PROOF,episode,setup
from run_dupre_wraith_display import state


def inspect(job,turns,pace):
    p = job["position"]
    target = TARGETS[pace]
    actors,items,questions,data = {},{},{},{}
    for t in turns:
        k = t["id"]
        compare(state(p),state(t["public"]))
        side = p["current_turn"]
        compare([side,target,pace,False],[t["played"]["color"],t["details"]["target"],
                                         t["details"]["pace"],t["details"]["book_enabled"]])
        if side in actors:
            earlier = actors[side]
            compare([earlier["random_after"],earlier["after"]],[t["random_before"],t["before"]])
        actors[side] = t
        row = note(t)
        compare(len(t["played"]["choices"]),len(row["answers"]))
        require(row["answers"]==sorted(row["answers"]) and all(u>=row["us"] for u in row["answers"]),
                "Early response")
        f = t["forecast"]
        value = f.get("value")
        data[k] = dict(side=side,move=row["move"],depth=row["depth"],value=value,
                       verified=f.get("verification",""),us=row["us"],actual=row["actual"],
                       stop=row["stop"],error=row["error"],answers=row["answers"],hit=False,
                       choices=t["played"]["choices"],next=sha(t["settled"]))
        items[k] = p,t,target
        questions[k] = question(t,target)
        p = t["settled"]
    compare(len(turns),len(items))
    return items,questions,data


def grade(godot,engine,folder,arm,pace,q,turns):
    policy = flight if arm=="flight" else prior
    items,questions,rows = inspect(q,turns,pace)
    response = answers(godot,folder,policy,{q["id"]:(q,turns)},"split")
    compare({},response["different"])
    with TemporaryDirectory(dir=folder) as temp:
        path = Path(temp)
        coverage,checks = risks(godot,path,items)
        forecasts = predictions(godot,engine,path,items,questions,policy.replay)
    for k,v in rows.items(): v["risks"] = coverage[k]
    defender = q["position"]["current_turn"]
    enemy = "white" if defender=="black" else "black"
    winner = turns[-1]["settled"]["battle"]["result"]
    policy_status = ""
    if q["id"]=="original":
        tactic = read(PROOF)
        first = rows[turns[0]["id"]]["move"]
        policy_status = tactic["defenses"][first]
        if len(turns)>1:
            hit = rows[turns[1]["id"]]["move"]
            name,*answers_played = hit.split("=")
            if answers_played:
                policy_status = tactic["splits"][first+"/"+name]["outcomes"][" ".join(answers_played)]
    return dict(steps=list(rows.values()),timing=timing(list(rows.values())),length=len(rows),
                witness=policy_status,defender=defender,winner=winner or "unfinished",
                survived=len(rows)>6 or winner!=enemy,
                exposure=[k for k,r in coverage.items() if not r["safe"]],
                evidence=dict(replies=response,coverage=checks,forecasts=forecasts))


def audit(godot,book,direct,source,trial,played,out):
    header,jobs = setup(book,direct,source,trial,played)
    marks,games = [],{}
    for a,m,q in jobs:
        key = "/".join((q["id"],a,m))
        stamp,turns = episode(played,a,m,q)
        marks.append(stamp)
        games[key] = a,m,q,turns
    compare(dict(state=sha(header),games=marks),read(played/"finished.json"))
    out.mkdir(exist_ok=True)
    engines = {"prior":players(book)[0],"flight":trial/"engine"}
    results = {}
    for k,(a,m,q,turns) in games.items():
        r = results[k] = grade(godot,engines[a],out,a,m,q,turns)
        print(k,r["length"],r["winner"],r["survived"],r["witness"],r["steps"][0]["move"],flush=True)
    compare(8,len(results))
    save(out/ARCHIVE.name,dict(header=header,marks=sha(marks),games=results,
                                method=digest(Path(__file__)),review=digest(GRADER)))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","trial","played","out")
    for name in keys: cli.add_argument("--"+name,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

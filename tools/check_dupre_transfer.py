"""Separate setup quality, foresight, adaptation and improvement over one ply shallower."""
from collections import Counter
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from check_dupre_planning import check_work
from dupre_engine_advance import advance
from dupre_native_coverage import notation, route_key
from dupre_supplement import digest, read, save, sha, require
from dupre_transfer_defense import PROOF, SCRIPT, boards_after, conditions
from find_dupre_plans import opposite
from run_dupre_challenger import stable
from run_dupre_deeper_timed import verify
from run_dupre_wraith_timed import record
from time_dupre_transfer import (ROOT, TIMED, arguments, follow, initial, inspect, labs,
                                 ordinary, panels, protocol)


def sources():
    return {**protocol(),**{p.name:digest(p) for p in (SCRIPT,Path(__file__),Path("tools/dupre_transfer_defense.py"),
             Path("tools/dupre_proofs.py"),Path("tools/check_dupre_planning.py"))}}


def review_data(folder,items,path):
    build = inspect(folder,7,path)
    root = initial(folder,build,items)
    plays = ordinary(folder,build,items,root)
    data = read(folder/"defense"/PROOF)
    compare([digest(SCRIPT),digest(Path("tools/dupre_transfer_defense.py"))],[data["oracle"],data["script"]])
    groups,keys = conditions(items,root)
    compare(keys,data["lookup"])
    compare(set(groups),set(data["decisions"]))
    starts = boards_after(data)
    challenges = follow(folder,build,items,starts,"spoiler",2)
    pairs = []
    for batch,games in root.items():
        for k,g in games.items():
            pairs.append((7,items[k]["position"],g))
            for beginning,trail in ((g["settled"],plays[batch].get(k,[])),
                                    (starts[batch].get(k),challenges[batch].get(k,[]))):
                p = beginning
                for r in trail:
                    require(p and not p["battle"]["over"],"Duplicate terminal commitment")
                    pairs.append((7,p,r))
                    p = r["settled"]
    return root,plays,challenges,data,pairs


def trace(godot,out,groups):
    queries = {}
    for tag,c in groups.items():
        for line in ("line","previous"):
            if c[line]: queries[tag+"."+line] = (c["before"],c[line])
    return advance(godot,out/"predictions",queries)


def played(r):
    t = record(r)
    f = r["forecast"]
    return dict(move=t["move"],actor=t["actor"],winner=t["winner"],depth=t["depth"],commit_us=t["commit_us"],
                player=t["player"],reason=t["reason"],
                status=t["status"],work=t["work"],verification=f.get("verification","none"),stop=t["stop"],
                value=t["value"],choices=r["played"]["choices"],public=t["public"],settled=t["settled"],
                on_time=t["commit_us"]<=7_000_000 and t["player"]=="worker" and not t["reason"])


def check_answers(godot,engine,grade,pairs):
    # A deadline substitute has no forecast to replay. Check the actual
    # board, command, prompt choices and result, and keep it as a miss.
    searches,reserves = [],[]
    for cap,p,r in pairs:
        if r["actual"]=="worker":
            searches.append((cap,p,r))
            continue
        compare(["emergency","deadline",{}],[r["actual"],r["reason"],r["forecast"]])
        verify(stable(r),p,cap,{})
        reserves.append(played(r))
    return dict(check_work(godot,engine,grade,searches),emergencies=reserves)


def reached(trace,actor,d):
    if not trace or trace["result"]!=actor or len(trace["turns"])!=d: return False
    return [q["actor"] for q in trace["turns"][:3]]==[actor,opposite(actor),actor]


def achieved(rows,actor,d):
    return len(rows)==d and all(r["on_time"] for r in rows) and rows[-1]["winner"]==actor


def assess(item,g,continuation,alternative,entry,tag,replays):
    d = item["depth"]
    actor = item["position"]["current_turn"]
    step = played(g)
    forecast = g["forecast"]
    line = forecast.get("line",[])
    prev = forecast["iterations"][-2] if step["depth"]>=2 else None
    done = step["on_time"] and step["depth"]>=3 and step["status"] in ("completed","last_completed")
    replay = replays.get(tag+".line")
    before = replays.get(tag+".previous")
    if done: compare(step["value"],replay["score"])
    if prev: compare(prev["score"],before["score"])
    expected = done and reached(replay,actor,d)
    previous = bool(prev) and reached(before,actor,d)
    played_line = [step]+[played(r) for r in continuation]
    challenged = [played(r) for r in alternative]
    correct = achieved(played_line,actor,d)
    adapted = False
    proof = entry["proof"]
    reply = entry["response"]
    if reply:
        require(proof["reply"]["verified"] and challenged and challenged[0]["actor"]==actor,"Unproved defense")
        if len(line)>1: require(route_key(reply["move"])[:-1]!=route_key(line[1])[:-1],"Repeated reply")
        adapted = achieved(challenged,actor,d-2)
    setup = all(proof.get(key,{}).get("verified",False) for key in ("root","played"))
    if setup:
        compare(sha(item["position"]),proof["root"]["board"])
        compare(sha(dict(g["settled"],random_states=item["position"]["random_states"])),proof["played"]["board"])
    if reply: compare(sha(reply["position"]),proof["reply"]["board"])
    changed = bool(prev) and prev["line"][0]!=g["forecast"]["line"][0]
    lost_prior = changed and (proof.get("different",{}).get("verified",False) or
                              entry.get("previous_result","") in ("draw",opposite(actor)))
    evidence = setup and expected and correct and adapted
    return dict(position=tag,solution=d,initial=step,line=[notation(a) for a in line],actual=played_line[1:],
                prior=[notation(a) for a in prev["line"]] if prev else [],
                answer=notation(reply["move"]) if reply else None,reply_choices=reply["choices"] if reply else [],
                alternative=challenged,forced=setup,predicted=expected,played=correct,adapted=adapted,
                forecast_at_previous=previous,changed=changed,refuted_previous=lost_prior,
                all_conditions=evidence,incremental=evidence and bool(prev) and not previous)


def summary(items,results):
    labels = ("forced","predicted","played","adapted","forecast_at_previous","changed","refuted_previous",
              "all_conditions","incremental")
    by_case = {}
    for k,t in items.items():
        samples = [r[k] for r in results.values()]
        compare(3,len(samples))
        by_case[k] = dict(d=t["depth"],source=t["group"],public=t["public"],
                          **{label:sum(r[label] for r in samples) for label in labels})
    measures = {}
    for name,cases in (("public",[k for k,t in items.items() if t["public"]]),
                       ("composed",[k for k,t in items.items() if not t["public"]])):
        data = {}
        for d in (3,5,7):
            rows = [by_case[k] for k in cases if by_case[k]["d"]==d]
            data[str(d)] = dict(cases=len(rows),**{k:sum(r[k]>=2 for r in rows) for k in labels})
        measures[name] = data
    return dict(positions=by_case,sources=measures)


def check(godot,engine,package,out,grade):
    labs(godot,engine,package)
    items = panels()
    roots,plays,challenges,review,pairs = review_data(out,items,package)
    groups,keys = conditions(items,roots)
    grade.mkdir()
    replays = trace(godot,grade,groups)
    proof = check_answers(godot,engine,grade,pairs)
    results = {}
    for b,games in roots.items():
        results[b] = {k:assess(items[k],g,plays[b].get(k,[]),challenges[b].get(k,[]),
                               review["decisions"][keys[b][k]],keys[b][k],replays) for k,g in games.items()}
    actual = [played(r) for _,_,r in pairs]
    clock = dict(primaries=len(actual),on_time=sum(t["on_time"] for t in actual),
                 late=sum(t["commit_us"]>7_000_000 for t in actual),emergencies=len(proof["emergencies"]),
                 median_us=median(r["commit_us"] for r in actual),max_us=max(r["commit_us"] for r in actual),
                 statuses=dict(Counter(r["status"] for r in actual)),depths=dict(Counter(str(r["depth"]) for r in actual)))
    compact = {tag:{k:v for k,v in r.items() if k!="response"} for tag,r in review["decisions"].items()}
    data = dict(sources=sources(),release=package.name,checks=proof,proofs=review["proofs"],
                decisions=compact,review=digest(out/"defense"/PROOF),clock=clock,
                stamps={k:read(out/(k+".json")) for k in ("initial","ordinary","spoiler")},
                games=results,summary=summary(items,results))
    save(grade/TIMED.name,data)
    return data


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--grade",type=Path,required=True)
    args = parser.parse_args()
    data = check(*(getattr(args,k).resolve() for k in ("godot","engine","package","out","grade")))
    print(data["clock"],data["summary"]["sources"])

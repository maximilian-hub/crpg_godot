"""Bind a move to its exact resulting board and common tactical quality tests."""
from pathlib import Path
from statistics import geometric_mean, median

from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers
from time_dupre_wider import ARMS, AUDIT, BATCHES, PANEL, PREVIOUS, ROOT

ORACLE = ROOT/"replies.gd"
REFERENCE = "historic"


def historical(items):
    earlier = read(AUDIT)["panel"]
    later = read(PREVIOUS)["runs"]
    results = {}
    for k,case in items.items():
        if k in PANEL:
            t = earlier[k]
            compare(t["position_sha256"],sha(case["position"]))
            a = t["incumbent"]
            old = dict(archived=a["move"].replace("-",""),path=a["path"])
            times = [a["think_us"]]
            status = [a["status"]]
        else:
            rows = [r for i in range(1,4) for r in later["seven"+str(i)] if r["id"]==k]
            compare(3,len(rows))
            for r in rows:
                compare(r["move"],notation(r["path"]))
                compare(rows[0]["path"],r["path"])
            old = dict(played=rows[0]["path"])
            times = [r["elapsed_us"] for r in rows]
            status = [r["status"] for r in rows]
        results[k] = dict(old=old,times=times,status=status)
    return results


def label(m):
    # Executed events already encode every choice in the move label.
    return notation(m)


def examine(godot,out,items,games):
    history = historical(items)
    tasks,lookup = {},{}
    for k,case in items.items():
        def store_move(fields):
            tag = sha([k,fields])
            tasks[tag] = dict(id=tag,position=case["position"],**fields)
            return tag
        refs = {REFERENCE:[store_move(history[k]["old"])]}
        for arm in ARMS:
            refs[arm] = [store_move(dict(played=games[arm,b][k]["played"])) for b in BATCHES]
        lookup[k] = refs
    tested = integers(group(godot,out/"replies",list(tasks.values()),resource(ORACLE)))
    compare(list(tasks),[t["id"] for t in tested])
    responses = {r["id"]:r for r in tested}
    actual,events = {},{}
    for k,case in items.items():
        results = {}
        for arm,tags in lookup[k].items():
            decisions = []
            for j,tag in enumerate(tags):
                r = responses[tag]
                event = r["played"]
                require(r["replies"] or r["winner"],"Missing challenge")
                if arm!=REFERENCE:
                    game = games[arm,BATCHES[j]][k]
                    compare(game["played"],event)
                    compare(game["settled"],r["settled"],k)
                elif k in PANEL:
                    a = history[k]["old"]
                    compare([a["archived"],a["path"],[]],[notation(event),event["path"],event["choices"]])
                else: compare(history[k]["old"]["played"],event)
                if k=="fork14": compare(2,r["rooks"])
                # Compare like positions even when the public streams differ.
                board = r["public"]
                compare(dict(r["settled"],random_states=board["random_states"]),board)
                key = sha([k,event])
                compare(board,actual.setdefault(key,board))
                worst = r["worst"]
                note = dict(id=key,board=sha(board),name=label(event),move=event,actor=r["actor"],winner=r["winner"],
                            before=r["start"],after=r["after"],worst=worst,leaves=r["leaves"],prompts=r["prompts"],
                            replies=len(r["replies"]),losing=sum(1-t["grade"]["safe"] for t in r["replies"]),
                            exposure=-worst["covered"],sample=sha(r["replies"]))
                compare(note,events.setdefault(key,note))
                decisions.append(key)
            results[arm] = decisions
        history[k].update(events=results)
    return dict(inputs=sha(tasks),outcomes=sha(tested),oracle=digest(ORACLE),
                decisions=history,events=events),actual


def evaluation(e):
    if e["winner"]: return 0 if e["winner"]=="draw" else (1000000 if e["winner"]==e["actor"] else -1000000)
    return median(e["scores"][-2:])


def lost(e,index):
    return (e["winner"] not in ("draw",e["actor"])) if e["winner"] else e["scores"][index]<=-999_990


def compare_result(k,e,others):
    reasons = []
    if not e["worst"]["safe"]: reasons.append("immediate loss")
    if any(t["winner"]==t["actor"] for t in others) and e["winner"]!=e["actor"]: reasons.append("missed win")
    if k=="fork14" and not e["worst"]["fork"]: reasons.append("fork")
    if any(evaluation(e)<evaluation(t) for t in others): reasons.append("depth")
    if any(lost(e,i) and any(not lost(t,i) for t in others) for i in (-1,-2)): reasons.append("terminal")
    return reasons


def score_arm(k,arm,events,history,records):
    refs = [events[t] for a in (REFERENCE,"live") for t in history["events"][a]]
    rows = []
    for batch,tag in zip(BATCHES,history["events"][arm]):
        r = records[arm,batch][k]
        event = events[tag]
        flags = compare_result(k,event,refs)
        t = r["commit_us"]
        if t>7_000_000: flags.append("time")
        if r["answers_us"] and max(r["answers_us"])>7_000_000: flags.append("answer")
        if r.get("actual","worker")!="worker" or r.get("reason"): flags.append("reserve")
        f = r.get("forecast",{})
        late = r.get("think_us",r.get("elapsed_us"))
        require(0<=late<=t,"Commitment predates thought")
        if arm=="live": require(not r["performance"]["book_hit"],"Book contamination")
        rows.append(dict(event=tag,name=event["name"],depth=f.get("depth"),verified=f.get("verification"),
                         status=f.get("status",r.get("performance",{}).get("selected_status")),
                         work=f.get("resolutions",r.get("performance",{}).get("core_resolution_count")),
                         think=late,commit=t,answers=r["answers_us"],flags=flags))
    old = median(history["times"])
    current = median(r["commit"] for r in rows)
    return dict(eligible=not any(t["flags"] for t in rows),old_us=old,new_us=current,
                median_us=median(r["think"] for r in rows),slowest=max(r["commit"] for r in rows),
                ratio=round(old/current,4),trials=rows)


def aggregate(keys,rows):
    supported = [k for k in keys if k in rows]
    common = [k for k in supported if rows[k]["eligible"]]
    def metric(group):
        if not group: return {}
        old = sum(rows[k]["old_us"] for k in group)
        new = sum(rows[k]["new_us"] for k in group)
        return dict(total_us=[old,new],ratio=round(old/new,4),
                    geometric=round(geometric_mean(rows[k]["old_us"]/rows[k]["new_us"] for k in group),4))
    return dict(n=len(keys),supported=len(supported),common=common,
                missed=[k for k in supported if k not in common],unsupported=[k for k in keys if k not in supported],
                all=metric(supported),matched=metric(common))

"""Re-evaluate actual accepted openings without the proposal or its early stop."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_games import track
from check_dupre_book_play import inspect_book, question
from check_dupre_development_cases import CONTROL, safety_tests
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import extra, name, replay
from dupre_lab_play import replay as certificates
from dupre_repertoire import ROOT, query
from dupre_supplement import digest, read, require, save, sha
from review_dupre_development import challenge, one_earlier
from time_dupre_book_games import CLOCK, play

PLAN = ROOT/"recovery.json"
STUDY = ROOT/"recovery-results.json"
CHALLENGE = ROOT/"recovery-resistance.json"
LABEL = "book"


def plain(p,target):
    q = query(p,7)
    if target:
        q.update(id="",target=target)
        q["id"] = sha(q)
    return q


def selected(book,direct,source):
    mark,games = play(book,direct,source)
    compare(read(CLOCK)["seal"],sha(mark))
    items = {}
    for label,game in games.items():
        summaries,turns = track(game)
        for n,(v,t) in enumerate(zip(summaries["rows"],turns),1):
            if v["hit"]: items[label+"/"+str(n)] = t
    compare(136,len(items))
    compare(74,sum(t["details"]["book"]["recovery"] for _,t,_ in items.values()))
    return items


def forecasts(engine,inputs,lines,claims,proofs):
    answers = run(engine,list(inputs.values()))
    compare(len(answers),len(inputs))
    results = {}
    for (key,q),r in zip(inputs.items(),answers):
        p = q["position"]
        require(r["status"]=="completed" and r["stop"] in ("","target","book"),"Review incomplete "+key)
        extra(r)
        if r["verification"]!="none": claims[key] = p,r
        if r["verification"]=="reply_win": proofs[key] = p,r
        for it in r["iterations"]:
            lines[sha([p,it["score"],it["line"]])] = p,it,False
        results[key] = r
    return results


def choice(board,result,starts):
    m = result["line"][0]
    k = sha([board,m])
    starts[k] = dict(id=k,position=board,moves=[m],cost=50)
    return dict(board=k,move=name(m),work=result["resolutions"],stop=result["stop"] or result["status"],
                depth=0 if result["stop"]=="book" else result["depth"],verified=result["verification"])


def approval(p,result,full):
    # Verify the candidate score in the previous two searches as well.
    # Only the first root gets a guaranteed full window.
    candidate = result["line"][0]
    gaps = []
    for i in range(3,result["depth"]):
        row = result["tables"][i][0]
        compare([candidate,"exact"],[row["action"],row["bound"]])
        compare(full["iterations"][i]["score"],result["iterations"][i]["score"])
        gaps.append(int(full["iterations"][i]["score"]-row["value"]))
    require(gaps[-1]==0 and gaps[-2]<=10 and len(p["pieces"])==32,"Incorrect fast approval")
    return gaps


def panel(engine,items,lines,claims,proofs):
    requests,keys = {},{}
    for label,(_,t,target) in items.items():
        p = t["public"]
        jobs = [question(t,target),plain(p,target),plain(p,0)]
        keys[label] = [j["id"] for j in jobs]
        for q in jobs:
            compare(requests.setdefault(q["id"],q),q)
    print("Verify",len(requests),"questions",flush=True)
    results = forecasts(engine,requests,lines,claims,proofs)
    starts,cases = {},{}
    for label,(fast,normal,deep) in keys.items():
        p,t,_ = items[label]
        actual,prior,full = [results[key] for key in (fast,normal,deep)]
        inspect_book(p,t,requests[fast],actual)
        require(full["depth"]==7 and not full["stop"],"Review a short proof "+label)
        for it,ref in zip(prior["iterations"],full["iterations"]): compare(ref["score"],it["score"])
        board = t["public"]
        gap = approval(board,actual,full)
        advice = t["details"]["book"]
        a,b = choice(board,actual,starts),choice(board,prior,starts)
        row = cases.setdefault(fast,dict(samples=[],actor=board["current_turn"],players={CONTROL:b,LABEL:a},
                    checked=actual["depth"],gaps=gap,reference=[int(i["score"]) for i in full["iterations"][4:7]],
                    best=name(full["line"][0]),full=full["resolutions"]))
        compare(row["players"],{CONTROL:b,LABEL:a})
        row["samples"].append(dict(id=label,family=advice["family"],recovery=advice["recovery"]))
    print("Choices",len(starts),"positions",len(cases),flush=True)
    return cases,starts,dict(inputs=sha(requests),outputs=sha(results),queries=len(requests))


def summarize(cases,recovery):
    rows = [case for case in cases.values() for v in case["samples"] if v["recovery"]==recovery]
    return dict(n=len(rows),checked=Counter(str(t["checked"]) for t in rows),
                changed=sum(t["players"][CONTROL]["board"]!=t["players"][LABEL]["board"] for t in rows),
                work={a:sum(t["players"][a]["work"] for t in rows) for a in (CONTROL,LABEL)},
                full=sum(t["full"] for t in rows),keep=sum(t["strict"] for t in rows),
                gap6=Counter(str(t["at_six"]) for t in rows),gap7=Counter(str(t["at_seven"]) for t in rows))


def audit(godot,book,direct,source,out):
    engine,_,version = players(book)
    items = selected(book,direct,source)
    lines,claims,proofs = {},{},{}
    rows,starts,inputs = panel(engine,items,lines,claims,proofs)
    out.mkdir()
    facts,coverage,after = safety_tests(godot,out,starts)
    # Assess even the shortcuts that agree with ordinary search when
    # estimating the cost in coverage of a stronger admission condition.
    neutral,query_ids = {},{}
    for key,row in rows.items():
        position = after[row["players"][LABEL]["board"]]
        require(not position["battle"]["over"] and position["current_turn"]!=row["actor"],
                "Retained or terminal shortcut")
        jobs = [query(position,d) for d in (5,6)]
        neutral.update({q["id"]:q for q in jobs})
        query_ids[key] = [q["id"] for q in jobs]
    replies = forecasts(engine,neutral,lines,claims,proofs)
    disputes,saved = {},{}
    for key,row in rows.items():
        a,b = row["players"][LABEL],row["players"][CONTROL]
        for v in (a,b): v["risks"] = facts[v["board"]]
        fifth,sixth = [replies[n] for n in query_ids[key]]
        row["at_six"] = row["reference"][1]-one_earlier(-int(fifth["value"]))
        row["at_seven"] = row["reference"][2]-one_earlier(-int(sixth["value"]))
        require(min(row["at_six"],row["at_seven"])>=0,"Candidate outscored the full search")
        if row["checked"]==6: compare(row["gaps"][2],row["at_six"])
        row["strict"] = row["gaps"][1]==row["at_six"]==0
        if a["board"]!=b["board"]:
            disputes[key] = row
            for v in (a,b): saved[v["board"]] = after[v["board"]]
    save(out/"positions.json",saved)
    trees = prove(godot,out/"trees",claims)
    direct_wins = certificates(godot,out,proofs,{})
    (out/"audit").mkdir()
    checked = replay(godot,out/"audit",lines)
    return dict(script=digest(Path(__file__)),protocol=digest(PLAN),source=digest(CLOCK),player=version,
                ordinary=inputs,neutral=sha(replies),positions=sha(saved),choices=sha(after),
                wins=direct_wins,trees=sha(trees),safety=coverage,replay=checked,cases=rows,changed=disputes,
                summary={role:summarize(rows,role=="recovery") for role in ("direct","recovery")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","source","out"):
        parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--direct",type=Path)
    parser.add_argument("--renew",action="store_true")
    args = parser.parse_args()
    godot,book,source,out = [getattr(args,k).resolve() for k in ("godot","book","source","out")]
    if args.renew:
        result = challenge(godot,book,source,out,study=STUDY,contenders=(LABEL,))
        save(out/CHALLENGE.name,result)
    else:
        if not args.direct: parser.error("Provide --direct for the opening replay")
        result = audit(godot,book,args.direct.resolve(),source,out)
        save(out/STUDY.name,result)
    print(result["summary"])

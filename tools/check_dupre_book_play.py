"""Independently reproduce opening decisions, their real execution and timing."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from build_dupre_book import players
from check_dupre_book import ARCHIVE as SCORES
from check_dupre_combined_clock import match
from check_dupre_grant_clock import submitted
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_engine_cases import group, resource
from dupre_gain_wide import ORACLE
from dupre_grants import extra, replay
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_pace import TARGETS
from dupre_repertoire import REPORT
from dupre_supplement import digest, move, read, require, save, sha
from run_dupre_wraith_targets import integers
from run_dupre_wraith_worker import check_row
from time_dupre_book import CLOCK, PROFILES, play


def question(t,target,depth=7):
    f = t["forecast"]
    limit = f["resolutions"] if f.get("stop")=="clock" else -1
    q = dict(request("",t["public"],depth,limit),target=target)
    candidate = t["details"]["book"].get("proposed")
    if candidate: q["opening"] = dict(action=candidate)
    return dict(q,id=sha(q))


def inspect_book(p,t,q,result):
    # Check the completed iteration before stripping the special stop
    # label for the generic transport checker. Never award depth credit.
    f = t["forecast"]
    d = f["depth"]
    compare(["completed","book","none"],[result["status"],result["stop"],result["verification"]])
    compare([0,d,d],[t["details"]["depth"],result["depth"],f["attempted"]])
    require(d in (5,6) and len(p["pieces"])==32 and "opening" in q,"Shortcut outside eligibility")
    move_data = dict(q["opening"]["action"])
    compare(move_data.pop("color"),p["current_turn"])
    compare(move_data,f["line"][0])
    compare(d,len(result["tables"]))
    for j in (d-2,d-1):
        first = result["tables"][j][0]
        compare(["exact",move_data],[first["bound"],first["action"]])
        gap = result["iterations"][j]["score"]-first["value"]
        require(0<=gap<=(10 if j==d-2 else 0),"Insufficient tactical approval")
    check_row(dict(submitted(t),forecast=dict(submitted(t)["forecast"],stop="")),p,dict(result,stop=""))


def review(godot,engine,out,items):
    inputs,queries = {},{}
    for k,(p,t,target) in items.items():
        if t["actual"]=="emergency": continue
        q = question(t,target)
        queries[q["id"]] = q
        inputs[k] = q["id"]
    results = dict(zip(queries,run(engine,list(queries.values()))))
    compare(len(queries),len(results))
    short,strategies,lines = {},{},{}
    for k,(p,t,target) in items.items():
        f = t["forecast"]
        if k not in inputs:
            match(p,t,target,dict(status="unsupported") if t["reason"]=="unsupported" else None,short)
            continue
        key = inputs[k]
        expected = results[key]
        extra(f)
        if f["stop"]=="book":
            inspect_book(p,t,queries[key],expected)
        else:
            match(p,t,target,expected,short)
        strategies[key] = t["public"],expected
        for it in expected["iterations"]:
            lines[sha([t["public"],it["score"],it["line"]])] = t["public"],it,False
    verified = prove(godot,out/"trees",strategies)
    return dict(questions=len(queries),inputs=sha(queries),answers=sha(results),
                strategies=len(verified),trees=sha(verified),short=certificates(godot,out,short,{}),
                replay=replay(godot,out,lines))


def safety(godot,out,items):
    tasks,links = {},{}
    for k,(p,t,_) in items.items():
        tag = sha([p,t["played"]])
        job = dict(id=tag,position=p,played=t["played"])
        compare(tasks.setdefault(tag,job),job)
        links[k] = tag
    answers = {}
    prompts = leaves = responses = 0
    jobs = list(tasks.values())
    for i in range(0,len(jobs),64):
        batch = integers(group(godot,out/("cover"+str(i)),jobs[i:i+64],resource(ORACLE)))
        for r in batch:
            responses += len(r["replies"])
            prompts += r["prompts"]
            leaves += r["leaves"]
            answers[r["id"]] = r
    compare(list(tasks),list(answers))
    facts = {}
    for k,(p,t,_) in items.items():
        row = answers[links[k]]
        compare([t["played"],t["settled"]],[row["played"],row["settled"]])
        facts[k] = dict(hp=row["worst"]["hp"]-row["start"]["hp"],safe=row["worst"]["safe"],
                        material=row["worst"]["material"]-row["start"]["material"],winner=row["winner"])
    return facts,dict(tests=len(tasks),inputs=sha(jobs),results=sha(answers),
                      prompts=prompts,replies=responses,outcomes=leaves)


def summary(rows):
    if not rows: return dict(n=0)
    times = [r["us"] for r in rows]
    return dict(n=len(rows),median=median(times),max=max(times),total=sum(times),
                stops=dict(Counter(r["stop"] for r in rows)),late=sum(v>7000000 for v in times),
                emergency=sum(bool(r["error"]) for r in rows))


def note(row):
    d = row["details"]
    f = row["forecast"]
    hit = f.get("stop")=="book"
    a,b = row["before"],row["after"]
    book = d["book"]
    selected = book.get("proposed")
    compare(d["book_enabled"] and hit,bool(book.get("hit")))
    compare(b["book_moves_played"],a["book_moves_played"]+int(book.get("matched",False)))
    if a["family"]: compare(a["family"],b["family"])
    require(b["book_moves_played"]<=7,"Book limit")
    if not d["book_enabled"]:
        compare([{},a,row["random_before"]],[book,b,row["random_after"]])
    if hit:
        require(selected and book["matched"] and b["family"]==book["family"],"Incorrect opening report")
    require(row["ticket_us"]<=row["submit_us"]<=row["think_us"]<=row["commit_us"],"Negative clock")
    stop = f.get("stop") or f.get("verification","unknown")
    return dict(move=move(row["played"]),proposed=move(selected) if selected else "",
                family=b["family"],reason=book.get("reason",""),hit=hit,matched=book.get("matched",False),
                recovery=book.get("recovery",False),prepare=book.get("prepare_us",0),depth=d["depth"],
                stop=stop,actual=row["actual"],error=row["reason"],us=row["commit_us"],answers=row["answers_us"])


def compare_first(godot,book,folder,source,out):
    out.mkdir()
    engine,_,build = players(book)
    info,records = play(book,folder,source)
    original = read(REPORT)["panels"]
    direct = read(SCORES)
    compare(build,direct["build"])
    checks,views = {},{}
    for pace,enabled,job,t in records:
        k = job["id"]
        p = job["position"]
        v = note(t)
        require(t["details"]["book_enabled"]==enabled,"Changed preference")
        compare(pace,t["details"]["pace"])
        label = pace+("/on/" if enabled else "/off/")+k
        checks[label] = p,t,TARGETS[pace]
        if enabled:
            ref = original[k]
            compare([ref["family"],ref["ordinary"] or ""],[v["family"],v["proposed"]])
            if ref["why"]: compare(ref["why"],v["reason"])
            if v["proposed"]:
                expected = direct["cases"][k][v["proposed"]]["hit"]
                v["comparison"] = expected
                if v["hit"]: compare(expected,t["forecast"]["depth"])
        views[label] = v
    print("Fixed-work verification",len(checks),flush=True)
    verified = review(godot,engine,out,checks)
    facts,safe = safety(godot,out,checks)
    for k,t in facts.items(): views[k]["risks"] = t
    results = {}
    for pace in PROFILES:
        on = [r for k,r in views.items() if k.startswith(pace+"/on/")]
        absent = [k.rsplit("/",1)[-1] for k in views if k.startswith(pace+"/off/")]
        paired = {key:[views[pace+"/"+mode+"/"+key] for key in absent] for key,mode in (("book","on"),("plain","off"))}
        results[pace] = dict(on=summary(on),choices=summary([r for r in on if r["hit"]]),
                             gating=summary([r for r in on if not r["hit"]]),
                             paired={k:summary(v) for k,v in paired.items()},
                             missing=[r for r in on if r.get("comparison") and not r["hit"]])
    return dict(tool=digest(Path(__file__)),sealed=sha(info),player=build,cases=views,summary=results,
                verified=verified,safety=safe,scores=digest(SCORES))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","out")
    for name in keys: parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    result = compare_first(*(getattr(args,k).resolve() for k in keys))
    save(args.out/CLOCK.name,result)
    print(result["summary"],result["safety"])

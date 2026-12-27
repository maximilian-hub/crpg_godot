"""Compare deferring exact restarts or all Wraith replacements under recorded limits."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_variant import layout
from check_dupre_book_play import inspect_book, question
from check_dupre_combined_clock import match
from check_dupre_horizon import inputs
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_engine_baseline import verified
from dupre_grants import name, replay
from dupre_lab_play import replay as certificates
from dupre_loops import assess
from dupre_match_safety import first
from dupre_native_depth import run_search
from dupre_pace import TARGETS
from dupre_restarts import (ARCHIVE as BASE, ARMS, SCRIPT, WRAITH, chase_state, deferred,
                            examine, launch, owned, schedule)
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import PACE, restore, series

ARCHIVE = WRAITH/"decisions.json"
PRIOR = "prior"
ORDER = (PRIOR,*ARMS)


def affected(p):
    return len(owned(p))==2


def ordering(arm,p,r):
    for table in r["tables"][3:r["depth"]]:
        grouped = [deferred(arm,p,row["action"]) for row in table]
        compare(sorted(grouped),grouped)


def maintain(q,a,b):
    compare(a["iterations"][:3],b["iterations"][:3])
    compare(a["tables"][:3],b["tables"][:3])
    for old,new in zip(a["iterations"],b["iterations"]):
        compare(old["score"],new["score"],q["id"])
    if a!=b:
        require(affected(q["position"]) and not q.get("exact"),"Unexpected intervention")


def regression(baseline,dataset,engines):
    verified(baseline)
    jobs = list(inputs(read(baseline/"boards.json"),dataset))
    compare(587,len(jobs))
    # The experiment only changes order at the root. With fewer than
    # two active pursuits all work including the exact cutoff must match.
    seen = {}
    for arm in ORDER:
        results = []
        for i in range(0,len(jobs),16):
            batch = jobs[i:i+16]
            results.extend(run_search(engines[arm]/"checks",batch))
        seen[arm] = results
    changed = {k:[] for k in ARMS}
    for i,q in enumerate(jobs):
        a = seen[PRIOR][i]
        for arm in ARMS:
            r = seen[arm][i]
            if a!=r:
                maintain(q,a,r)
                ordering(arm,q["position"],r)
                changed[arm].append([i,q["id"],q["work"],a["depth"],r["depth"],
                                     a["line"][0]==r["line"][0]])
    return dict(jobs=len(jobs),inputs=sha(jobs),answers={k:sha(v) for k,v in seen.items()},changed=changed)


def stress(trial,arm,q):
    # Preserve the order and values of exact controls. Validate partial
    # publication before, within and after the first affected iteration.
    base = {**q,"ms":-1,"work":-1,"target":0,"depth":4}
    require("opening" not in base,"Unexpected opening at capacity")
    engine = trial/"engine/checks"
    full, = run_search(engine,[base])
    compare(4,full["depth"])
    require(any(deferred(arm,q["position"],r["action"]) for r in full["tables"][3]),"Empty stress")
    x,y = full["iterations"][2]["resolutions"],full["resolutions"]
    points = [0,1,x-1,x,x+1,y-1,y]
    jobs = [dict(base,work=v) for v in points]
    jobs.extend([dict(base,exact=True),base])
    rows = run_search(engine,jobs)
    compare(rows,run_search(trial/"guard/checks",jobs))
    for work,r in zip(points,rows):
        compare(work,r["resolutions"])
        if work==y: compare(full,r)
        else:
            compare("work",r["stop"])
            compare(full["iterations"][:r["depth"]],r["iterations"])
    compare(full,rows[-1])
    compare(full["value"],rows[-2]["value"])
    require(all(row["bound"]=="exact" for row in rows[-2]["root_rows"]),"Incomplete exact control")
    return dict(cuts=points,inputs=sha(jobs),answers=sha(rows),roots=len(rows[-2]["root_rows"]),
                exact=sha(rows[-2]))


def cases(source,jobs):
    for k,t in schedule(jobs).items():
        _,turns = restore(source,k,t)
        for i,row in enumerate(turns,1):
            if affected(row["public"]):
                yield k,i,row,turns[i-2]["settled"] if i>1 else t["position"]


def approved(q,r,lines):
    if r["stop"]!="book": return assess(q,r,lines)
    # Intact armies can receive advice after both Wraiths were cast.
    # Verify approval before checking the corresponding completed tables.
    d = r["depth"]
    p = q["position"]
    require(len(p["pieces"])==32 and d in (5,6) and "opening" in q,"Ineligible advice")
    action = dict(q["opening"]["action"])
    compare(p["current_turn"],action.pop("color"))
    compare([action,"none"],[r["line"][0],r["verification"]])
    for i in (d-2,d-1):
        first = r["tables"][i][0]
        compare([action,"exact"],[first["action"],first["bound"]])
        require(0<=r["iterations"][i]["score"]-first["value"]<=(10 if i==d-2 else 0),
                "Insufficient tactical approval")
    return assess(dict(q,depth=d),dict(r,stop=""),lines)


def view(q,r):
    move = r["line"][0]
    p = q["position"]
    return dict(move=name(move),route=sha(move),board=sha([p,move]),value=r["value"],depth=r["depth"],
                work=r["resolutions"],verified=r["verification"],stop=r["stop"] or r["status"],
                cast=launch(p,move),restart=deferred("restart",p,move))


def collect(source,jobs,engines):
    rows,lines,starts,trees,short,pins = {},{},{},{},{},{}
    requests,answers,skipped = [],[],[]
    target = TARGETS[PACE]
    for k,i,r,actual in cases(source,jobs):
        label = k+"/"+str(i)
        if r["actual"]!="worker":
            skipped.append(dict(id=label,reason=r["reason"]))
            continue
        q = question(r,target)
        p = q["position"]
        key = q["id"]
        if key in rows:
            rows[key]["samples"].append(label)
            continue
        a, = run(engines[PRIOR],[q])
        if a["stop"]=="book": inspect_book(p,r,q,a)
        else: match(p,r,target,a,short)
        if "opening" in q: compare(0,q["opening"]["action"]["kind"])
        legal = approved(q,a,lines)
        raw = {PRIOR:a}
        for arm in ARMS:
            b, = run(engines[arm],[q])
            maintain(q,a,b)
            require(legal==approved(q,b,lines),"Dropped route")
            ordering(arm,p,b)
            raw[arm] = b
        if "opening" not in q and deferred("restart",p,a["line"][0]) and a["depth"]>=4:
            pins.setdefault(p["current_turn"],q)
        models = {}
        for arm,t in raw.items():
            if t["verification"]!="none": trees[sha([key,arm])] = p,t
            if t["verification"]=="reply_win": short[sha([p,t["proof"]])] = p,t
            models[arm] = view(q,t)
        for arm,t in raw.items():
            if arm!=PRIOR and models[arm]["board"]==models[PRIOR]["board"]: continue
            h = models[arm]["board"]
            starts[h] = dict(id=h,position=p,moves=[t["line"][0]],cost=50)
        rows[key] = dict(actor=p["current_turn"],position=chase_state(actual),players=models,samples=[label])
        requests.append(sha(q))
        answers.append(sha(raw))
    return rows,lines,starts,trees,short,pins,dict(inputs=sha(requests),answers=sha(answers),skipped=skipped)


def distinct(rows):
    result = {}
    for k,d in rows.items():
        players = d["players"]
        ordered = {v:players[v]["route"] for v in ORDER}
        if len(set(ordered.values()))==1: continue
        tag = sha([d["position"],ordered])
        if tag not in result: result[tag] = dict(d,request=k,samples=[])
        result[tag]["samples"].extend(d["samples"])
    return result


def totals(cases):
    result = {}
    for arm in ORDER:
        pairs = [(c["players"][PRIOR],c["players"][arm]) for c in cases]
        result[arm] = dict(n=len(pairs),changed=sum(a["board"]!=b["board"] for a,b in pairs),
                           casts=sum(b["cast"] for a,b in pairs),restarts=sum(b["restart"] for a,b in pairs),
                           work=sum(b["work"] for a,b in pairs),depths=Counter(str(b["depth"]) for a,b in pairs),
                           deeper=sum(a["depth"]<b["depth"] for a,b in pairs),
                           shallower=sum(a["depth"]>b["depth"] for a,b in pairs),
                           weaker=sum(a["risks"]["safe"]>b["risks"]["safe"] for a,b in pairs),
                           damage=sum(a["risks"]["hp"]>b["risks"]["hp"] for a,b in pairs))
    return result


def check(godot,baseline,book,direct,source,restart,dismiss,out):
    player = players(book)[0]
    variants = dict(restart=restart,dismiss=dismiss)
    versions = {k:layout(k,book,d) for k,d in variants.items()}
    engines = {PRIOR:player,**{k:d/"engine" for k,d in variants.items()}}
    seal,jobs = series(book,direct,source)
    original = read(BASE)
    compare([original["series"],original["script"]],[sha(seal),digest(SCRIPT)])
    compare(original["matches"],examine(jobs,source)["matches"])
    out.mkdir(exist_ok=True)
    cases,lines,starts,trees,short,pins,tags = collect(source,jobs,engines)
    compare({"white","black"},set(pins))
    guard = {arm:{side:stress(d,arm,q) for side,q in pins.items()} for arm,d in variants.items()}
    for side in pins: compare(guard["restart"][side]["exact"],guard["dismiss"][side]["exact"])
    prior = regression(baseline,direct,engines)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        facts,coverage,settled = first(godot,folder,starts)
        for item in cases.values():
            for a in item["players"].values(): a["risks"] = facts[a["board"]]
        changes = distinct(cases)
        selected = {a["board"]:settled[a["board"]] for item in changes.values() for a in item["players"].values()}
        save(out/"positions.json",selected)
        (folder/"audit").mkdir()
        verified_trees = prove(godot,folder/"verified",trees)
        fast = certificates(godot,folder,short,{})
        audit = replay(godot,folder/"audit",lines)
    split = {k:totals([v for v in cases.values() for label in v["samples"] if label.split("/")[0]==k])
             for k in schedule(jobs)}
    return dict(versions=versions,method=digest(Path(__file__)),base=digest(BASE),guard=guard,controls=prior,
                cases=cases,summary=totals(cases.values()),games=split,changed=changes,distinct=totals(changes.values()),
                safety=coverage,trees=sha(verified_trees),short=fast,replay=audit,positions=sha(selected),**tags)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","direct","source","restart","dismiss","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = check(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,result)
    print(result["summary"],"unique comparisons",len(result["changed"]))

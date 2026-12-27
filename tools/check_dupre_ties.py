"""Measure root ties and candidate preferences without modifying a search score."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_four import (ARCHIVE as STUDY, ROOT, advance, assess, four,
                              layout, name, request, run)
from check_dupre_four_misses import ARCHIVE as ERRORS, quality
from check_dupre_native import compare
from dupre_native_depth import compare_bounds
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"ties.json"
ARCHIVE = ROOT/"ties-checked.json"
PREFERENCES = ("center","pawns","combined","pieces")


def distance(a,b):
    return max(abs(i-j) for i,j in zip(a,b))


def central(point):
    return min(distance(point,(r,c)) for r in (3,4) for c in (3,4))


def preference(p,side):
    if p["battle"]["over"]: return dict.fromkeys(PREFERENCES,0)
    kings = {u["color"]:u["coordinate"] for u in p["pieces"] if u["type"]=="classic_king"}
    a,b = kings[side],kings["white" if side=="black" else "black"]
    center = central(b)-central(a)
    pawns = pieces = 0
    for m in p["pieces"]:
        if m["type"]=="classic_king": continue
        q = m["coordinate"]
        advantage = distance(b,q)-distance(a,q)
        if m["type"]=="pawn": pawns += advantage
        pieces += advantage
    return dict(center=center,pawns=pawns,combined=center+pawns,pieces=pieces)


def analyze(cases):
    ties = [k for k,c in cases.items() if len(c["leaders"])>1]
    choices = [len(c["leaders"]) for c in cases.values()]
    summary = {}
    for pref in PREFERENCES:
        changes,swing = {},Counter()
        for k,r in cases.items():
            before = r["leaders"][0]
            after = max(r["leaders"],key=lambda t:t["features"][pref])
            if before==after: continue
            label = before["result"]+" to "+after["result"]
            swing[label] += 1
            changes[k] = label
        summary[pref] = dict(n=len(changes),swing=swing,
              recover=[k for k,c in changes.items() if c=="miss to kept"],
              lost=[k for k,c in changes.items() if c=="kept to miss"])
    marks = [set(t["result"] for t in c["leaders"]) for c in cases.values()]
    return dict(n=len(cases),ties=len(ties),moves=sum(choices),most=max(choices),
           uncertain=sum("unknown" in m for m in marks),
           mixed=sum("kept" in m and "miss" in m for m in marks),
           all_missed=sum(m=={"miss"} for m in marks),summary=summary)


def compare_choices(godot,out,study,boards,arm,folder):
    jobs = [request(k,m["position"],7) for k,m in boards.items()]
    strict = [dict(q,exact=True) for q in jobs]
    regular,full = [run(folder,queries) for queries in (jobs,strict)]
    pending,records = {},{}
    for q,r,answer in zip(jobs,regular,full):
        k = q["id"]
        meta = boards[k]
        compare(study["cases"][k]["players"][arm],assess(meta,r,7))
        require(not answer["stop"] and answer["depth"]==7,"Missing depth")
        ties = compare_bounds(r,answer)
        rows = answer["tables"][-1]
        top = [v["action"] for v in rows if v["value"]==answer["value"]]
        compare(r["line"][0],top[0])
        items = []
        for move in top:
            code = sha([q["position"],move])
            pending[code] = dict(id=code,position=q["position"],moves=[move],cost=50)
            items.append(dict(move=name(move),code=code,result=quality(meta,move)))
        compare(len(items),len(set(v["move"] for v in items)))
        records[k] = dict(score=answer["value"],leaders=items,ties=ties,work=answer["resolutions"])
    with TemporaryDirectory(dir=out) as tmp:
        played = advance(godot,Path(tmp),list(pending.values()))
    features = {}
    for row in played:
        k = row["id"]
        p = pending[k]["position"]
        features[k] = preference(row["position"],p["current_turn"])
    for v in records.values():
        for t in v["leaders"]:
            t["features"] = features[t.pop("code")]
    return dict(cases=records,summary=analyze(records),exact=sha(full),submitted=sha(played),
                work=sum(c["work"] for c in records.values()),commands=sum(r["work"] for r in played))


def check(godot,book,source,proof,trial,entry_build,panel,out):
    out.mkdir(exist_ok=True)
    study = read(STUDY)
    compare(study,read(panel/STUDY.name))
    compare(study["trial"],layout(book,trial,entry_build))
    inputs = four.build(godot,book,source,proof,panel)
    compare(study["sample"],inputs["sample"])
    arms = {}
    for arm,where in (("previous",trial),("trial",entry_build)):
        arms[arm] = compare_choices(godot,out,study,inputs["boards"],arm,where/"engine")
        print(arm,arms[arm]["summary"],flush=True)
    save(out/ARCHIVE.name,dict(study=digest(STUDY),prior=digest(ERRORS),plan=digest(PLAN),
                               script=digest(Path(__file__)),arms=arms))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","proof","trial","entry_build","panel","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

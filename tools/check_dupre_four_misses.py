"""Resolve the full root scores of the four-piece errors, then check what depth alone buys."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_four as four
from build_dupre_horizon import layout as horizon
from check_dupre_entry_search import confirm
from check_dupre_four import (ARCHIVE as SOURCE, ROOT, advance, assess, certificates,
                              layout, name, prove, request, run, validate)
from check_dupre_native import compare
from dupre_native_depth import compare_bounds
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"misses.json"
ARCHIVE = ROOT/"misses-checked.json"
MAXIMUM = 6000000


def quality(meta,move):
    option, = [r for r in meta["choices"] if r["action"]==move]
    l,h = option["bounds"]
    if l==meta["root"]: return "kept"
    return "miss" if h<meta["root"] else "unknown"


def expose(meta,ordered,full):
    require(full["depth"]==7 and not full["stop"],"Unfinished full comparison")
    ties = compare_bounds(ordered,full)
    rows = full["tables"][-1]
    values = {name(r["action"]):int(r["value"]) for r in rows}
    compare(len(rows),len(values))
    best = max(values.values())
    top = [r["action"] for r in rows if r["value"]==best]
    return dict(scores=values,leaders=Counter(quality(meta,m) for m in top),
                move=name(ordered["line"][0]),best=best,ties=ties,work=full["resolutions"])


def check(godot,book,source,proof,trial,entry_build,deeper,panel,out):
    out.mkdir(exist_ok=True)
    study = read(SOURCE)
    compare(study,read(panel/SOURCE.name))
    compare(study["trial"],layout(book,trial,entry_build))
    high = horizon(deeper,book)
    test = four.build(godot,book,source,proof,panel)
    compare(study["sample"],test["sample"])
    boards = {k:test["boards"][k] for k,r in study["cases"].items()
              if any(v["status"]=="miss" for v in r["players"].values())}
    cells = four.table(source/"classic.bin")
    questions = [request(k,m["position"],7) for k,m in boards.items()]
    wide = [dict(q,exact=True) for q in questions]
    extended = [dict(q,depth=20,work=MAXIMUM) for q in questions]
    models,lines,detail,trees,quick = {k:{} for k in boards},{},{},{},{}
    def include(q,answer,exact,enabled):
        k,p = q["id"],q["position"]
        h = sha([k,answer])
        if not exact and answer["verification"]!="none": trees[h] = p,answer
        if not exact and answer["verification"]=="reply_win": quick[h] = p,answer
        for it in answer["iterations"]:
            s = sha([p,it["line"]])
            lines[s] = dict(id=s,position=p,moves=it["line"],cost=50)
            detail.setdefault(s,[]).append((p,it,enabled))
    for role,engine in (("previous",trial),("trial",entry_build)):
        results = run(engine/"engine",questions)
        full = run(engine/"engine",wide)
        for q,r,x in zip(questions,results,full):
            k = q["id"]
            compare(study["cases"][k]["players"][role],assess(boards[k],r,7))
            models[k][role] = expose(boards[k],r,x)
            include(q,r,False,role=="trial")
            include(q,x,True,role=="trial")
    long = run(deeper/"engine",extended)
    for q,r in zip(extended,long):
        k = q["id"]
        meta = boards[k]
        review = validate(meta["position"],r,20)
        values = [quality(meta,it["line"][0]) for it in r["iterations"]]
        status = quality(meta,r["line"][0])
        require(r["resolutions"]<=MAXIMUM,"Over budget")
        compare(study["cases"][k]["players"]["previous"]["history"],values[:7])
        models[k]["longer"] = dict(outcome=status,outcomes=values,**review)
        include(q,r,False,False)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        claims = prove(godot,folder/"claims",trees)
        certs = certificates(godot,folder,quick,{})
        played = advance(godot,folder,list(lines.values()))
        hits = sum(confirm(cells,p,it,r,enabled) for r in played for p,it,enabled in detail[r["id"]])
    stats = dict(n=len(models),recover=Counter(v["longer"]["outcome"] for v in models.values()),
            tied={role:sum(v[role]["leaders"].get("kept",0)>0 for v in models.values())
                  for role in ("previous","trial")},
            work=sum(r["resolutions"] for r in long),replay=len(played),scored=hits,
            lines=sum(map(len,detail.values())),commands=sum(r["work"] for r in played))
    save(out/ARCHIVE.name,dict(script=digest(Path(__file__)),source=digest(SOURCE),plan=digest(PLAN),
             extended=sha(high),inputs=sha([questions,wide,extended]),values=sha(long),replay=sha(played),
             proofs=sha(claims),quick=certs,summary=stats,cases=models))
    print(stats,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","proof","trial","entry_build","deeper","panel","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

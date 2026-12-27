"""Grade search choices against exact and bounded four-piece outcomes."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_four as four
from build_dupre_entry import ROOT, layout
from check_dupre_entry_limits import ARCHIVE as LIMITS
from check_dupre_entry_search import confirm, validate
from check_dupre_native import compare
from check_dupre_root_order import inspect, primary
from check_dupre_table import inspect as memo
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import advance, name
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"four-checked.json"


def assess(meta,r,cap):
    validate(meta["position"],r,cap)
    memo(r)
    require(r["status"]=="completed" and not r["stop"],"Unexpected cutoff")
    moves = {primary(c["action"]) for c in meta["choices"]}
    history = []
    for it,rows in zip(r["iterations"],r["tables"]):
        require(Counter(moves)==inspect(rows,it),"Incomplete legal move coverage")
        choice, = [row for row in meta["choices"] if row["action"]==it["line"][0]]
        a,b = choice["bounds"]
        if it["score"]>990000: compare(1,b)
        if it["score"]< -990000: compare(-1,a)
        status = "kept" if a==meta["root"] else "miss" if b<meta["root"] else "unknown"
        history.append(status)
    compare(it.get("ending_distance"),r.get("ending_distance"))
    return dict(status=status,bounds=[a,b],score=int(r["value"]),move=name(it["line"][0]),
                work=r["resolutions"],proof=r["verification"],depth=r["depth"],
                history=history,probes=r.get("ending_probes",0),tail=r.get("ending_distance"))


def grade(godot,folder,cells,boards,engine,*,cap=7,lookup=True):
    tests = [request(k,t["position"],cap) for k,t in boards.items()]
    answers = run(engine,tests)
    lines,detail,claims,short,model = {},{},{},{},{}
    compare(len(tests),len(answers))
    for q,r in zip(tests,answers):
        k,p = q["id"],q["position"]
        model[k] = assess(boards[k],r,cap)
        if not lookup: require("ending_probes" not in r,"Unrequested lookup")
        if r["verification"]!="none": claims[k] = p,r
        if r["verification"]=="reply_win": short[k] = p,r
        for it in r["iterations"]:
            h = sha([p,it["line"]])
            lines[h] = dict(id=h,position=p,moves=it["line"],cost=50)
            detail.setdefault(h,[]).append((p,it))
    with TemporaryDirectory(dir=folder) as tmp:
        test = Path(tmp)
        trees = prove(godot,test/"claims",claims)
        proof = certificates(godot,test,short,{})
        played = advance(godot,test,list(lines.values()))
        hits = sum(confirm(cells,p,it,row,lookup) for row in played for p,it in detail[row["id"]])
    return model,dict(requests=sha(tests),decisions=sha(answers),trees=sha(trees),short=proof,lines=len(played),
               commands=sum(r["work"] for r in played),endings=hits,replay=sha(played))


def summary(boards,models):
    return dict(n=len(models),work=sum(v["work"] for v in models.values()),
            status=Counter(v["status"] for v in models.values()),
            groups={g:Counter(v["status"] for k,v in models.items() if boards[k]["group"]==g)
                    for g in sorted(set(t["group"] for t in boards.values()))},
            depth=Counter(str(v["depth"]) for v in models.values()),
            probes=sum(v["probes"] for v in models.values()),
            errors=[k for k,v in models.items() if v["status"]!="kept"])


def changes(a,b):
    compare(list(a),list(b))
    different = [k for k in a if a[k]["move"]!=b[k]["move"]]
    return dict(changed=len(different),swings=Counter(a[k]["status"]+" to "+b[k]["status"] for k in different),
            recovered=[k for k in different if a[k]["status"]=="miss" and b[k]["status"]=="kept"],
            regressions=[k for k in different if a[k]["status"]=="kept" and b[k]["status"]=="miss"])


def audit(godot,book,source,proof,trial,entry_build,out):
    version = layout(book,trial,entry_build)
    compare(version,read(LIMITS)["version"])
    data = four.build(godot,book,source,proof,out)
    cells = four.table(source/"classic.bin")
    cases = data["boards"]
    summaries,players,evidence = {},{},{}
    for arm,location in (("previous",trial),("trial",entry_build)):
        model,check = grade(godot,out,cells,cases,location/"engine",lookup=arm=="trial")
        players[arm],evidence[arm] = model,check
        summaries[arm] = summary(cases,model)
        print(arm,summaries[arm]["status"],summaries[arm]["work"],flush=True)
    delta = changes(players["previous"],players["trial"])
    records = {k:dict(group=m["group"],root=m["root"],good=m["good"],bad=m["bad"],
                      players={a:r[k] for a,r in players.items()}) for k,m in cases.items()}
    save(out/ARCHIVE.name,dict(inputs=data["header"],sample=data["sample"],trial=version,limits=digest(LIMITS),
         script=digest(Path(__file__)),cases=records,summary=summaries,changes=delta,evidence=evidence))
    print(delta,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","proof","trial","entry_build","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

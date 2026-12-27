"""Independently score every root option where a confirmed tie changes play."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_engine import build,checked
from check_dupre_advanced import calculate,key,starts
from check_dupre_native import compare
from dupre_advanced_replay import play_lines
from dupre_advanced_ties import ARCHIVE,PATCH,PLAN,ROOT,inspect,prepare,same
from dupre_advanced_visits import ARCHIVE as VISITS,PAWN,load
from dupre_grants import name
from dupre_loops import signature
from dupre_match_safety import first
from dupre_supplement import digest,read,require,save,sha
from check_dupre_root_order import primary

RECHECK = ROOT/"ties-rechecked.json"


def standalone(book,out):
    with TemporaryDirectory() as tmp:
        expected = prepare(book/"src",Path(tmp)/"src")
    if not (out/"src").exists(): prepare(book/"src",out/"src")
    if not (out/"standalone").exists(): build(out/"standalone",out/"src")
    info = checked(out/"standalone",out/"src")
    compare(expected,info["source"])
    items = {}
    for k,rows in load().items():
        for label,pair in rows.items():
            items.setdefault(signature(pair[0]["position"]),(k+"/"+label,pair))
    compare(38,len(items))
    jobs = {label:pair for label,pair in items.values()}
    return out/"standalone/checks",dict(source=expected,binary=digest(out/"standalone/checks")),jobs


def integrated(book,table,trial,visits,out):
    from check_dupre_advanced_targets import engine
    from check_dupre_advanced_visits import ARCHIVE as REVIEW,requests
    version = engine(book,table,trial)
    require("confirmed" in version["components"],"No confirmation in combined search")
    run = read(visits/REVIEW.name)
    compare(version,run["study"])
    require(not run["alerts"],"Investigate visit regressions")
    jobs,panels = requests(load())
    exe = trial/"engine/checks"
    answers = dict(zip(jobs,calculate(exe,list(jobs.values()),visits,"work")))
    compare([run["questions"],run["outputs"]],[sha(jobs),sha(answers)])
    samples = {}
    for k,rows in panels.items():
        for label,(a,b) in rows.items():
            if answers[a]["line"][0]==answers[b]["line"][0]: continue
            # The visit panel identifies an action by the full move digest,
            # including any choices, before hashing the two alternatives.
            tag = sha([signature(jobs[a]["position"]),sha(answers[a]["line"][0]),sha(answers[b]["line"][0])])
            compare(run["tests"][b]["players"]["experiment"]["action"],sha(answers[b]["line"][0]))
            samples.setdefault(tag,(k+"/"+label,(jobs[a],jobs[b])))
    compare(set(run["changed"]),set(samples))
    selected = dict(samples.values())
    return exe,dict(version,record=digest(visits/REVIEW.name)),selected


def full(exe,out,jobs,answers):
    # Disable all advice, forecasts, prior visits and alpha sharing among
    # root moves. Independently score every option through the same ply.
    requests = {}
    for k,(a,b) in jobs.items():
        before,after = answers[k]
        if before["line"][0]==after["line"][0]: continue
        keys = ("id","position","ms","witness")
        q = {name:a[name] for name in keys}
        require(q["ms"]==-1 and q["witness"],"Different search conditions")
        requests[k] = dict(q,depth=after["depth"],work=-1,exact=True)
    require(requests,"No verified ties")
    results = {}
    for k,q in requests.items():
        r, = calculate(exe,[q],out,"work")
        a,b = answers[k]
        compare([q["depth"],"",a["value"],"none"],[r["depth"],r["stop"],r["value"],r["verification"]])
        rows = r["tables"][-1]
        require(all(t["bound"]=="exact" for t in rows),"Missing exact evaluation")
        require(Counter(primary(t["action"]) for t in rows)==
                Counter(primary(t["action"]) for t in a["root_rows"]),"Different root options")
        for selected in (a,b):
            require(any(t["action"]==selected["line"][0] and t["value"]==r["value"] for t in rows),
                    "Different value on an independent full search")
        results[k] = dict(depth=r["depth"],work=r["resolutions"],roots=len(rows),score=r["value"],
                          alternatives=sum(t["value"]==r["value"] for t in rows),
                          original=name(a["line"][0]),selected=name(b["line"][0]),table=sha(rows))
        print("Verified",k,results[k]["depth"],results[k]["selected"],r["resolutions"],flush=True)
    return results


def interrupts(exe,out,jobs,answers):
    tasks,expected = {},{}
    for k,(a,b) in jobs.items():
        x,y = answers[k]
        meta = y.get("variation")
        if not meta or not meta["changed"]: continue
        start = x["resolutions"]
        end = y["resolutions"]
        for mark,work in (("start",start),("last",end-1),("exact",end)):
            key = k,mark
            tasks[key] = dict(b,work=work)
            expected[key] = x,y
    cuts = calculate(exe,list(tasks.values()),out,"work")
    for (k,mark),t in zip(tasks,cuts):
        x,y = expected[k,mark]
        question = tasks[k,mark]
        compare(question["work"],t["resolutions"])
        if mark=="exact":
            compare(y,t)
            continue
        inspect(t,question["tried"])
        compare(["work","last_completed",x["value"],x["line"],x["iterations"],x["tables"]],
                [t["stop"],t["status"],t["value"],t["line"],t["iterations"],t["tables"]])
    return dict(n=len(tasks),inputs=sha(list(tasks.values())),answers=sha(cuts))


def check(godot,book,out,table=None,trial=None,visits=None):
    out.mkdir(exist_ok=True)
    if trial:
        exe,version,jobs = integrated(book,table,trial,visits,out)
    else:
        exe,version,jobs = standalone(book,out)
    flat = [q for p in jobs.values() for q in p]
    raw = calculate(exe,flat,out,"work")
    pairs = {k:(raw[2*i],raw[2*i+1]) for i,k in enumerate(jobs)}
    changed = {}
    for k,(x,y) in pairs.items():
        same(x,y,jobs[k][1]["tried"])
        if x["line"][0]!=y["line"][0]: changed[k] = y
    if not trial: compare("e3e2",name(pairs["original/"+PAWN][1]["line"][0]))
    print("Changes",len(changed),"on",len(jobs),"positions",flush=True)
    exact = full(exe,out,jobs,pairs)
    cuts = interrupts(exe,out,jobs,pairs)
    compare(3*len(changed),cuts["n"])
    p = {k:jobs[k][1] for k in changed}
    with TemporaryDirectory(dir=out) as tmp:
        lines = {k:(p[k]["position"],dict(line=r["line"],score=r["value"])) for k,r in changed.items()}
        _,info = play_lines(godot,Path(tmp)/"lines",lines,set(),control=not trial)
        # The independent standalone build uses the original response policy.
        if not trial: risks,coverage,_ = first(godot,Path(tmp),starts(p,changed))
        else:
            from dupre_advanced_replay import safety
            risks,coverage,_ = safety(godot,Path(tmp),starts(p,changed))
        for k,r in changed.items():
            risk = risks[key(p[k],r)]
            require(risk["safe"] and risk["hp"]>=0,"Avoidable king risk "+k)
    counts = dict(ordinary=sum(a["resolutions"] for a,b in pairs.values()),
                  repeated=sum(b["resolutions"] for a,b in pairs.values()),
                  limited=sum(b.get("variation",{}).get("limited",False) for a,b in pairs.values()),
                  checks=sum("variation" in b for a,b in pairs.values()),changes=len(changed),
                  roots=sum(v["roots"] for v in exact.values()),work=sum(v["work"] for v in exact.values()))
    report = dict(version=version,rules=digest(PLAN),patch=digest(PATCH),source=digest(VISITS),
                  method=digest(Path(__file__)),checks=digest(Path(__file__).with_name("dupre_advanced_ties.py")),
                  inputs=sha(flat),results=sha(raw),pairs=len(jobs),exact=exact,cuts=cuts,
                  replay=info,risks=risks,safety=coverage,counts=counts)
    save(out/(RECHECK if trial else ARCHIVE).name,report)
    print(counts,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("godot","book","out","table","trial","visits"):
        cli.add_argument("--"+field,type=Path,required=field in ("godot","book","out"))
    args = cli.parse_args()
    require(bool(args.trial)==bool(args.table)==bool(args.visits),"Incomplete combined study")
    check(**{k:v.resolve() if v else None for k,v in vars(args).items()})

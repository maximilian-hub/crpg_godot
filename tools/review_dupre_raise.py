"""Value each response pair from the first responder's perspective."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_native import compare
from check_dupre_raise import (REPORT, ROOT, examples, node_at, options, other, pick,
                               trace, walk, notation)
from dupre_combined import prove
from dupre_deeper_order import counters, run
from dupre_grants import extra, replay
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"review.json"
DEPTHS = (5,6,7)


def records(source):
    report = read(source/REPORT.name)
    for p,h in report["files"].items(): compare(h,digest(Path(p)))
    compare(report["inputs"],sha(examples()))
    trees = read(source/"trees.json")
    compare(report["tree"],sha(trees))
    return {k:trees[k] for k in ("record","record_flip")}


def tasks(trees,depth):
    queries,links = {},{}
    for k,t in trees.items():
        for path,n in walk(t):
            if "position" not in n: continue
            p = n["position"]
            require(not p["battle"]["over"],"Unexpected terminal branch")
            q = request("",p,depth)
            key = sha(q)
            require(key not in queries,"Duplicate settled root")
            queries[key] = dict(q,id=key)
            links[k,path] = key
    compare(84,len(queries))
    return queries,links


def verify(godot,out,qs,rs):
    lines,strategies,short = {},{},{}
    compare(list(qs),list(rs))
    for k,r in rs.items():
        p = qs[k]["position"]
        extra(r)
        counters(r)
        compare(["completed","",r["depth"],r["depth"]],
                [r["status"],r["stop"],r["attempted"],len(r["iterations"])])
        if r["depth"]!=qs[k]["depth"]:
            require(r["verification"] in ("won","retained_win","strategy_win","reply_win"),
                    "Unexpected shallow result")
        require(r["tables"] and len(r["tables"])==len(r["iterations"]),"Missing tables")
        compare(r["iterations"][-1]["line"],r["line"])
        compare(r["iterations"][-1]["score"],r["value"])
        if r["verification"]=="reply_win": short[k] = p,r
        strategies[k] = p,r
        for d,(it,table) in enumerate(zip(r["iterations"],r["tables"]),1):
            compare(d,it["depth"])
            exact = [row for row in table if row["bound"]=="exact"]
            require(exact and len(table)==len(r["root_rows"]),"Missing exact root")
            best = max(row["value"] for row in exact)
            require(it["score"]==best and any(row["action"]==it["line"][0] and row["value"]==best
                                               for row in exact),"No matching best action")
            lines[sha([k,d])] = p,it,False
    winners = prove(godot,out/"trees",strategies)
    return dict(lines=replay(godot,out,lines),short=certificates(godot,out,short,{}),
                strategies=len(winners),trees=sha(winners))


def scores(t,key,links,results,depth):
    c = t["state"]["choice"]["owner"]
    values = {}
    for i,n in enumerate(t["children"]):
        compare(other(c),n["state"]["choice"]["owner"])
        for j,child in enumerate(n["children"]):
            r = results[links[key,(i,j)]]
            # An early proved win stands. Never invent completion of an extra ply.
            it = r["iterations"][min(depth,len(r["iterations"]))-1]
            sign = 1 if child["position"]["current_turn"]==c else -1
            values[i,j] = sign*it["score"]
    return values


def summarize(t,values):
    paths = {label:pick(t,label) for label in ("ordinary","live")}
    floors = {}
    for i,n in enumerate(t["children"]):
        rows = [values[i,j] for j in range(len(options(n)))]
        lowest = min(rows)
        floors[notation(options(t)[i])] = dict(score=lowest,
                replies=[notation(square) for square,score in zip(options(n),rows) if score==lowest])
    best = max(v["score"] for v in floors.values())
    chosen = {label:dict(route=trace(t,path),value=values[path],
                         minimum=floors[notation(options(t)[path[0]])]["score"]) for label,path in paths.items()}
    matrix = {trace(t,p):v for p,v in values.items()}
    compare(len(matrix),len(values))
    return dict(choices=chosen,best=[k for k,v in floors.items() if v["score"]==best],
                score=best,defense=floors,scores=matrix)


def review(godot,book,source,out):
    out.mkdir(exist_ok=True)
    trees = records(source)
    engine,_,version = players(book)
    compare(read(source/REPORT.name)["source"],version["source"])
    # Independent full searches. Keep the six-ply results if a seven-ply
    # search diverges or fails. Verify all shallower scores and routes too.
    marks = {}
    earlier = {}
    for cap in (6,7):
        qs,links = tasks(trees,cap)
        results = dict(zip(qs,run(engine,list(qs.values()))))
        if earlier:
            for p,k in links.items():
                a,b = earlier[p],results[k]
                compare([(i["score"],i["line"]) for i in a["iterations"]],
                        [(i["score"],i["line"]) for i in b["iterations"][:a["depth"]]])
        earlier = {p:results[k] for p,k in links.items()}
        with TemporaryDirectory(dir=out) as temp:
            evidence = verify(godot,Path(temp),qs,results)
        grades = {k:{str(d):summarize(t,scores(t,k,links,results,d)) for d in DEPTHS if d<=cap}
                  for k,t in trees.items()}
        marks[str(cap)] = dict(questions=sha(qs),answers=sha(results),checks=evidence,
                               work=sum(r["resolutions"] for r in results.values()),
                               depth=Counter(str(r["depth"]) for r in results.values()),
                               verification=Counter(r["verification"] for r in results.values()))
        record = dict(phase="3d.3i.5c.1",placements=digest(source/REPORT.name),
                      grader=digest(Path(__file__)),marks=marks,grades=grades)
        save(out/("through"+str(cap)+".json"),record)
        for k,v in grades.items():
            item = v[str(cap)]
            print(cap,k,item["choices"],item["best"],item["score"],flush=True)
    save(out/ARCHIVE.name,record)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","source","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    review(*(getattr(args,k).resolve() for k in paths))

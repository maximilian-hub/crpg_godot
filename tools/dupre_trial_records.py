"""Independent checks for altered controllers on a published full-game schedule."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_book_play import inspect_book, question
from check_dupre_combined_clock import match
from check_dupre_native import compare
from check_dupre_pairs import FIELDS, inspect, report
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import extra, replay
from dupre_lab_play import replay as certificates
from dupre_match_safety import risks
from dupre_supplement import read,save,sha
from play_dupre_pairs import PACE, restore
from dupre_pace import TARGETS

TOOL = Path(__file__)


def unmodified(turns):
    return {t["id"]:question(t,TARGETS[PACE]) for t in turns}


def predictions(godot,engine,out,items,tasks,lines_check=replay,inspect_search=None):
    compare(list(items),list(tasks))
    queries = {}
    for k,(p,t,target) in items.items():
        if t["actual"]=="emergency": continue
        q = tasks[k]
        compare([t["public"],target],[q["position"],q["target"]])
        compare(q,queries.setdefault(q["id"],q))
    results = dict(zip(queries,run(engine,list(queries.values()))))
    compare(len(queries),len(results))
    short,trees,lines = {},{},{}
    for k,(p,t,target) in items.items():
        if t["actual"]=="emergency":
            match(p,t,target,dict(status="unsupported") if t["reason"]=="unsupported" else None,short)
            continue
        q = tasks[k]
        key = q["id"]
        expected = results[key]
        extra(t["forecast"])
        if t["forecast"]["stop"]=="book": inspect_book(p,t,q,expected)
        else: match(p,t,target,expected,short)
        if inspect_search: inspect_search(q,expected)
        trees[key] = t["public"],expected
        for it in expected["iterations"]:
            lines[sha([t["public"],it["score"],it["line"]])] = t["public"],it,False
    verified = prove(godot,out/"trees",trees)
    return dict(questions=len(queries),inputs=sha(queries),answers=sha(results),
                strategies=len(verified),trees=sha(verified),short=certificates(godot,out,short,{}),
                replay=lines_check(godot,out,lines))


def checked(godot,engine,out,played,header,seal,jobs,*,build=unmodified,lines=replay,inspect_search=None):
    """Cache each fully replayed game separately. Require unchanged sources at restart."""
    out.mkdir(exist_ok=True)
    data,marks,raw = {},{},{}
    for k,job in jobs.items():
        info,turns = restore(played,k,job)
        compare(seal["games"][k],info)
        title,rows,inputs = inspect(job,turns)
        qs = build(turns)
        leaf = out/(k+".json")
        if leaf.exists():
            d = read(leaf)
            compare([header,info,sha(qs)],[d["header"],d["info"],d["jobs"]])
            compare(len(rows),len(d["risks"]))
            for r,facts in zip(rows,d["risks"]): r["risks"] = facts
            marks[k] = d["evidence"]
            compare(d["rows"],sha(rows))
        else:
            with TemporaryDirectory(dir=out) as tmp:
                stage = Path(tmp)
                facts,actions = risks(godot,stage,inputs)
                compare(len(rows),len(facts))
                for (n,(_,t,_)),r in zip(inputs.items(),rows):
                    r["risks"] = facts[n]
                    compare(t["settled"]["battle"]["result"],facts[n]["winner"])
                review = predictions(godot,engine,stage,inputs,qs,lines,inspect_search)
                marks[k] = dict(moves=actions,forecasts=review)
            save(leaf,dict(header=header,info=info,evidence=marks[k],rows=sha(rows),
                           risks=[r["risks"] for r in rows],jobs=sha(qs)))
        data[k] = report(title,rows)
        raw[k] = rows
        print(k,title["plies"],title["winner"],title["repeated"],flush=True)
    return data,marks,raw


def summary(matches):
    result = dict(games=len(matches),primaries=sum(t["plies"] for t in matches.values()),
                  winners=dict(Counter(t["winner"] for t in matches.values())),
                  advice=dict(Counter(t["outcome"] for t in matches.values())))
    for field in ("repeated","placement"):
        cycles = [t[field] for t in matches.values() if t[field]]
        result[field] = dict(games=len(cycles),longest_total=sum(r["size"] for r in cycles),
                             through_end=sum(r["at_end"] for r in cycles))
    for field in ("danger","missed","late","error","reversed","proof"):
        result[field] = sum(len(t["samples"][field]) for t in matches.values())
    result["wait_us"] = sum(m[FIELDS.index("us")] for t in matches.values() for m in t["moves"])
    return result


def divergence(before,after):
    """First changed submission. Clocks and internal forecasts alone are not moves."""
    for n,(a,b) in enumerate(zip(before,after),1):
        compare(a["public"],b["public"],"before divergence")
        if a["played"]!=b["played"]:
            def view(r):
                t = r["forecast"]
                return dict(move=r["played"],actual=r["actual"],depth=t.get("depth"),value=t.get("value"),
                            stop=t.get("stop"),result=t.get("status"),work=t.get("resolutions"))
            return dict(turn=n,side=a["played"]["color"],prior=view(a),trial=view(b))
        compare(a["settled"],b["settled"],"matched submission")
    compare(len(before),len(after))
    return None

"""Measure repertoire coverage using the real game, opening logic and normal starts."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from build_dupre_combined import engines
from check_dupre_root_order import inspect
from dupre_deeper_order import run
from dupre_grants import extra, name, replay
from dupre_native_coverage import request
from run_dupre_wraith_targets import integers
from dupre_engine_cases import group, resource
from dupre_minotaur import KINDS
from dupre_supplement import digest, move, read, require, save, sha

ROOT = Path("tools/dupre_engine/repertoire")
PROBE = ROOT/"probe.gd"
POLICY = ROOT/"protocol.json"
BOOK = Path("assets/data/openings/dupre_openings_runtime.json")
COVER = ROOT/"cover.gd"
REPORT = ROOT/"direct.json"


def children(book,opening):
    result = {}
    for family in book["families"]:
        node = 0
        if opening:
            matches = [j for u,_,_,j in family["nodes"][0]["children"] if u==opening]
            if not matches: continue
            node, = matches
        data = family["nodes"][node]["children"]
        require(all(color==("b" if opening else "w") for _,_,color,_ in data),"Incorrect actor")
        result[family["id"]] = {u:kind for u,kind,_,_ in data}
        compare(len(data),len(result[family["id"]]))
    return result


def jobs(book):
    first = children(book,"")
    starts = sorted({e for t in first.values() for e in t})
    compare(48,len(first))
    for white in KINDS:
        for black in KINDS:
            classic = white==black=="classic"
            for opening in [""]+(starts if classic else ["d2d4","e2e4"]):
                yield dict(id=white+"."+black+"."+(opening or "start"),white=white,black=black,
                           opening=opening,seed=90210,sweep=classic)


def unique(r):
    actions = {}
    for options in r["moves"].values():
        for u,m in options.items():
            compare(u,move(m))
            compare(actions.setdefault(u,m),m)
    return actions


def proposals(rows,long):
    for r in rows:
        k = r["id"]
        options = unique(r)
        if r["forced"]:
            for m in long[k]:
                if name(m) not in options: options[name(m)] = m
        for u,a in sorted(options.items()):
            yield dict(id=k+"."+u,position=r["position"],candidate=a,deep=bool(r["forced"]))


def settle(godot,out,items):
    inputs = list(items)
    rows = []
    for j in range(0,len(inputs),128):
        results = group(godot,out/("cover"+str(j)),inputs[j:j+128],resource(COVER))
        rows.extend(integers(results))
    compare([x["id"] for x in inputs],[r["id"] for r in rows])
    compare(len(rows),len(set(x["id"] for x in inputs)))
    return rows


def query(p,depth,exact=False):
    t = request("",p,depth)
    if exact: t["exact"] = True
    return dict(t,id=sha(t))


def choose(godot,out,book):
    trials = list(jobs(book))
    rows = integers(group(godot,out/"players",trials,resource(PROBE)))
    compare(len(rows),len({sha(r["position"]) for r in rows}))
    for job,r in zip(trials,rows):
        expected = children(book,job["opening"])
        side = "black" if job["opening"] else "white"
        p = r["position"]
        compare([job["id"],True,side],[r["id"],r["compatible"],p["current_turn"]])
        compare([job["opening"]] if job["opening"] else [],[move(m) for m in r["history"]])
        for color in ("white","black"):
            king, = [t for t in p["pieces"] if t["color"]==color and t["type"].endswith("_king")]
            compare(job[color]+"_king",king["type"])
        actual = {k:{u:m["piece_type"] for u,m in choices.items()} for k,choices in r["moves"].items()}
        compare(expected,actual)
        compare(set(expected) if job["sweep"] else set(),{t["family"] for t in r["forced"]})
        compare(len(expected) if job["sweep"] else 0,len(r["forced"]))
        for t in [r["ordinary"],*r["forced"]]:
            family = t["family"]
            require(family in expected and t["seeded"]==r["ordinary"]["family"],"Unexpected family")
            require(not t["deviated"] and 0<=t["selection_us"]<=t["time_us"],"Unexpected recovery or clock")
            if t["action"]:
                compare(t["action"],r["moves"][family][move(t["action"])])
                require(not t["override"] and not t["left"],"Contradictory book decision")
            else: require(t["override"] or t["left"],"Unexplained refusal")
    return rows


def frequency(r):
    """When every legal recommendation fits in the diagnostic plan, the
    actual family filters give exact probabilities before the new screen."""
    probability = Counter()
    picked = Counter()
    distinct = {}
    n = len(r["forced"])
    for t in r["forced"]:
        choices = r["moves"][t["family"]]
        require(t["action"] and len(choices)<=12,"Unknown accepted actions")
        accepted = [move(a["action"]) for a in t["accepted"]]
        require(accepted and set(accepted)<=set(choices),"Unrecognized recommendation")
        compare(len(accepted),len(set(accepted)))
        require(move(t["action"]) in accepted,"Book selected outside its own list")
        distinct[t["family"]] = accepted
        picked[move(t["action"])] += 1
        for m in accepted: probability[m] += 1/(n*len(accepted))
    require(abs(sum(probability.values())-1)<1e-9,"Incomplete probabilities")
    return dict(families=n,direct=sum(len(s) for s in r["moves"].values()),
                passed=distinct,seeded=dict(picked),chance={m:round(p,7) for m,p in probability.items()})


def compare_roots(regular,exact,cap):
    for r in (regular,exact):
        compare(["completed","",cap,"none"],[r["status"],r["stop"],r["depth"],r["verification"]])
        compare(cap,len(r["tables"]))
        compare(cap,len(r["iterations"]))
        extra(r)
    for a,b,it,control in zip(regular["tables"],exact["tables"],regular["iterations"],exact["iterations"]):
        inspect(a,it)
        scores = {sha(t["action"]):t["value"] for t in b}
        require(all(t["bound"]=="exact" for t in b),"Unresolved root")
        compare(len(b),len(scores))
        compare(len(a),len(b))
        compare(set(scores),{sha(t["action"]) for t in a})
        compare(max(scores.values()),control["score"])
        compare(control["score"],it["score"])
        for t in a:
            v = scores[sha(t["action"])]
            if t["bound"]=="exact": compare(v,t["value"])
            else: require(v<=t["value"],"Broken upper bound")
    return sum(map(len,exact["tables"]))


def book_scores(book,regular,exact):
    scores = {name(t["action"]):t for t in exact["root_rows"] if not t["action"]["kind"]}
    bounds = {name(t["action"]):t for t in regular["root_rows"] if not t["action"]["kind"]}
    gaps,limits = {},{}
    for u,m in book.items():
        t,b = scores[u],bounds[u]
        compare(t["action"],{k:m[k] for k in t["action"]})
        compare(t["action"],b["action"])
        gaps[u] = int(exact["value"]-t["value"])
        if b["bound"]!="exact": limits[u] = int(regular["value"]-b["value"])
    return dict(gaps=gaps,bounds=limits,leader=name(regular["line"][0]),score=int(regular["value"]),
                work=[regular["resolutions"],exact["resolutions"]])


def record(lines,task,result):
    require(result["status"]=="completed" and not result["stop"] and result["depth"]==task["depth"]
            and result["verification"]=="none","Partial or terminal opening needs separate audit")
    extra(result)
    p = task["position"]
    for it in result["iterations"]: lines[sha([p,it["score"],it["line"]])] = p,it,False
    return dict(move=name(result["line"][0]),score=int(result["value"]),line=[name(a) for a in result["line"]])


def grades(engine,rows,lines):
    inputs = []
    for r in rows:
        for cap in (4,5):
            for exact in (False,True): inputs.append(query(r["position"],cap,exact))
        if r["forced"]:
            for cap in (6,7): inputs.append(query(r["position"],cap))
    results = run(engine,inputs)
    compare(len(inputs),len(results))
    views = {q["id"]:record(lines,q,t) for q,t in zip(inputs,results)}
    by_id = {q["id"]:t for q,t in zip(inputs,results)}
    count,panels,leaders = 0,{},{}
    for r in rows:
        k = r["id"]
        p = r["position"]
        panel = dict(board=sha(p),ordinary=move(r["ordinary"]["action"]) if r["ordinary"]["action"] else None,
                     why=r["ordinary"]["why"],family=r["ordinary"]["family"],caps={})
        for cap in (4,5):
            pair = [by_id[query(p,cap,exact)["id"]] for exact in (False,True)]
            count += compare_roots(*pair,cap)
            panel["caps"][str(cap)] = book_scores(unique(r),*pair)
        if r["forced"]:
            panel["original"] = frequency(r)
            panel["upper"] = {str(d):views[query(p,d)["id"]] for d in (6,7)}
            leaders[k] = [by_id[query(p,d)["id"]]["line"][0] for d in (4,5,6,7)]
        panels[k] = panel
    return panels,leaders,dict(queries=len(inputs),paired_roots=count,inputs=sha(inputs),answers=sha(results))


def opposing(engine,outcomes,panels,lines):
    classic = [r for r in outcomes if "position" in r]
    questions = [query(r["position"],d) for r in classic for d in (5,6)]
    results = run(engine,questions)
    compare(len(questions),len(results))
    forecasts = {t["id"]:record(lines,t,r) for t,r in zip(questions,results)}
    for row in classic:
        k,u = row["id"].rsplit(".",1)
        r = panels[k]
        answers = {}
        for d in (5,6):
            t = forecasts[query(row["position"],d)["id"]]
            upper = r["upper"][str(d+1)]
            gap = upper["score"]+t["score"]
            require(gap>=0,"Fresh response above global maximum")
            if u==upper["move"]: compare(0,gap)
            answers[str(d+1)] = dict(t,gap=gap)
        r.setdefault("opposition",{})[u] = answers
    return dict(positions=len(classic),queries=len(questions),answers=sha(results),inputs=sha(questions))


def summarize(panels,outcomes):
    counts = {}
    for d in ("4","5"):
        gaps,uncertain,misleading = Counter(),0,0
        for r in panels.values():
            t = r["caps"][d]
            gaps.update(t["gaps"].values())
            uncertain += len(t["bounds"])
            misleading += sum(not v and t["gaps"][m]>0 for m,v in t["bounds"].items())
        counts[d] = dict(direct=sum(gaps.values()),gaps=dict(gaps),upper=uncertain,false_ties=misleading)
    for d in ("6","7"):
        gaps = Counter(t["opposition"][u][d]["gap"] for t in panels.values() if "original" in t
                       for u in t["original"]["chance"])
        counts[d] = dict(direct=sum(gaps.values()),gaps=dict(gaps))
    chosen = Counter(r["why"] if r["why"] else "book" for r in panels.values())
    unsafe = {r["id"]:r["unsafe"] for r in outcomes if r["unsafe"]}
    return dict(original=dict(chosen),comparison=counts,all_candidates=len(outcomes),risks=unsafe,
                opposing=sum(r["count"] for r in outcomes),outcomes=sum(r["leaves"] for r in outcomes),
                material=dict(Counter(r["worst"]["material"] for r in outcomes)))


def evaluate(godot,folder,out):
    out.mkdir()
    _,engine,_ = engines(folder)
    book = read(BOOK)
    rows = choose(godot,out,book)
    saved = {r["id"]:{k:r["ordinary"][k] for k in ("selection_us","time_us")} for r in rows}
    lines = {}
    panels,leaders,checks = grades(engine,rows,lines)
    proposals_to_check = list(proposals(rows,leaders))
    outcomes = settle(godot,out,proposals_to_check)
    opposition = opposing(engine,outcomes,panels,lines)
    results = replay(godot,out,lines)
    return dict(scripts={p.as_posix():digest(p) for p in (Path("tools/dupre_repertoire.py"),COVER,PROBE,POLICY,BOOK)},
                build=read(folder/"builds.json"),starting=sha(rows),coverage=sha(outcomes),
                checks=checks,opposition=opposition,replay=results,summary=summarize(panels,outcomes),
                panels=panels,clock=saved)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","folder","out"): parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    data = evaluate(args.godot.resolve(),args.folder.resolve(),args.out.resolve())
    save(args.out/REPORT.name,data)
    print(data["summary"],data["replay"])

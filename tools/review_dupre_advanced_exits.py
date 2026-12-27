"""Independently score ways out of a closing repetition. Never resume or rescore a game."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
from check_dupre_advanced import ARCHIVE
from check_dupre_native import compare
from check_dupre_pairs import comparable
from dupre_advanced_arena import ROOT,batch
from dupre_advanced_live import clean
from dupre_advanced_replay import advance,play_lines,safety
from dupre_grants import name,primary
from dupre_loops import frequency
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
from review_dupre_advanced_unfinished import closing_loop,SERIES
from run_dupre_wraith_targets import integers

PLAN = ROOT/"exits.json"


def state(p):
    return comparable(clean(p))


def exclusion(t):
    f = t["forecast"]
    if t["actual"]!="worker" or t["reason"]: return "delivery"
    if f["stop"]=="book": return "book"
    if f["verification"]!="none": return f["verification"]
    if f["status"]!="completed" or f["stop"] not in ("target",""): return "incomplete"
    return ""


def visits(root,series):
    played = root/("play-"+series)
    log = read(played/"complete.json")
    source = root/("grade-"+series)/(series+"-checked.json")
    grade = read(source)
    compare([series,sha(log),read(played/"arena.json")],[grade["series"],grade["inputs"],grade["arena"]])
    compare(set(log["marks"]),set(grade["results"]["games"]))
    counts,loops,selected = defaultdict(Counter),{},{}
    for tag,g in grade["results"]["games"].items():
        if g["winner"]!="unfinished": continue
        jobs = read(played/tag/"in.json")
        mark,(item,) = batch(played,tag,jobs)
        compare(log["marks"][tag],mark)
        turns = item["turns"]
        compare([g["length"],g["signal"]],[len(turns),sha([t["played"] for t in turns])])
        history = [jobs[0]["position"]]+[t["settled"] for t in turns]
        cycle = closing_loop(list(map(comparable,history)))
        if not cycle: continue
        panel = tag.split(".")[1] if series=="regular" else g["pace"]
        start = cycle["start"]-1
        observed = set(map(state,history[start:]))
        loops[tag] = dict(panel=panel,cycle=cycle,states=sorted(observed))
        c = counts[panel]
        c["cycles"] += 1
        for i in range(start+cycle["period"],len(turns)):
            t = turns[i]
            if t["engine"]!="advanced": continue
            c["visits"] += 1
            reason = exclusion(t)
            if reason:
                c["exclude."+reason] += 1
                continue
            p,f = t["public"],t["forecast"]
            compare(clean(history[i]),clean(p))
            code = sha([tag,state(p),f["depth"]])
            if code in selected:
                c["repeat"] += 1
                selected[code][-1].append(i+1)
                continue
            c["positions"] += 1
            selected[code] = (tag,t,observed,[i+1])
    return digest(source),counts,loops,selected


def verify(f,r):
    """Use exact primary values even when several choices share a destination."""
    d = f["depth"]
    compare([d,d,"none","",d],[r["depth"],r["attempted"],r["verification"],r["stop"],len(r["tables"])])
    compare([t["score"] for t in f["iterations"]],[t["score"] for t in r["iterations"]])
    roots = r["tables"][-1]
    require(Counter(primary(t["action"]) for t in f["root_rows"])==
            Counter(primary(t["action"]) for t in roots),"Different legal routes")
    values = {}
    for row in roots:
        compare("exact",row["bound"])
        compare(row["value"],values.setdefault(primary(row["action"]),row["value"]))
    for row in f["root_rows"]:
        v = values[primary(row["action"])]
        require((row["bound"]=="exact" and v==row["value"]) or
                (row["bound"]=="upper" and v<=row["value"]),"Inconsistent root bound")
    best = max(values.values())
    compare([best,best],[f["value"],r["value"]])
    for move in (f["line"][0],f["iterations"][-1]["line"][0]):
        require(any(t["action"]==move and t["value"]==best for t in roots),"Unconfirmed best choice")
    return roots


def assess(options,uses):
    """Separate a possible departure, a safe departure and an eligible preference."""
    novel = [o for o in options if o["outside"]]
    protected = [o for o in novel if not o["prompts"] and not o["over"] and
                 o["risk"]["safe"] and o["risk"]["hp"]>=0]
    best = min((o["cost"] for o in protected),default=None)
    tied = [o for o in protected if o["cost"]==0]
    return dict(outside=len(novel),tied=sum(o["cost"]==0 for o in novel),
                protected=len(protected),gap=best,exits=len(tied),
                less_used=sum(o["seen"]<uses for o in tied),
                example=next((o["move"] for o in protected if o["cost"]==best),""))


def evaluate(t,prior,rows,links,facts,children):
    f = t["forecast"]
    tried = t["details"]["tried"]
    original = f["iterations"][-1]["line"][0]
    uses = frequency(tried,original)
    choices = {}
    for row in rows:
        a = row["action"]
        k = sha([t["public"],a])
        item = dict(move=name(a),outside=state(children[k]) not in prior,
                    prompts=links[k],over=children[k]["battle"]["over"],risk=facts[k],
                    cost=f["value"]-row["value"],seen=frequency(tried,a))
        compare(item,choices.setdefault(sha(primary(a)),item))
    options = list(choices.values())
    return dict(depth=f["depth"],score=f["value"],prior=name(original),submitted=name(f["line"][0]),
                uses=uses,history=len(tried),variation=f.get("variation",{}),
                options=options,**assess(options,uses))


def review(godot,root,build,out,series):
    out.mkdir(exist_ok=True)
    cache = out/"cache"
    cache.mkdir(exist_ok=True)
    header = read(ARCHIVE)["header"]
    exe = build/"engine/checks"
    compare([header["binary"],header["algorithm"]],[digest(exe),read(build/"expected.json")["source"]])
    source,counts,loops,selected = visits(root,series)
    roots,checks,lines,questions = {},{},{},{}
    for code,(_,t,_,_) in selected.items():
        p,f = t["public"],t["forecast"]
        q = dict(request(code,p,depth=f["depth"]),exact=True)
        r = integers(answer(exe,header["binary"],q,cache))
        roots[code] = verify(f,r)
        checks[code] = dict(request=sha(q),answer=sha(r),work=r["resolutions"])
        for entry in r["iterations"]:
            lines.setdefault(sha([p,entry["line"],entry["score"]]),(p,entry))
        for entry in roots[code]:
            a = entry["action"]
            k = sha([p,a])
            questions[k] = dict(id=k,position=p,moves=[a],cost=50)
        print(series,len(roots),"/",len(selected),t["id"],len(roots[code]),"roots",flush=True)
    results,evidence = {},{}
    if questions:
        with TemporaryDirectory(dir=out) as tmp:
            path = Path(tmp)
            _,evidence["lines"] = play_lines(godot,path/"lines",lines,set())
            facts,evidence["safety"],children = safety(godot,path,questions)
            replay = advance(godot,path/"all",list(questions.values()))
            links = {}
            for r in replay:
                compare(children[r["id"]],r["position"])
                links[r["id"]] = len(r["turns"][0]["answers"])
            evidence["primary"] = sha(replay)
        for k,(tag,t,prior,visits_at) in selected.items():
            item = evaluate(t,prior,roots[k],links,facts,children)
            results[k] = dict(game=tag,actions=visits_at,**checks[k],**item)
            c = counts[loops[tag]["panel"]]
            c["roots"] += len(item["options"])
            c["ties"] += bool(item["tied"])
            c["protected"] += bool(item["exits"])
            c["less_used"] += bool(item["less_used"])
            c["limited_with_exit"] += bool(item["less_used"] and item["depth"]>=7 and
                                            item["variation"].get("limited"))
    for c in counts.values():
        compare(c["visits"],c["repeat"]+c["positions"]+sum(v for k,v in c.items() if k.startswith("exclude.")))
    save(out/("exits-"+series+".json"),dict(series=series,source=source,method=digest(Path(__file__)),
         plan=digest(PLAN),header=header,summary=counts,games=loops,positions=results,replay=evidence))
    print(series,dict(counts),flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","build","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--series",choices=SERIES,nargs="+",required=True)
    args = cli.parse_args()
    for s in args.series: review(args.godot.resolve(),args.root.resolve(),args.build.resolve(),args.out.resolve(),s)

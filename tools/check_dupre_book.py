"""Compare conditional book stops with full root searches and the pure rules."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from build_dupre_combined import engines
from check_dupre_native import compare
from check_dupre_root_order import inspect, primary
from dupre_book_defenses import TRIAL
from dupre_deeper_order import run
from dupre_grants import extra, name, replay
from dupre_native_coverage import request
from dupre_repertoire import REPORT, ROOT, query, unique
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"screen-results.json"


def hint(action):
    return dict(action={k:action[k] for k in ("color","piece_id","kind","from","target","path")})


def proposal(p,m,depth=6):
    r = dict(request("",p,depth),opening=hint(m))
    return dict(r,id=sha(r))


def direct(rows):
    for row in rows:
        for u,m in sorted(unique(row).items()):
            yield row["id"],u,proposal(row["position"],m)


def decision(gaps):
    for d in (5,6):
        if gaps[d]==0 and gaps[d-1]<=10: return d
    return 0


def compare_iteration(rows,truth,it):
    optimum = max(r["value"] for r in truth)
    compare(optimum,it["score"])
    require(all(t["bound"]=="exact" for t in truth),"Missing full window")
    actual = inspect(rows,it)
    require(Counter(primary(t["action"]) for t in truth)==actual,"Lost legal action")
    exact = {}
    for t in truth:
        key = primary(t["action"])
        compare(exact.setdefault(key,t["value"]),t["value"])
    for t in rows:
        v = exact[primary(t["action"])]
        if t["bound"]=="exact": compare(v,t["value"])
        else: require(v<=t["value"],"Broken upper bound")


def trial(p,reference,u,result,lines):
    compare(["completed","none"],[result["status"],result["verification"]])
    extra(result)
    n = result["depth"]
    compare([n]*3,[len(result["iterations"]),len(result["tables"]),result["attempted"]])
    gaps = {}
    for d,(rows,it) in enumerate(zip(result["tables"],result["iterations"]),1):
        compare_iteration(rows,reference["tables"][d-1],it)
        if d>=4:
            compare([u,"exact"],[name(rows[0]["action"]),rows[0]["bound"]])
            gaps[d] = int(it["score"]-rows[0]["value"])
        lines[sha([p,it["score"],it["line"]])] = p,it,False
    for d in (4,5,6):
        t, = [t for t in reference["tables"][d-1] if name(t["action"])==u]
        gap = int(reference["iterations"][d-1]["score"]-t["value"])
        compare(gaps.setdefault(d,gap),gap)
    accepted = decision(gaps)
    compare([accepted or 6,"book" if accepted else ""],[n,result["stop"]])
    compare([result["value"],result["line"]],[it["score"],it["line"]])
    if accepted: compare(u,name(result["line"][0]))
    return dict(hit=accepted,gaps=[gaps[d] for d in (4,5,6)],chosen=name(result["line"][0]),
                work=result["resolutions"])


def compare_strategies(panels,scores):
    options = {}
    for mode in ("four","five","screen","all"):
        count,penalty,dist = 0,Counter(),{}
        for k,group in scores.items():
            p = panels[k]
            available = []
            best = max(t["challenge"] for t in group.values())
            for u,t in group.items():
                if not t["book"]: continue
                gap = p["opposition"][u]["6"]["gap"]
                if mode=="screen" and not decision({4:t["four"],5:t["five"],6:gap}): continue
                if mode in ("four","five") and t[mode]: continue
                count += 1
                penalty[best-t["challenge"]] += 1
                available.append(u)
            probability = round(sum(p["original"]["chance"][u] for u in available),5)
            dist[k] = dict(moves=available,chance=probability)
        options[mode] = dict(accepted=count,challenge=dict(penalty),remaining=dist)
    return options


def direct_tests(godot,reference,engine,folder,out):
    q = read(REPORT)
    compare(digest(REPORT),read(TRIAL)["report"])
    rows = integers(read(folder/"players/grade.out"))
    compare(q["starting"],sha(rows))
    stamps,observed,counters = {},{},Counter()
    cases = {}
    lines = {}
    for r in rows:
        k,p = r["id"],r["position"]
        panel = q["panels"][k]
        compare(panel["board"],sha(p))
        t, = run(reference,[query(p,6,True)])
        compare(["completed",6,""],[t["status"],t["depth"],t["stop"]])
        candidates = list(direct([r]))
        tests = [item[2] for item in candidates]
        answers = run(engine,tests)
        compare(len(tests),len(answers))
        stamps[k] = sha([t,tests,answers])
        for it in t["iterations"]: lines[sha([p,it["score"],it["line"]])] = p,it,False
        views = {}
        for (_,u,test),v in zip(candidates,answers):
            checked = trial(p,t,u,v,lines)
            for i in (4,5): compare(panel["caps"][str(i)]["gaps"][u],checked["gaps"][i-4])
            if "opposition" in panel: compare(panel["opposition"][u]["6"]["gap"],checked["gaps"][2])
            counters["rows"] += sum(map(len,v["tables"]))
            counters["searches"] += 1
            counters["stop"+str(checked["hit"])] += 1
            views[u] = checked
        cases[k] = views
        label = "override" if panel["why"] else str(views[panel["ordinary"]]["hit"])
        observed[k] = label
    # Verify every distinct principal variation, without reusing the evaluator of the worker.
    print("Accepted",counters,"replaying",len(lines),flush=True)
    replayed = replay(godot,out,lines)
    return dict(stamp=sha(stamps),cases=cases,summary=dict(counters),original=dict(Counter(observed.values())),
                replay=replayed,variants=compare_strategies(q["panels"],read(TRIAL)["scores"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","combined","book","direct","out"):
        parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    _,reference,_ = engines(args.combined.resolve())
    engine,_,version = players(args.book.resolve())
    compare(read(REPORT)["build"],read(args.combined/"builds.json"))
    compare(read(REPORT)["build"]["source"],version["parent"])
    out = args.out.resolve()
    out.mkdir()
    result = direct_tests(args.godot.resolve(),reference,engine,args.direct.resolve(),out)
    result.update(build=version,trial=digest(TRIAL),tool=digest(Path(__file__)))
    save(out/ARCHIVE.name,result)
    print(result["summary"],result["original"],result["replay"])

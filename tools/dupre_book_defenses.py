"""Play different defenses on the complete Classic opening panel."""
import argparse
from pathlib import Path

from build_dupre_combined import engines
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_grants import advance, name, replay
from dupre_repertoire import REPORT, ROOT, query, record
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

TRIAL = ROOT/"defenses.json"


def data(folder):
    q = read(REPORT)
    rows = []
    for k in sorted(folder.glob("cover*"),key=lambda p:int(p.name[5:])):
        rows.extend(integers(read(k/"grade.out")))
    compare(q["coverage"],sha(rows))
    return q,[r for r in rows if "position" in r]


def variations(engine,rows,lines,panels=None):
    queries = [query(t["position"],d) for t in rows for d in (5,6,7)]
    forecasts = run(engine,queries)
    compare(len(queries),len(forecasts))
    pairs = {t["id"]:(t,r) for t,r in zip(queries,forecasts)}
    paths,observations = {},{}
    for row in rows:
        k,u = row["id"].rsplit(".",1)
        replies = {}
        for d in (5,6,7):
            p = row["position"]
            task,r = pairs[query(p,d)["id"]]
            view = record(lines,task,r)
            if d<7 and panels:
                t = panels[k]["opposition"][u][str(d+1)]
                compare(view,{field:t[field] for field in view})
            m = r["line"][0]
            label = name(m)
            code = sha([row["id"],m])
            paths[code] = dict(id=code,position=p,moves=[m],cost=50)
            group = replies.setdefault(label,dict(code=code,seen={}))
            compare(code,group["code"])
            group["seen"][str(d)] = view
        observations[row["id"]] = replies
    return paths,observations


def renew(godot,out,engine,paths,lines):
    rows = advance(godot,out,list(paths.values()))
    queries = [query(t["position"],d) for t in rows for d in (6,7)]
    forecasts = run(engine,queries)
    compare(len(queries),len(forecasts))
    views = {t["id"]:record(lines,t,r) for t,r in zip(queries,forecasts)}
    results = {}
    for row in rows:
        sample = paths[row["id"]]
        p = row["position"]
        require(p["current_turn"]!=sample["position"]["current_turn"],"Unexpected retained move")
        results[row["id"]] = {str(d):views[query(p,d)["id"]] for d in (6,7)}
    return results


def compare_defense(rows,panels,observations,renewed):
    scores = {}
    for row in rows:
        label = row["id"]
        k,u = label.rsplit(".",1)
        replies = observations[label]
        forecast = {}
        for reply,x in replies.items():
            x["fresh"] = renewed[x["code"]]
            for d,t in x["seen"].items():
                compare(reply,t["move"])
                forecast[d] = -t["score"]
                if d=="7":
                    # Identical remaining horizon for the new search.
                    compare(-t["score"],x["fresh"]["6"]["score"])
        compare(set(forecast),{"5","6","7"})
        # The response chosen at any of these three horizons can be used.
        renewed_floor = {d:min(t["fresh"][d]["score"] for t in replies.values()) for d in ("6","7")}
        compare(forecast["7"],renewed_floor["6"])
        p = panels[k]
        s = scores.setdefault(k,{})
        s[u] = dict(book=u in p["original"]["chance"],four=p["caps"]["4"]["gaps"].get(u),
                    five=p["caps"]["5"]["gaps"].get(u),six=forecast["5"],seven=forecast["6"],
                    eight=forecast["7"],challenge=renewed_floor["7"],responses=len(replies))
    return scores


def survey(godot,folder,direct,out):
    out.mkdir()
    q,rows = data(direct)
    _,engine,_ = engines(folder)
    compare(q["build"],read(folder/"builds.json"))
    lines = {}
    paths,obs = variations(engine,rows,lines,q["panels"])
    renewed = renew(godot,out,engine,paths,lines)
    scores = compare_defense(rows,q["panels"],obs,renewed)
    check = out/"checked"
    check.mkdir()
    tests = replay(godot,check,lines)
    return dict(report=digest(REPORT),script=digest(Path(__file__)),paths=sha(paths),replay=tests,
                actions=len(rows),replies=len(paths),scores=scores,observations=obs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","folder","direct","out"): parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    result = survey(args.godot.resolve(),args.folder.resolve(),args.direct.resolve(),args.out.resolve())
    save(args.out/TRIAL.name,result)
    print(result["actions"],result["replies"],result["replay"])

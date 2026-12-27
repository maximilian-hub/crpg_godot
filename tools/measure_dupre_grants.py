"""Check the cost and behavior of grant search on the earlier offline panels."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_deeper_order import long_jobs, run, trial
from dupre_grants import engines, extra, name, replay
from dupre_native_coverage import request
from dupre_pace import TARGETS
from dupre_root_order import CONTROL, ROOT as PRIOR, load, positions
from dupre_supplement import digest, read, require, save, sha


def quarterly(p):
    return any(u["type"]=="quarterly_initiative_king" for u in p["pieces"])


def ordinary(r):
    # A Plan has room for a grant, so allocation can change across
    # the two builds even when the traversal and table contents match.
    if "memo" not in r: return r
    return dict(r,memo=dict(r["memo"],bytes=0))


def record(r):
    move = r["line"][0]
    return dict(move=name(move),work=r["resolutions"],depth=r["depth"],stop=r["stop"],
                value=int(r["value"]) if r["value"] is not None else None,status=r["status"],
                verification=r["verification"],line=[name(m) for m in r["line"]],
                policy=sum(n for k,n in r["assumptions"]["choices"].items() if "grant" in k),
                branches=r.get("grant_work",{}))


def check(godot,out,folder,baseline,corner,public,sweep):
    out.mkdir()
    engine,guard = engines(folder)
    panels,_ = positions(baseline,corner,public)
    data = read(sweep/"index.json")
    compare(read(PRIOR/"screen.json")["index"],data)
    comparisons,lines,same = {},{},{}
    for key in ("five","public",*TARGETS):
        positions_by_id = panels[key]
        compare(data["cases"][key],sha(positions_by_id))
        prior = load(sweep,key,CONTROL)
        if key in ("five","public"):
            actual = trial(engine/"checks",positions_by_id)
            if key=="five": compare(actual,trial(guard/"checks",positions_by_id))
        else:
            jobs = [dict(t,target=TARGETS[key]) for t in long_jobs(panels["five"]) if quarterly(t["position"])]
            actual = dict(zip((t["id"] for t in jobs),run(engine,jobs)))
        save(out/(key+".json"),actual)
        rows,other,absent = {},[],[]
        for k,b in actual.items():
            a = prior[k]
            p = positions_by_id[k]
            if not quarterly(p):
                compare(ordinary(a),ordinary(b),k)
                other.append(k)
                continue
            if a["status"]=="unsupported" or b["status"]=="unsupported":
                compare(a,b,k)
                absent.append(k)
                continue
            extra(b)
            require(b["status"]=="completed" or b["stop"]=="work","Unexpected status")
            rows[k] = [record(a),record(b)]
            for old,r in ((True,a),(False,b)):
                for it in r["iterations"]:
                    tag = sha([p,it["line"],it["score"],old])
                    lines[tag] = p,it,old
        comparisons[key] = dict(inputs=len(actual),candidate=sha(actual),same=len(other),absent=absent,rows=rows,
                 costs=[sum(pair[i]["work"] for pair in rows.values()) for i in (0,1)])
        print(key,len(rows),comparisons[key]["costs"],[k for k,(a,b) in rows.items() if b["depth"]<a["depth"]],
              flush=True)
    result = dict(script=digest(Path(__file__)),base=digest(PRIOR/"screen.json"),
                  builds=read(folder/"branch.json"),samples=comparisons,replay=replay(godot,out,lines))
    save(out/"costs.json",result)
    print(result["replay"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","out","folder","baseline","corner","public","sweep")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

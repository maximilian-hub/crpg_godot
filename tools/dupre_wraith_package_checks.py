"""Qualify actual package decisions independently of launcher and signature checks."""
from check_dupre_native import compare
from dupre_supplement import digest, read, require, sha
from dupre_wraith_display import ENDING, LABELS, cases, options
from dupre_wraith_package import LIB, TRIAL
from run_dupre_wraith_display import compare_move, controls, game, stats
from run_dupre_wraith_horizon import replay
from run_dupre_wraith_readiness import actual_moves, describe, integers, player


def trace(folder):
    groups = {"decision":[],"other":[]}
    data = integers(read(folder/"results.json"))
    runs = [r for r in integers(read(folder/"trace.json")) if r["id"] in ENDING]
    compare(list(ENDING),[r["id"] for r in runs])
    for run in runs:
        compare(0,run["offset"])
        compare(["thinking","returned","commit","settled"]*5,[e[0] for e in run["events"]])
        times = [e[1] for e in run["events"]]
        compare(sorted(times),times)
        windows = list(zip(times[::4],times[2::4]))
        run["durations_us"] = [b-a for a,b in windows]
        elapsed = 0
        run["slow"] = []
        for gap in data["frames"][run["id"]]:
            inside = any(a<elapsed+gap and b>=elapsed for a,b in windows)
            key = "decision" if inside else "other"
            groups[key].append(gap)
            if gap>50000: run["slow"].append([elapsed,gap,key])
            elapsed += gap
        require(elapsed>=times[-3],"Last submission outside frame sample")
    return dict(runs=runs,intervals={k:stats(v) for k,v in groups.items()})


def decisions(folder,render,release,manifest,fixtures,faults,moves,lines):
    prior = read(TRIAL)["rendered"]["seven"]["decisions"]
    data = game(folder,render)
    keys = options("seven")
    compare({k:fixtures[k] for k in keys},read(folder/"cases.json"))
    compare(dict(order=keys,turns={k:5 for k in ENDING},faults={k:faults[k] for k in keys if k in faults},
                 images=list(LABELS)),read(folder/"options.json"))
    rows = data["results"]
    compare([(k,i) for k in keys for i in range(5 if k in ENDING else 1)],[(r["id"],r["index"]) for r in rows])
    results,groups = {},{}
    for i,r in enumerate(rows):
        k,n = r["id"],r["index"]
        tag = k+"/"+str(n)
        r["source"] = rows[i-1]["settled"] if n else fixtures[k]
        saved = r["source"]
        if k=="impact.insertion":
            saved = dict(saved,autonomous_entities=sorted(saved["autonomous_entities"],key=lambda e:e["id"]))
        compare(saved,r["position"],tag)
        r["fault"] = faults.get(k,"")
        player(r,release,manifest["files"][LIB])
        compare(manifest["rules"],r["info"]["rules"])
        row = describe(r)
        before = prior[tag]
        if before["player"]=="regular":
            compare(["regular",before["label"],before["source"]],[row["player"],r["status"],row["source"]])
            group = "regular"
        else:
            compare_move(row,before,True)
            compare(r["text"],r["status"][1])
            for it in r["forecast"].get("iterations",[]):
                key = sha([r["public"],it["line"],it["score"]])
                lines[key] = (key,r["public"],it,50)
            group = "fallback" if row["fallback"] else "search"
        gaps = data["frames"][tag]
        stop = r["count"]
        require(0<stop<=len(gaps) and r["return_us"]>=0,"Missing commit frame")
        groups.setdefault(group,[]).extend(gaps[:stop])
        groups.setdefault("settlement",[]).extend(gaps[stop:])
        row.update(label=r["status"],frames=stats(gaps[:stop]),return_us=r["return_us"],
                   late_us=max(0,r["commit_us"]-7000000))
        results[tag] = row
        moves.append(r)
    images = {k:digest(folder/(k+".png")) for k in LABELS} if render else {}
    return dict(resolution=data["resolution"],decisions=results,images=images,idle=stats(data["frames"]["idle"]),
                intervals={k:stats(v) for k,v in groups.items() if v},raw=sha(data))


def grade(godot,folder,worker,wins,release,manifest,render):
    fixtures,faults = cases(worker,wins)
    moves,lines = [],{}
    panel = decisions(folder/"seven",render,release,manifest,fixtures,faults,moves,lines)
    handover = controls(folder/"controls",release,fixtures,render,moves)
    compare(panel["resolution"],handover["resolution"])
    compare(read(TRIAL)["rendered"]["takeover"]["controls"],handover["controls"])
    for r in moves:
        if r["info"]:
            compare([release,manifest["rules"],manifest["files"][LIB]],
                    [r["info"][key] for key in ("release","rules","build")])
    actual_moves(godot,folder/"moves",moves)
    proof = dict(primaries=len(moves),answers=sum(len(r["choices"]) for r in moves),
                 moves=sha([r["played"] for r in moves]),**replay(godot,folder,lines.values()))
    return dict(panel=panel,takeover=handover,automatic=trace(folder/"controls"),
                launch=read(folder/"launch.json"),replay=proof)

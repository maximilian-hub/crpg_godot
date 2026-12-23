"""Build a separate Arakne player. Verify public inputs, rules, search and forecasts before timing."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess

from check_dupre_native import ROOT, compare, frozen
from dupre_native_coverage import (BRANCHES, COVERAGE, INVENTORY, OPENINGS, check_play, complete,
    controls, early_win, objective, opening_requests, request, route_key)
from dupre_native_depth import (ORACLE, PLAYER, PROOF, build_extension, canonical, check_counters,
    compare_bounds, compile_checks, native_checks, play_request, run_search, stage)
from dupre_supplement import LOCK, digest, move, read, require, save, sha
from run_dupre_challenger import prepare, stable
from run_dupre_native_depth import REPORT, protocol as depth_protocol
from run_dupre_native_generator import SOURCES, compile_driver, inspect, run
from run_dupre_native_search import JUDGMENT, group, judgment_counts
from run_dupre_native_settlement import (SOURCES as STEPS, compare_samples, descendants, native, samples)

HORIZON = "res://tools/dupre_native/coverage/openings.gd"
FILES = [Path(__file__).resolve().relative_to(Path.cwd()), Path("tools/dupre_native_coverage.py"),
         Path("tools/time_dupre_native_depth.py"), Path("tools/run_dupre_native_generator.py"),
         Path("tools/run_dupre_native_settlement.py"), SOURCES[-1], STEPS[-1], REPORT, LOCK,
         COVERAGE/"arakne.patch", *[Path(x[6:]) for x in (HORIZON, INVENTORY, BRANCHES)]]
CHECKS = COVERAGE/"checks.json"


def protocol(data):
    compare(read(REPORT)["protocol"],depth_protocol(data),"depth sources")
    return dict(sources={str(p):digest(p) for p in FILES},controls=sha(controls()),
                depth=[3,4,5],work=840,witness=True,book=False,seed=90210)


def build(out):
    src = stage(out)
    subprocess.run(["patch","-f","-F","0","-p1","-i",(COVERAGE/"arakne.patch").resolve()],
                   cwd=src,check=True,timeout=20)
    builds = {}
    for label,files in (("generator",SOURCES),("replay",STEPS)):
        shutil.copyfile(files[-1],src/files[-1].name)
        _,builds[label] = compile_driver(out,False,sources=[src/f.name for f in files],name=label)
    for label in ("checks","sanitized"):
        _,builds[label] = compile_checks(out,src,label=="sanitized")
    return builds


def inventory(godot,out):
    packed = out/"packed"
    packed.mkdir()
    tasks = [dict(id=t["id"],position=t["position"]) for t in prepare(godot,packed)]
    rows = group(godot,out/"inventory",tasks,INVENTORY)
    authored = group(godot,out/"controls",controls(),INVENTORY)
    return rows, authored


def describe(r):
    p = r["position"]
    pieces = p["pieces"]
    units = sorted({u["type"] for u in pieces})
    extras = [{k:u[k] for k in ["type","color","coordinate","custom","granted_movement_types",
                                "stunned","stun_timer"]} for u in pieces
              if u["custom"] or u["granted_movement_types"] or u["stunned"]]
    return dict(public=sha(p),actor=p["current_turn"],units=units,extra=extras,lunacy=p["lunacy"],
                entities=p["autonomous_entities"],tiles=dict(Counter(v["type"] for v in p["tile_effects"])),
                legal=len(r["actions"]),abilities=sum(a["kind"]!=0 for a in r["actions"]),
                paths=sum(len(a["path"])>1 for a in r["actions"]),events=r["events"],
                prompts=r["prompts"],changed_streams=r["streams"])


def classify(out,rows):
    summary = {}
    accepted = []
    for r in rows:
        p = r["position"]
        proc = subprocess.run([out/"generator","public"],input=json.dumps([p]),text=True,
                              capture_output=True,timeout=10)
        info = summary[r["id"]] = describe(r)
        if proc.returncode:
            require(proc.returncode==1 and "input[0] " in proc.stderr,"Generator error "+proc.stderr)
            info["rejection"] = proc.stderr.split("input[0] ")[1].strip()
        else:
            actual, = json.loads(proc.stdout)
            compare(r["actions"],actual["legal"],r["id"])
            compare(p,actual["state"],r["id"]+".public")
            accepted.append(r)
    return summary,accepted


def invalid_routes(exe,probes):
    # A legal quiet move or castle can have the same target as a Skitter.
    # Test full descriptors, including a wrong via with a valid endpoint.
    tests = []
    for s in probes:
        routes = [x["command"]["action"] for x in s["steps"]]
        actions = [a for a in routes if len(a["path"])==2]
        if not actions: continue
        a = actions[0]
        bad = [dict(a,path=path) for path in ([],[a["from"],a["target"]],
                a["path"]+[a["target"]],[a["path"][0],[-1,0]])]
        tests.append(dict(state=s["state"],commands=[a]+bad))
    require(tests,"No multi-step controls")
    for row in run(exe,"controls",tests)[0]:
        compare([True,False,False,False,False],row["accepted"])
    return 4*len(tests)


def differential(godot,out,accepted):
    batch = [dict(id=r["id"],position=r["position"],replies=r["id"]=="bones24") for r in accepted]
    rows = group(godot,out/"branches",batch,BRANCHES)
    probes = samples(rows)
    observed = [[x["command"]["action"] for x in s["steps"]] for s in probes]
    inspect(out/"generator",[s["state"] for s in probes],observed)
    rejected = invalid_routes(out/"generator",probes)
    steps = compare_samples(out/"replay","all",rows)
    forks = next(r for r in rows if r["id"]=="bones24")["samples"][1:]
    paths = [a["command"]["action"] for s in forks for a in s["steps"]]
    require(len(forks)==33 and all(s["ply"]==1 for s in forks),"Incomplete Arakne replies")
    replies = dict(parents=len(forks),routes=len(paths),skitters=sum(len(a["path"])==2 for a in paths),
                   returns=sum(a["from"]==a["target"] for a in paths),spikes=sum(a["kind"]!=0 for a in paths))
    states = [s["state"] for s in probes]
    for probe in probes:
        for step in probe["steps"]:
            for node in descendants(step):
                if node["state"]["choice"]:
                    states.append({k:v for k,v in node["state"].items() if k!="legal"})
    inputs = [dict(id=str(i),state=s) for i,s in enumerate(states)]
    expected = group(godot,out/"judgment",inputs,JUDGMENT)
    compare(expected,native(out/"checks","judgment",inputs))
    return dict(steps=steps,rejected=rejected,replies=replies,judgment=judgment_counts(expected)),rows


def policies(godot,out,rows,accepted,refresh):
    tasks = [request(r["id"],r["position"]) for r in rows]
    ids = {r["id"] for r in accepted}
    bounded = [dict(t,work=840) for t in tasks if t["id"] in ids]
    ref = group(godot,out/"capped",bounded,ORACLE)
    expected = [stable(r["search"]) for r in ref]
    native_ref = run_search(out/"checks",bounded)
    compare(expected,[canonical(n) for n in native_ref],"bounded")
    results = run_search(out/"checks",tasks)
    compare(results,run_search(out/"sanitized",tasks),"sanitizers")
    full = {}
    for t,r in zip(tasks,results):
        name = t["id"]
        if name not in ids:
            compare({"status":"unsupported"},r,name)
            continue
        require(complete(r,5) or early_win(r),"Rejected descendant "+name)
        if complete(r,5): check_counters(r,True)
        full[name] = r
    anchors = {}
    for t in tasks:
        name = t["id"]
        if name not in ("gambit","bones24"): continue
        actual = canonical(full[name])
        if refresh:
            r, = group(godot,out/("fullref."+name),[t],ORACLE)
            compare(stable(r["search"]),actual,name)
        anchors[name] = sha(actual)
    if not refresh: compare(read(CHECKS)["search"]["oracles"],anchors,"full Godot reference")
    return full,dict(oracles=anchors,bounded=sha(expected),full=sha(results),
                     rows=sum(len(t) for s in full.values() for t in s["tables"]),
                     work=sum(s["resolutions"] for s in full.values()))


def forecasts(godot,out,accepted,full):
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(out/"ext/search.gdextension")
    tasks = [request(r["id"]+"."+str(d),r["position"],d) for r in accepted for d in (3,4,5)]
    expected = run_search(out/"checks",tasks)
    batch = list(map(play_request,tasks))
    rows = group(godot,out/"forecasts",batch,PLAYER,"play")
    for r,t,n in zip(rows,batch,expected):
        name = t["id"].split(".")[0]
        compare(full[name]["iterations"][:t["depth"]],n["iterations"],t["id"])
        check_play(t,r,n)
    return dict(played=len(rows),retained=sum("follow" in r for r in rows),digest=sha(stable(rows)))


def opening_audit(godot,out,branches,boards,full):
    replay = []
    report = {}
    for name in OPENINGS:
        t = request(name,boards[name])
        exact, = run_search(out/"checks",[dict(t,exact=True)])
        compare_bounds(full[name],exact)
        roots = {move(x["action"]):x for x in exact["tables"][-1]}
        children = opening_requests(next(r for r in branches if r["id"]==name))
        require(len(roots)==len(exact["tables"][-1]) and roots.keys()==children.keys(),"Missing root")
        responses = run_search(out/"checks",list(children.values()))
        results = {}
        for k,s in zip(children,responses):
            # Only alternating, settled, nonterminal Classic lines. Check
            # sign, history and re-rooting against a full-window depth five.
            root = roots[k]
            require(complete(s,5) and -s["iterations"][3]["score"]==root["value"],"Changed child "+k)
            for it in s["iterations"][3:]:
                replay.append(dict(id=f"{name}.{k}.{it['depth']}",position=t["position"],
                                   moves=[root["action"]]+it["line"],score=-it["score"],spoil=False))
            results[k] = [int(root["value"]),int(-s["value"]),[move(a) for a in s["line"]]]
        for it in full[name]["iterations"][2::2]:
            replay.append(dict(id=f"{name}.{it['depth']}",position=t["position"],
                               moves=it["line"],score=it["score"],spoil=True))
        report[name] = dict(roots=results,work=sum(r["resolutions"] for r in responses),
                            exact=sha(exact),responses=sha(responses))
    rows = group(godot,out/"horizon",replay,HORIZON)
    return dict(boards=report,replayed=len(rows),spoilers=[r for r in rows if "reply" in r])


def proofs(godot,out,boards):
    inputs = [objective(k,p) for k,p in boards.items()]
    rows = group(godot,out/"proofs",inputs,PROOF)
    results = {}
    for t,r in zip(inputs,rows):
        passing = [x["action"] for x in r["rows"] if x["proofs"]==[True]]
        require(passing and len({route_key(x["action"]) for x in r["rows"]})==len(r["rows"]),
                "Empty or ambiguous tactics "+t["id"])
        results[t["id"]] = dict(win=t["win"],horizon=t["horizons"][0],work=r["work"],
            plans=len(r["rows"]),passing=len(passing),digest=sha(r))
    return results


def verify(godot,out,refresh):
    out.mkdir(parents=True)
    data = frozen()
    locked = protocol(data)
    save(out/"protocol.json",locked)
    builds = build(out)
    for label in ("checks","sanitized"):
        compare(read(REPORT)["checks"],native_checks(out/label,data)[1],label+".legacy")
    rows,authored = inventory(godot,out)
    summary,accepted = classify(out,rows+authored)
    ids = {r["id"] for r in rows}
    boards = {r["id"]:r["position"] for r in accepted if r["id"] in ids}
    require(len(boards)==14 and len(accepted)==len(boards)+len(authored),"Changed coverage")
    print("Public imports",len(boards),"of",len(rows),flush=True)
    rules,branches = differential(godot,out,accepted)
    print("Transitions",rules["steps"]["transitions"],flush=True)
    full,search = policies(godot,out,rows+authored,accepted,refresh)
    builds["extension"] = build_extension(godot,out)
    cpu = forecasts(godot,out,accepted,full)
    print("CPU forecasts",cpu["played"],flush=True)
    evidence = dict(protocol=locked,inventory={k:v for k,v in summary.items() if k in ids},
                    rules=rules,search=search,cpu=cpu,proofs=proofs(godot,out,boards),
                    openings=opening_audit(godot,out,branches,boards,full))
    compare(locked,protocol(data),"changed during verification")
    if not refresh: compare(read(CHECKS),evidence,"archived checks")
    save(out/"builds.json",builds)
    save(out/"boards.json",boards)
    (out/"checks.json").write_text(json.dumps(evidence,indent=2)+"\n")
    print("Verified",len(boards),"development positions and",len(authored),"controls")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--refresh",action="store_true",help="regenerate slow complete Godot references")
    args = ap.parse_args()
    path = args.out.resolve()
    require(Path.cwd() not in path.parents and path!=Path.cwd(),"Use a temporary directory")
    verify(args.godot,path,args.refresh)

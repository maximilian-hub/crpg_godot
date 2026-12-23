"""Offline Wraith position, action, search boundary and background transfer checks."""
import argparse
from copy import deepcopy
from pathlib import Path

from check_dupre_native import compare, frozen
from dupre_mixed import overlapping, pinned, positions
from dupre_native_controls import synthetic, targeted
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith import PACKED, check_rules, fixtures, walk
from dupre_wraith_targets import MIXED, PATCH, ROOT, build, extra, grant_flags, invalid, measure
from run_dupre_challenger import stable
from run_dupre_mixed import probe
from run_dupre_native_coverage import inventory
from run_dupre_native_generator import ORACLE, counts, inspect, run
from run_dupre_native_search import group
from run_dupre_native_settlement import compare_pack, native
from run_dupre_native_worker import run as worker
from run_dupre_wraith import ARCHIVE as REFERENCE, sources as reference_sources

ARCHIVE = ROOT/"checks.json"


def reference(godot, out):
    prior = read(REFERENCE)
    compare(prior["sources"], reference_sources())
    public, _ = inventory(godot,out)
    boards = {r["id"]:r for r in public}
    compare(prior["public"], sha([boards[k] for k in PACKED]))
    batch = fixtures(boards)
    compare(prior["fixtures"], sha(batch))
    rows = group(godot,out/"oracle",batch,"res://"+str(ROOT.parent/"oracle.gd"))
    compare(prior["boards"],check_rules(rows,boards))
    return boards, rows


def panel(out, rows):
    initial = {r["id"]:r["initial"] for r in rows}
    roots = list(initial.values())
    steps = [t for r in rows for t in walk(r["roots"])]
    settled = [t["state"] for t in steps if t["status"] == "completed"]
    pending = [t["state"] for t in steps if t["status"] == "pending"]
    evidence = {}
    for label, states in (("roots",roots), ("settled",settled)):
        clean = [probe(s,[])["state"] for s in states]
        legal = [s["legal"] for s in states]
        # Bound the sanitizer's high-water mark on large replay panels.
        for i in range(0,len(states),96):
            _, sizes = inspect(out/"generator",clean[i:i+96],legal[i:i+96])
        evidence[label] = counts(clean,legal)
        evidence["sizes"] = sizes
    inspect(out/"generator",[s["position"] for s in roots],[s["legal"] for s in roots],"public")

    errors = invalid(initial)
    malformed = [dict(state=s,commands=[]) for s in errors.values()]
    for t in pending: malformed.append(probe(t,[]))
    bad, _ = run(out/"generator","controls",malformed)
    require(all(set(row)=={"error"} for row in bad), "Invalid or interrupted position accepted")
    evidence["refused"] = dict(malformed=dict(zip(errors,[r["error"] for r in bad])),
                               pending=len(pending), inputs=sha(malformed))

    # Exercise resolve itself. A legal command is unsupported until all
    # contact and pursuit rules work. A malformed command is still illegal.
    cases, expected = [], []
    for row in rows:
        tests = row["roots"] + row["rejected"]
        cases.append(probe(row["initial"],tests))
        expected.append([dict(command=t["command"],status="unsupported",unchanged=True,events=[])
                         for t in row["roots"]] + row["rejected"])
    compare(expected, native(out/"replay","samples",cases))
    evidence["refused"]["commands"] = sha(expected)
    return evidence


def limits(out, boards, rows):
    roots = {r["id"]:r["initial"]["position"] for r in rows}
    trials = [request(k,p,d,w,ms) for k,p in {**roots, **extra()}.items()
              for d,w,ms in ((1,-1,-1),(5,-1,-1),(5,0,-1),(5,-1,0))]
    previous = run_search(out/"previous/checks",trials)
    compare([dict(status="unsupported")]*len(trials),previous)
    compare(previous,run_search(out/"checks",trials))
    edge = dict(boards["italian"]["position"],global_turn_number=2147483647)
    tasks = [request("boundary",edge,d) for d in (1,2)]
    before = run_search(out/"previous/checks",tasks)
    compare(before,run_search(out/"checks",tasks))
    require(before[0]["status"]=="completed" and before[0]["depth"]==1 and
            before[1]==dict(status="unsupported"),"Escaped unsupported descendant")
    return dict(tests=len(trials),inputs=sha(trials),boundary=sha(before))


def integers(value):
    # Godot parses JSON numbers as floats in the diagnostic worker response.
    if type(value) is float and value.is_integer(): return int(value)
    if isinstance(value, list): return list(map(integers,value))
    if isinstance(value, dict): return {k:integers(v) for k,v in value.items()}
    return value


def transport(godot, out, rows):
    tasks = [dict(id=r["id"],position=r["initial"]["position"]) for r in rows]
    tasks.extend(dict(id=k,position=p) for k,p in {**extra(), **overlapping()}.items())
    def execute(name):
        folder = out/name
        batch,_ = worker(godot,folder,folder,"tickets",out/"worker.gd",tasks)
        return integers(batch)
    inspected, actual = execute("probe"), execute("worker")
    routes = {}
    for task, observed, played in zip(tasks, inspected, actual):
        name = task["id"]
        pos = observed["public"]
        compare(dict(task["position"], random_states=pos["random_states"]),pos,name)
        compare(pos, played["public"])
        report = observed["forecast"]
        compare(report["legal"],observed["legal"],name)
        compare(observed["legal"],played["legal"])
        compare([e["id"] for e in pos["autonomous_entities"]],report["state"]["entity_order"])
        expected = deepcopy(pos)
        if name.startswith("impact."):
            # Public saves still sort mortar-only positions by name.
            expected["autonomous_entities"].sort(key=lambda e:e["id"])
            require(played["player"]=="worker" and played["forecast"]["depth"]==5,name)
        else:
            compare(("emergency","unsupported",{"status":"unsupported"}),
                    (played["player"],played["reason"],played["forecast"]),name)
        compare(expected,report["state"]["position"],name)
        routes[name] = observed["legal"]
    for r in rows: compare(r["initial"]["legal"],routes[r["id"]])
    for side in ("white","black"):
        def targets(k):
            return [a["target"] for a in routes[k] if a["kind"]]
        a,b = targets("replace_"+side),targets("first."+side)
        require(len(a)==len(b)==2 and len(set(map(tuple,a+b)))==3,"Wrong replacement")
        compare([3,0,0,2,0,0,1,2],[len(targets(k+"."+side)) for k in
                ("empty","cooldown","reset","disabled","stun","stored_old","stored_new","both")])
    impacts = [r["forecast"]["value"] for r in actual if r["id"].startswith("impact.")]
    compare([0,-10],impacts)
    return dict(inputs=sha(tasks),inspected=sha(inspected),worker=sha(stable(actual)),boards=len(tasks),
                actions=sum(len(l) for l in routes.values()),impacts=impacts,blocked=len(tasks)-len(impacts))


def regression(godot, out, boards):
    # Exercise all four flags and the full count of movement grants in the
    # compact piece representation, including stale history IDs.
    fresh = group(godot,out/"generated",targeted()+synthetic()+grant_flags(),ORACLE)
    states = [r["state"] for r in fresh]
    legal = [r["actions"] for r in fresh]
    inspect(out/"generator",states,legal)
    pack = compare_pack(out/"replay",frozen(),out)
    tasks = [request(k,r["position"],5,840) for k,r in boards.items()]
    old = run_search(out/"previous/checks",tasks)
    compare(old,run_search(out/"checks",tasks))
    accepted = [t["id"] for t,r in zip(tasks,old) if r["status"]!="unsupported"]
    compare(19,len(accepted))
    # Keep both overlapping impact orders and all placements in the prior
    # mixed queue panel. Check full root scores and limited work separately.
    cases = {**positions(),**overlapping()}
    tasks = [request(k,p) for k,p in cases.items()]
    limited = [request(t["id"],t["position"],1,work=n) for t in pinned() for n in range(1,5)]
    checks = read(MIXED)["checks"]["search"]
    results = {}
    for name, batch in (("ordered",tasks),("exact",[dict(t,exact=True) for t in tasks]),("limits",limited)):
        results[name] = sha(run_search(out/"checks",batch))
        compare(checks[name], results[name], name)
    return dict(generated=counts(states,legal),pack=pack,accepted=accepted,decisions=sha(old),mixed=results)


def sources():
    files = [PATCH, ROOT/"packing.patch", ROOT/"worker.gd", ROOT/"inspect.cpp", MIXED,
             MIXED.with_name("cost.json"), MIXED.with_name("ticket.patch"), REFERENCE,
             Path("tools/dupre_native_quarterly.py"), Path("tools/run_dupre_mixed.py"),
             ROOT.parents[1]/"worker/worker.cpp", ROOT.parents[1]/"worker/ticket.gd",
             ROOT.parents[1]/"worker/cpu.gd", ROOT.parents[1]/"slime/cpu.gd",
             ROOT.parents[1]/"handoff/cpu.gd", Path("tools/dupre_wraith_targets.py"), Path(__file__).resolve().relative_to(Path.cwd())]
    return {str(f):digest(f) for f in files}


def check(godot, out, builds):
    files = sources()
    boards, rows = reference(godot,out)
    print("Original public fixtures and Godot transcripts verified",flush=True)
    data = dict(sources=files,build=builds,panel=panel(out,rows))
    data["limits"] = limits(out,boards,rows)
    data["transport"] = transport(godot,out,rows)
    print("Worker requests and rejection boundaries verified",flush=True)
    data["regression"] = regression(godot,out,boards)
    compare(files,sources())
    save(out/"checks.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print("Exact native checks passed. Comparing per-board cost.",flush=True)
    save(out/"cost.json",measure(boards,out/"previous/checks",out/"checks"))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd() not in folder.parents and folder != Path.cwd(),"Use a new temporary build folder")
    folder.mkdir()
    godot = str(args.godot.resolve())
    check(godot,folder,build(godot,folder))

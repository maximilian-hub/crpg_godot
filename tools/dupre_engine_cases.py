"""Compare new rule families against complete Godot actions and active search leaves."""
from collections import Counter
from pathlib import Path

from build_dupre_engine import SRC, checked, compile_driver
from check_dupre_native import compare
from dupre_engine_passes import ORACLE, group, native, replay, walk
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_frontier import ROOT as FRONTIER
from run_dupre_wraith_frontier import counts, primary

JUDGE = FRONTIER/"oracle.gd"
PROBE = FRONTIER/"inspect.cpp"


def resource(script):
    return "res://"+script.resolve().relative_to(Path.cwd()).as_posix()


def build_probe(out):
    """Use the existing leaf checks, relaxing only the Wraith-specific input guard."""
    src = PROBE.read_text()
    gate = 'b.pursuit.present() && !legal.empty(),"expected Wraith roots"'
    compare(1,src.count(gate))
    (out/"inspect.cpp").write_text(src.replace(gate,'!legal.empty(),"expected playable roots"'))
    files = ["-I",SRC,out/"inspect.cpp",*[SRC/f for f in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")]]
    versions = {}
    for name in ("native","sanitized"):
        _,info = compile_driver(out,name=="sanitized",sources=files,name=name)
        versions[name] = {k:v for k,v in info.items() if k!="binary"}
    return versions


def children(rows):
    unique = {}
    for row in rows:
        for step in walk(row["roots"]):
            state = step["state"]
            board = state["position"]
            if step["status"]=="completed" and not board["battle"]["over"] and state["legal"]:
                unique.setdefault(sha(board),board)
    return list(unique.values())


def compare_wins(out,positions,truth,deep=False):
    """Run both signs of the real terminal witness. Compare every winning root,
    not just the first one tried. Unanswered prompts don't count as victories."""
    compare(len(positions),len(truth))
    results,failures = [],{}
    for start in range(0,len(positions),256):
        inputs = positions[start:start+256]
        mode = "children" if deep else "roots"
        trial = native(out/"native",mode,inputs)
        compare(trial,native(out/"sanitized",mode,inputs))
        for ref,r in zip(truth[start:],trial):
            label = ref["id"]
            compare(ref["legal"],r.pop("legal"),label)
            for k in ("wins","prompts"): compare(ref[k],r[k],label)
            compare(list(range(len(ref["legal"]))),sorted(r["order"]))
            require(set(r["prompts"]).isdisjoint(r["wins"]),label+" prompt")
            require(set(r["wins"]).issubset(r["screen"]),label+" missed win")
            compare(next(iter(r["wins"]),-1),r["witness"],label)
            losses = ref["losses"]
            if r["fallback"] in losses or r["order"][0] in losses:
                failures[label] = dict(legal=r["actions"],losses=losses,
                                       fallback=r["fallback"],first=r["order"][0])
        results.extend(trial)
    summary = counts(results,truth)
    summary.update(positions=sha(positions),truth=sha(truth),ordering_risks=failures)
    return summary


def stats(row):
    steps = list(walk(row["roots"]))
    kinds = Counter(e["kind"] for t in steps for e in t["events"])
    refs = primary(row)
    return dict(actions=len(refs["legal"]),wins=refs["wins"],losses=refs["losses"],
                events=sum(kinds.values()),passes=kinds["turn_passed"],transitions=len(steps),
                automatic=kinds["automatic_reaction_resolved"],impacts=kinds["arc_mortar_impact"],
                prompts=dict(Counter(t["state"]["choice"]["kind"] for t in steps if t["status"]=="pending")))


def all_actions(godot,out,inputs,script=ORACLE):
    rows = []
    for offset in range(0,len(inputs),12):
        batch = inputs[offset:offset+12]
        rows.extend(group(godot,out/str(offset),batch,resource(script)))
    compare([x["id"] for x in inputs],[r["id"] for r in rows])
    compare(len(rows),len({r["id"] for r in rows}))
    require(all(r["roots"] for r in rows),"Unplayable input")
    return rows


def leaf_checks(godot,out,rows,script=JUDGE):
    versions = build_probe(out)
    roots = compare_wins(out,[r["initial"]["position"] for r in rows],[primary(r) for r in rows])
    print("Immediate victories",roots["found"],"/",roots["wins"],flush=True)
    positions = children(rows)
    truth = []
    for i in range(0,len(positions),512):
        jobs = [dict(id=str(i+j),position=p) for j,p in enumerate(positions[i:i+512])]
        truth.extend(group(godot,out/("children"+str(i)),jobs,resource(script)))
        print(len(truth),"/",len(positions),"successors",flush=True)
    compare([str(i) for i in range(len(positions))],[x["id"] for x in truth])
    descendants = compare_wins(out,positions,truth,deep=True)
    return dict(versions=versions,roots=roots,children=descendants)


def verify(engine,sanitized,rows,rollback):
    result = {}
    source = checked(engine)["source"]
    for name,folder in (("optimized",engine),("sanitized",sanitized)):
        info = checked(folder)
        compare(source,info["source"])
        exe = folder/"replay"
        report = replay(exe,rows)
        result[name] = dict(report=report,rollback=rollback(exe,rows),flags=info["drivers"]["replay"]["flags"])
        print(name,report["transitions"],"transitions",report["events"],"events",flush=True)
    for k in ("report","rollback"): compare(result["optimized"][k],result["sanitized"][k])
    require("-fsanitize=address,undefined" in result["sanitized"]["flags"],"Missing instrumentation")
    return dict(result,source=source)


def files(paths):
    return {p.resolve().relative_to(Path.cwd()).as_posix():digest(p) for p in
            (Path(__file__),PROBE,JUDGE,ORACLE,ORACLE.parent.parent/"oracle.gd",
             Path("tools/dupre_native/slime/oracle.gd"),Path("tools/dupre_native/rules.gd"),
             Path("scripts/core/pure/classic_chess_core.gd"),*paths)}

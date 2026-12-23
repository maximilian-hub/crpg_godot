"""Compare native Wraith settlement to Godot without enabling Wraith play."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path

from check_dupre_native import compare, requests
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith import PACKED, walk
from dupre_wraith_pursuit import PATCH, ROOT, build, extended
from dupre_wraith_targets import invalid, measure
from run_dupre_mixed import probe
from run_dupre_native_generator import run
from run_dupre_native_search import group
from run_dupre_native_settlement import native
from run_dupre_wraith_targets import (ARCHIVE as GENERATOR, limits, reference, regression,
                                      sources as generator_sources, transport)

ARCHIVE = ROOT/"checks.json"


def sources():
    files = [PATCH, ROOT/"oracle.gd", GENERATOR, Path("tools/dupre_wraith_pursuit.py"),
             Path("tools/run_dupre_wraith_pursuit.py"),Path("tools/check_dupre_native.py"),
             Path("tools/run_dupre_native_settlement.py"), Path("tools/run_dupre_native_generator.py"),
             Path("tools/dupre_settlement_controls.py")]
    return {str(f):digest(f) for f in files}


def replay(exe, rows):
    # The native driver independently enumerates all roots and recursively
    # expands each prompt. Only the starting positions, malformed commands
    # and explicit continuation lines cross the boundary.
    tasks = requests(rows)
    # Bound peak ASan memory for the larger reaction trees.
    for i in range(0,len(rows),6):
        actual = native(exe,"replay",tasks[i:i+6])
        compare(rows[i:i+6],actual,rows[i]["id"])
    steps = [t for r in rows for t in walk(r["roots"])]
    events = Counter(e["kind"] for t in steps for e in t["events"])
    prompts = Counter(t["state"]["choice"]["kind"] for t in steps if t["status"]=="pending")
    require(all(t["status"] in ("completed","pending") for t in steps),"Incomplete resolution")
    return dict(boards=len(rows),actions=sum(len(r["roots"]) for r in rows),transitions=len(steps),
                replies=sum(len(t["state"]["legal"]) for t in steps),events=sum(events.values()),
                kinds=dict(events),prompts=dict(prompts),rejected=sum(len(r["rejected"]) for r in rows)
                +sum("rejected" in t for t in steps),inputs=sha(tasks),transcripts=sha(rows))


def schedules(rows):
    result = {}
    for row in rows:
        for line in row["lines"].values():
            # Record the round BEFORE the move. Black's action can switch
            # to the following round immediately after the projectile hits.
            start = row["initial"]["position"]
            compare([],start["autonomous_entities"])
            compare([],start["tile_effects"])
            before = [start]+[s["state"]["position"] for s in line[:-1]]
            events = [(p["global_turn_number"],e) for p,s in zip(before,line) for e in s["events"]]
            def data(kind):
                return [e["data"] for _,e in events if e["kind"]==kind]
            rounds = [n for n,e in events if e["kind"]=="autonomous_entity_moved"]
            shot, = data("autonomous_entity_added")
            mark, = data("tile_effect_added")
            killed, = data("piece_destroyed")
            compare(14,shot["next_move_turn"])
            compare("entity_1000",shot["entity_id"])
            compare(shot["entity_id"],mark["entity_id"])
            promoted = row["id"].startswith("promoted.")
            compare([14] if promoted else [14,17,20], rounds)
            compare("effect_1002" if promoted else "effect_1001",mark["effect_id"])
            if promoted:
                change, = data("piece_promoted")
                compare((shot["target_piece_id"],"piece_1001","queen"),
                        (change["old_piece_id"],change["new_piece_id"],change["piece_type"]))
                compare(change["new_piece_id"],killed["piece_id"])
            else:
                compare(shot["target_piece_id"],killed["piece_id"])
            result[row["id"]] = dict(commands=len(line),rounds=rounds,killed=killed["piece_id"],
                                     effect=mark["effect_id"],transcript=sha(line))
    compare(4,len(result))
    return result


def boundaries(out, rows):
    boards = {r["id"]:r for r in rows}
    initial = {k:r["initial"] for k,r in boards.items()}
    errors = invalid(initial)
    pending = [t["state"] for r in rows for t in walk(r["roots"]) if t["status"]=="pending"]
    malformed = [dict(state=s,commands=[]) for s in errors.values()]+[probe(t,[]) for t in pending]
    bad, sizes = run(out/"generator","controls",malformed)
    require(all(set(r)=={"error"} for r in bad),"Accepted invalid or interrupted import")
    rejected = dict(zip(errors,[r["error"] for r in bad]))
    prior = read(GENERATOR)["panel"]["refused"]
    compare(prior["malformed"],rejected)

    # Exhaust counters after partial work, including an already removed
    # projectile or a replaced summon. Both replay modes check rollback.
    trials, expected = [], []
    def overflow(key, ability, **fields):
        row = boards[key]
        state = deepcopy(row["initial"])
        state["position"].update(fields)
        step = next(t for t in row["roots"] if bool(t["command"]["action"]["kind"])==ability)
        trials.append(probe(state,[step]))
        expected.append([dict(command=step["command"],events=[],status="unsupported",unchanged=True)])
    for side in ("white","black"):
        overflow("replace_"+side,True,next_state_id=2147483647)
        overflow("replace_"+side,True,global_turn_number=2147483645)
        overflow("tie_"+side,False,next_state_id=2147483647)
        overflow("chain_"+side,False,global_turn_number=2147483645)
    compare(expected,native(out/"replay","samples",trials))
    return dict(malformed=len(errors),pending=len(pending),sizes=sizes,rollbacks=len(trials),
                invalid=sha(malformed),rejections=sha(bad),overflows=sha(trials))


def activations(rows):
    result = {}
    for name,(count,_) in PACKED.items():
        for key in (name,name+"_due"):
            row, = [r for r in rows if r["id"]==key]
            compare(count,len(row["roots"]))
            events = Counter(e["kind"] for t in row["roots"] for e in t["events"])
            advanced = events["autonomous_entity_moved"]
            compare(count if key!=name else 0,advanced)
            result[key] = dict(actions=count,moved=advanced,hits=sum(
                e["data"].get("reason")=="reached_target" for t in row["roots"] for e in t["events"]))
    return result


def check(godot, out, builds, boards, rows, more):
    files = sources()
    prior = read(GENERATOR)
    compare(prior["sources"],generator_sources())
    data = dict(sources=files,build=builds,fixtures=sha(extended()),activations=activations(rows))
    for name, panel in (("reference",rows),("extended",more)):
        data[name] = replay(out/"replay",panel)
        print(name,data[name]["transitions"],"transitions verified",flush=True)
    data["lines"] = schedules(more)
    data["bounds"] = boundaries(out,rows+more)
    data["limits"] = limits(out,boards,rows+more)
    data["transport"] = transport(godot,out,rows+more)
    print("Counter rollback, driver and worker boundaries verified",flush=True)
    data["regression"] = regression(godot,out,boards)
    compare(prior["regression"],data["regression"])
    compare(files,sources())
    save(out/"checks.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print("Six-king parity verified. Timing identical work.",flush=True)
    # The earlier timing harness calls its candidate "targets".
    cost = measure(boards,out/"previous/checks",out/"checks")
    cost["pursuit"] = cost.pop("targets")
    cost["pairs"] = [{("pursuit" if k=="targets" else k):v for k,v in pair.items()}
                     for pair in cost["pairs"]]
    save(out/"cost.json",cost)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd() not in folder.parents and folder != Path.cwd(),"Use a fresh temporary build folder")
    folder.mkdir()
    engine = str(args.godot.resolve())
    binaries = build(engine,folder)
    base, original = reference(engine,folder)
    extra = group(engine,folder/"extended",extended(),"res://"+str(ROOT/"oracle.gd"))
    check(engine,folder,binaries,base,original,extra)

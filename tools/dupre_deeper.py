"""Rebuild the signed Wraith release's search from source and freeze public inputs."""
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_mixed import positions
from dupre_native_coverage import notation
from dupre_native_depth import compile_checks
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_horizon import cases, expensive_bait
from dupre_wraith_targets import apply, fingerprint
from dupre_wraith_wins import ROOT as WINS, searches
from dupre_wraith_worker import boards_for_play
from probe_dupre_wraith_pair import candidate
from run_dupre_native_coverage import CHECKS, inventory

ROOT = WINS.parents[1]/"deeper"
REFERENCE = WINS/"trials.json"
RELEASE = WINS.parent/"package/checks.json"
UNSUPPORTED = ("charge48","debate33","giant22","queen20","win44")
BOUNDARY = ("boundary.white","boundary.black")


def source(folder):
    # No dependency on a previous temporary directory or local installation.
    folder.mkdir()
    src = candidate(folder)
    apply(src,WINS.parent/"horizon/urgency.patch")
    apply(src,WINS/"retained.patch")
    compare(read(REFERENCE)["candidate"]["source"],fingerprint(src))
    return src


def inputs(godot,out):
    rows = {r["id"]:r for r in inventory(godot,out)[0]}
    pack = {key:r["position"] for key,r in rows.items()}
    compare({k:r["public"] for k,r in read(CHECKS)["inventory"].items()},
            {k:sha(p) for k,p in pack.items()})
    wraith,extra = boards_for_play(rows)
    earlier = {k:p for k,p in pack.items() if k not in UNSUPPORTED and k not in wraith}
    earlier.update(positions())
    groups = dict(earlier=earlier,wraith=wraith,traps={**cases(),**expensive_bait()})
    for name,boards in groups.items():
        compare(read(REFERENCE)["scan"][name]["inputs"],sha(boards),name)
    groups["extra"] = {**{k:pack[k] for k in UNSUPPORTED},**extra}
    boards = {k:p for group in groups.values() for k,p in group.items()}
    compare(193,len(boards))
    compare(pack,{k:boards[k] for k in pack})
    save(out/"boards.json",boards)
    return groups,boards


def summarize(r):
    if r["status"]=="unsupported": return {"status":"unsupported"}
    return dict(move=notation(r["line"][0]),depth=r["depth"],value=r["value"],
                verification=r["verification"],work=r["resolutions"],nodes=r["nodes"],
                score_by_depth=[it["score"] for it in r["iterations"]])


def baseline(godot,out):
    out.mkdir()
    ref = read(REFERENCE)
    package = read(RELEASE)
    compare(ref["candidate"]["library"],package["manifest"]["worker"])
    src = source(out/"five")
    exe,build = compile_checks(out/"five",src)
    compare(ref["candidate"]["compiler"],build)
    print("Rebuilt verified worker search",build["binary"],flush=True)
    groups,boards = inputs(godot,out)
    record = dict(source=fingerprint(src),compiler=build,release=package["release"],
                  inputs=sha(boards),runs={})
    for limit in (-1,840,0):
        observed = {}
        for group,pack in groups.items():
            rows = searches(exe,pack,limit)
            if limit==-1 and group!="extra": compare(ref["comparison"][group]["results"],sha(rows))
            observed.update(rows)
            print(limit,group,len(rows),flush=True)
        rejected = sorted(k for k,v in observed.items() if v["status"]=="unsupported")
        compare(sorted(UNSUPPORTED+(() if limit==0 else BOUNDARY)),rejected)
        save(out/"five"/(str(limit)+".json"),observed)
        record["runs"][str(limit)] = dict(rows=len(observed),refused=rejected,results=sha(observed))
        if limit==-1: record["boards"] = {k:summarize(v) for k,v in observed.items()}
    save(out/"baseline.json",record)
    if (ROOT/"baseline.json").exists(): compare(read(ROOT/"baseline.json"),record)
    return record


def load(out):
    record = read(ROOT/"baseline.json")
    compare(record,read(out/"baseline.json"))
    boards = read(out/"boards.json")
    compare(record["inputs"],sha(boards))
    compare(record["compiler"]["binary"],digest(out/"five/checks"))
    return boards


def stage(out,name="seven",*,finish=True):
    src = out/name/"src"/ROOT.parent
    shutil.copytree(out/"five/src"/ROOT.parent,src)
    compare(read(REFERENCE)["candidate"]["source"],fingerprint(src))
    apply(src,ROOT/"seven.patch")
    if finish: apply(src,ROOT/"finish.patch")
    return src


def equivalence(out):
    boards = load(out)
    src = stage(out)
    exe,build = compile_checks(out/"seven",src)
    record = dict(source=fingerprint(src),compiler=build,runs={})
    for limit,r in read(ROOT/"baseline.json")["runs"].items():
        control = read(out/"five"/(limit+".json"))
        compare(r["results"],sha(control))
        candidate_rows = searches(exe,boards,int(limit))
        compare(control,candidate_rows,"level "+limit)
        record["runs"][limit] = sha(candidate_rows)
        print("Five-ply equivalence",limit,len(candidate_rows),flush=True)
    save(out/"equivalent.json",record)
    return record


def clock_boards():
    """Two pawns per player. A fixed Wraith hits the stunned king on action 7 or 8.
    Delaying the shot by a turn leaves exactly the same pawn choices available."""
    from dupre_native_controls import position, unit
    tests = {}
    for side in ("white","black"):
        enemy = "black" if side=="white" else "white"
        for hit in (7,8):
            attack = side if hit==7 else enemy
            defend = enemy if hit==7 else side
            source = unit("wraith_king",attack,7 if attack=="white" else 0,6,
                          current_cooldown=6,stunned=True,stun_timer=10)
            victim = unit("classic_king",defend,7 if defend=="white" else 0,6,
                          stunned=True,stun_timer=10)
            pieces = [source,victim]
            for c in (0,1,3,4):
                pieces.append(unit("pawn","white" if c<2 else "black",5 if c<2 else 2,c,has_moved=True))
            for delay in (0,1):
                p = position(side,sorted(pieces,key=lambda u:u["coordinate"]))
                turn = p["global_turn_number"]+(hit-1+int(side=="black"))//2
                p["autonomous_entities"].append(dict(type="wraith",id="entity_9",
                    coordinate=[victim["coordinate"][0],7],owner_color=attack,
                    source_piece_id=source["id"],target_piece_id=victim["id"],
                    custom=dict(next_move_turn=turn+delay)))
                tests[f"{hit}.{side}."+("late" if delay else "due")] = p
    return tests

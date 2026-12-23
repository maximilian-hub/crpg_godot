"""Build the legal-move experiment from the pinned mixed-reaction sources."""
from copy import deepcopy
import os
from pathlib import Path
import shlex
import shutil
import subprocess

from check_dupre_native import compare
from dupre_native_depth import compile_checks
from dupre_native_quarterly import OPTIONS, stage_sources
from dupre_native_worker import CORE, W
from dupre_settlement_controls import shot
from dupre_supplement import digest, read, require
from dupre_wraith import ROOT as REFERENCE, controls
from run_dupre_cargo import fingerprint
from run_dupre_mixed import ARCHIVE as MIXED, PATCH as QUEUE, ordered_player, prior
from run_dupre_native_generator import SOURCES, compile_driver, output
from run_dupre_native_promotion import PATCH as PROMOTION
from run_dupre_native_settlement import SOURCES as REPLAY

ROOT = REFERENCE/"targets"
PATCH = ROOT/"targets.patch"


def previous(out):
    src = stage_sources(out)
    for patch in (W/"engine.patch", PROMOTION, W.parent/"slime/slime.patch", QUEUE):
        apply(src,patch)
        if patch == PROMOTION:
            # Same offline CLI adapter as the original Slime build.
            driver = src/"search_checks.cpp"
            driver.write_text(driver.read_text().replace("think(print(request),true)",
                                "think(print(request),true,Clock::now(),nullptr,nullptr)"))
    compare(read(MIXED)["build"]["source"], fingerprint(src))
    return src


def apply(src, patch):
    subprocess.run(["patch", "-f", "-F", "0", "-p1", "-i", patch.resolve()], cwd=src, check=True)


def build(godot, out):
    old = out/"previous"
    old.mkdir()
    original = previous(old)
    compare(read(MIXED)["build"]["compiler"], compile_checks(old,original)[1])
    src = out/"src"/W.parent
    shutil.copytree(original,src)
    apply(src,PATCH)
    apply(src,ROOT/"packing.patch")
    report = dict(source=fingerprint(src),compiler=compile_checks(out,src)[1])
    for name, files in (("generator",SOURCES), ("replay",REPLAY)):
        compile_driver(out, True, sources=[src/f.name for f in files], name=name)
    report["libraries"] = libraries(godot, out, src)
    return report


def libraries(godot, out, src):
    abi = out/"abi"
    abi.mkdir()
    subprocess.run([godot,"--headless","--log-file",out/"abi.log","--dump-gdextension-interface"],
                   cwd=abi, check=True, capture_output=True, timeout=90)
    info = read(prior.OPENING/"worker.json")["worker"]
    compare(info["godot"], output(godot,"--version"))
    compare(info["abi"], digest(abi/"gdextension_interface.h"))
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    compare(info["archive"], digest(archive))
    flags = shlex.split(output("pkg-config","--cflags","libcjson"))
    builds = {}
    for label, files in (("probe", [src/"moves.cpp", src/"codec.cpp", ROOT/"inspect.cpp"]),
                         ("worker", [src/f.name for f in CORE])):
        folder = out/label
        folder.mkdir()
        lib = folder/prior.LIB
        subprocess.run([os.environ.get("CXX","clang++"), *info["flags"], "-I",abi, "-I",src, "-I",W,
                        *flags, src/"bridge.cpp", W/"worker.cpp", *files, archive, "-o",lib], check=True, timeout=180)
        compare(info["deps"], [s.strip() for s in output("otool","-L",lib).splitlines()[2:]])
        config = folder/prior.CONFIG
        config.write_text('[configuration]\nentry_symbol="dupre_init"\ncompatibility_minimum="4.5"\n'
                          '[libraries]\nmacos="libdupre_worker.dylib"\n')
        compare(info["config"], digest(config))
        builds[label] = digest(lib)
    ordered_player(out)
    prior.substitute(ROOT/"worker.gd",out/"worker.gd",
                     [("res://tools/dupre_native/handoff/cpu.gd",str(out/"ordered/guard.gd"))])
    return builds


def extra():
    """Cover the limits of the representation through the real CPU ticket."""
    from dupre_native_controls import unit
    cases = {r["id"]:r["position"] for r in controls()}
    rows = {}
    for side, enemy in (("white","black"), ("black","white")):
        def add(name, fixture="replace"):
            p = deepcopy(cases[fixture+"_"+side])
            rows[name+"."+side] = p
            return p

        def king(board):
            return next(p for p in board["pieces"] if p["type"]=="wraith_king" and p["color"]==side)

        add("first")["autonomous_entities"].reverse()
        add("empty")["autonomous_entities"].clear()
        king(add("cooldown"))["current_cooldown"] = 2
        king(add("reset"))["cooldown_reset_pending"] = True
        p = add("disabled")
        p["rules"]["active_ability_cooldowns_disabled"] = True
        king(p)["current_cooldown"] = 2
        p = add("stun")
        king(p).update(stunned=True, stun_timer=1)
        p["pieces"].append(unit("knight",side,4,0))
        p["pieces"].sort(key=lambda u:u["coordinate"])
        for first in (True,False):
            p = add("stored_old" if first else "stored_new","held2")
            carrier = next(u for u in p["pieces"] if u["type"]=="slime_king")
            shots = p["autonomous_entities"]
            shots.append(dict(shots[0], id="entity_10", target_piece_id=carrier["id"]))
            if not first: shots.reverse()
        p = add("both")
        rival = next(u for u in p["pieces"] if u["type"]=="classic_king")
        rival["type"] = "wraith_king"
        ally = unit("knight",side,4,0)
        p["pieces"].append(ally)
        p["pieces"].sort(key=lambda u:u["coordinate"])
        a,b = p["autonomous_entities"]
        def hostile(target, name):
            return dict(a, id=name, owner_color=enemy, source_piece_id=rival["id"], target_piece_id=target["id"])
        # All four pursuits, both armies, eight mortars, overlapping squares.
        mortars = [shot(enemy,12,[3,3],"entity_"+str(n)) for n in range(99,91,-1)]
        p["autonomous_entities"] = [mortars[0], hostile(ally,"entity_40"), a, *mortars[1:5],
                                    b, hostile(king(p),"entity_41"), *mortars[5:]]
        p["tile_effects"] = sorted([
            dict(type="cursed_mark",id="effect_"+str(200+i),coordinate=list(divmod(i,8)),custom={},
                 owner_color=source["color"],source_piece_id=source["id"])
            for i in range(64) for source in [king(p) if i%2 else rival]],key=lambda e:e["id"])
    return rows


def measure(boards, old, new):
    """Warm each engine then alternate the order. Match every decision and operation."""
    from statistics import median
    from dupre_supplement import sha
    from run_dupre_challenger import stable
    from run_dupre_native_settlement import native
    protocol = read(MIXED.with_name("cost.json"))
    compare(protocol["queue"], digest(old))
    tasks = [dict(position=boards[name.split(".")[0]]["position"], depth=5, work=-1, ms=-1, witness=True)
             for name in protocol["boards"]]
    compare(protocol["inputs"], sha(tasks))

    def sample(exe):
        results = native(exe,"search",tasks)
        compare(protocol["decisions"], sha(stable(results)))
        compare(protocol["commands"], sum(r["resolutions"] for r in results))
        return [r["iterations"][-1]["elapsed_us"] for r in results]

    arms = [("mixed",old),("targets",new)]
    for _,exe in arms: sample(exe)
    pairs = []
    for i in range(6):
        pair = {label:sample(exe) for label,exe in arms}
        pairs.append(pair)
        print("Pair",i+1,sum(pair["mixed"]),sum(pair["targets"]),flush=True)
        arms.reverse()
    ratios = [sum(p["targets"])/sum(p["mixed"]) for p in pairs]
    return dict(boards=protocol["boards"],inputs=sha(tasks),decisions=protocol["decisions"],
                resolutions=protocol["commands"],mixed=digest(old),targets=digest(new),pairs=pairs,
                ratio=median(ratios))


def invalid(initial):
    """Corrupt one identity, timer, owner, ordering or capacity at a time."""
    bad = {}
    def board(name, source="replace_white"):
        state = deepcopy(initial[source])
        bad[name] = {k:v for k,v in state.items() if k!="legal"}
        return state["position"]

    def entity(name, source="replace_white"):
        return board(name,source)["autonomous_entities"][0]

    def mark(name):
        return board(name,"tie_white")["tile_effects"][0]

    for name,target in (("blank",""),("missing","gone"),("friendly","white_wraith_king_74"),
                        ("self","entity_9"),("repeated","black_bishop_16")):
        entity("target_"+name)["target_piece_id"] = target
    entity("wrong_source")["source_piece_id"] = "black_rook_24"
    entity("wrong_side")["owner_color"] = "black"
    entity("wrong_type")["type"] = "tidal_wave"
    entity("cargo","held2_white")["target_piece_id"] = "gone"
    entity("duplicate_id")["id"] = "entity_10"
    entity("piece_collision")["id"] = "black_rook_24"
    entity("timer_missing")["custom"].clear()
    for label, value in (("zero",0),("negative",-1),("fraction",1.25),("flag",True),("large",2147483648)):
        entity(label)["custom"]["next_move_turn"] = value
    entity("field")["custom"]["secret"] = 1
    entity("square")["coordinate"] = [8,0]
    board("order")
    bad["order"]["entity_order"].reverse()
    board("third")
    p = bad["third"]["position"]
    p["autonomous_entities"].append(dict(p["autonomous_entities"][0],id="entity_11",
        target_piece_id="black_classic_king_07"))
    bad["third"]["entity_order"].append("entity_11")
    board("mortars")
    for i in range(9):
        item = shot("black",11,[4,4],"entity_"+str(20+i))
        bad["mortars"]["position"]["autonomous_entities"].append(item)
        bad["mortars"]["entity_order"].append(item["id"])
    mark("owner")["owner_color"] = "black"
    mark("unowned")["source_piece_id"] = "gone"
    mark("other_effect")["type"] = "archer_arrow"
    mark("mark_id")["id"] = "effect_51"
    mark("collision")["id"] = "entity_9"
    mark("mark_square")["coordinate"] = [-1,0]
    mark("mark_fields")["custom"]["expires"] = 11
    p = board("overlap","tie_white")
    p["tile_effects"][0]["coordinate"] = p["tile_effects"][1]["coordinate"]
    board("counter","tie_white")["next_state_id"] = 51
    return bad


def grant_flags():
    """Verify the three-bit counter and adjacent flags with the Godot generator."""
    from dupre_native_controls import position, unit
    rows = []
    for count in range(len(OPTIONS)+1):
        for mask in range(16):
            king = unit("quarterly_initiative_king","white",7,4,
                        cooldown_reset_pending=bool(mask & 4), initial_cooldown_turn_pending=bool(mask & 8))
            knight = unit("knight","white",4,3,granted_movement_types=list(OPTIONS[:count]),
                          has_moved=bool(mask & 1),stunned=bool(mask & 2),stun_timer=int(bool(mask & 2)))
            board = position("white",[unit("classic_king","black",0,0),knight,king])
            rows.append(dict(id=f"grants_{count}_{mask}", position=board))
    return rows

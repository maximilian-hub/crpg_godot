"""Mirrored Slime probes for the pure rules and isolated native driver."""
from copy import deepcopy
from pathlib import Path

from dupre_native_controls import position, unit
from dupre_supplement import require

ROOT = Path("tools/dupre_native/slime")
PACKED = ("grant27", "slime27")


def cargo(piece=None, turns=0):
    return dict(engulfed_piece=piece or {}, engulf_turns_remaining=turns)


def controls():
    cases = []
    for side, rival in (("white", "black"), ("black", "white")):
        def make(kind, color, r, c, **attrs):
            return unit(kind, color, r if side == "white" else 7-r, c, **attrs)

        def add(name, army, *, actor=side, disabled=False, lines=None):
            ordered = sorted(army, key=lambda p: p["coordinate"])
            cases.append(dict(id=name+"_"+side, position=position(actor, ordered, disabled),
                              lines=lines or {}))

        def slime(r, c, stored=None, turns=0, hp=7, **attrs):
            return make("slime_king", side, r, c, max_hp=7, current_hp=hp,
                        custom=cargo(stored, turns), **attrs)

        king = make("classic_king", rival, 0, 0)
        center = slime(4, 4)
        queen = make("queen", rival, 3, 4, id="cargo_90", max_hp=3, current_hp=2,
                     attack_power=2, has_moved=True, stunned=True, stun_timer=2,
                     granted_movement_types=["knight", "bishop"])
        friend = make("rook", side, 5, 4, has_moved=True)
        targets = [queen, friend, make("classic_king", rival, 3, 3)]
        add("adjacent", [center, *targets])
        add("cooling", [dict(center, current_cooldown=2), *targets])
        add("disabled", [dict(center, current_cooldown=2), *targets], disabled=True)
        add("stunned", [dict(center, stunned=True, stun_timer=1), *targets])
        add("castle", [king, slime(7,4), make("rook",side,7,0), make("rook",side,7,7)])
        add("held", [king, slime(7,4,queen,1,current_cooldown=3), make("rook",side,7,7)])
        add("expired", [king, slime(4,4,queen,0)], disabled=True)
        add("sleeping", [king, slime(4,4,queen,1,stunned=True,stun_timer=1)])
        add("two", [slime(4,4,friend,2), dict(king, type="slime_king", custom=cargo(queen,1))])
        # Use real actions to reach voluntary and compulsory release on the
        # same board. Neither branch may allocate a new ID for the queen.
        def move(s):
            return s if side == "white" else s.translate(str.maketrans("12345678","87654321"))
        prefix = [move("@e4e5"), move("a8b8")]
        back = dict(piece_id=king["id"], color=rival, kind=0, target=king["coordinate"],
                    path=[king["coordinate"]], choices=[dict(kind="engulf_release", owner=side,
                                                            option=move("d5"))])
        back["from"] = [king["coordinate"][0], 1]
        add("cycle", [center, queen, king, make("pawn",side,6,7)],
            lines=dict(early=prefix+[move("@e5d5")],
                       late=prefix+[move("h2h3"), back]))
        # Include all eight release squares. Three promote the enemy pawn.
        pawn = make("pawn", rival, 6, 4, has_moved=True)
        home = slime(6,4,pawn,1,current_cooldown=3)
        add("release", [home,king], actor=rival)
        add("spit", [home,king])
        add("ally", [slime(1,4,make("pawn",side,1,4),1),king], actor=rival)
        walls = [make("pawn", side, r,c) for r in range(5,8) for c in range(3,6) if (r,c)!=(6,4)]
        add("forced", [home,king,*[p for p in walls if p["coordinate"]!=make("pawn",side,7,4)["coordinate"]]], actor=rival)
        add("blocked", [home,king,*walls], actor=rival)
        add("dying_pawn", [slime(1,4,make("slime_pawn",side,1,4),1),king], actor=rival)
        add("small", [center,king,make("slime_pawn",side,1,3),make("bishop",rival,0,2),
                      make("slime_pawn",side,6,1)])
        rook = make("rook",rival,4,7)
        add("split", [center, king, rook], actor=rival)
        add("loaded_hit", [slime(4,4,queen,2),king,rook], actor=rival)
        add("lethal", [slime(4,4,queen,1,hp=1),king,rook], actor=rival)
        add("spike", [center, make("arakne_king",rival,4,5)], actor=rival)
        # A pawn summoned on its last rank disappears immediately and can
        # make its square available again for the second selection.
        add("edge", [slime(1,4),king, make("rook",rival,1,7)], actor=rival)
        for holes in (0,1):
            ring = [make("pawn",side,r,c) for r in range(3,6) for c in range(3,6)
                    if (r,c) not in ((4,4),(4,5))][holes:]
            add("cramped"+str(holes), [center,*ring,make("classic_king",rival,4,5)], actor=rival)
    require(len({c["id"] for c in cases}) == len(cases), "Duplicate Slime probe")
    return cases


def searches(rows):
    from dupre_native_coverage import request
    batch = []
    for row in rows:
        name = row["id"]
        if not row["roots"]:
            continue
        board = row["initial"]["position"]
        batch.append(request(name, board, work=840))
        if name.startswith(("split_", "release_", "forced_", "spit_", "edge_")):
            batch.append(request(name+"_full", board, depth=3))
        if name.startswith(("split_", "release_")):
            for work in (1, 2, 3):
                batch.append(request(name+"_cut"+str(work), board, work=work))
    return batch


def handovers(rows):
    tasks = []
    for row in rows:
        name = row["id"]
        if not name.startswith(("forced_", "spit_")):
            continue
        side = name.split("_")[1]
        owner = "black" if side == "white" else "white"
        for fault in ("normal", "original", "cancel", "disable", "side", "brain", "seed"):
            tasks.append(dict(id=name+"."+fault, position=row["initial"]["position"],
                              owner=owner, rank=7 if side=="white" else 0,
                              forced=name.startswith("forced_"), fault=fault))
    return tasks


def invalid(rows):
    """Reject malformed or unsupported snapshots before searching any ply."""
    panel = {r["id"]:r["initial"]["position"] for r in rows}
    bad = {}
    for name in ("identity", "king", "dead", "long", "missing", "grant", "field", "checker",
                 "overlap", "collision", "cooldown", "stale"):
        board = deepcopy(panel["two_white" if name == "collision" else "held_white"])
        carrier = next(p for p in board["pieces"] if p["type"]=="slime_king" and p["color"]=="white")
        stored = carrier["custom"]["engulfed_piece"]
        if name == "identity": stored["id"] = carrier["id"]
        elif name == "king": stored["type"] = "slime_king"
        elif name == "dead": stored["current_hp"] = 0
        elif name == "long": carrier["custom"]["engulf_turns_remaining"] = 3
        elif name == "missing": stored.clear()
        elif name == "grant": stored["granted_movement_types"] = ["queen"]
        elif name == "field": stored["new"] = 1
        elif name == "checker": stored["type"] = "checker"
        elif name == "overlap": stored["current_hp"] = stored["max_hp"]+1
        elif name == "collision": stored["id"] = "cargo_90"
        elif name == "cooldown": stored["current_cooldown"] = 1
        elif name == "stale": stored["id"] = "piece_1000"
        bad[name] = board
    return bad


def worker_tasks(rows):
    from dupre_native_coverage import request
    checks = [t for t in rows if t["id"] in PACKED or t["id"].startswith(
        ("split_", "forced_", "spit_", "release_"))]
    tasks = []
    for i in range(3):
        for t in checks[i:]+checks[:i]:
            name = t["id"]
            if i and name not in PACKED:
                continue
            tasks.append(request(name+"."+str(i),t["initial"]["position"],ms=7000))
    return tasks


def check_execution(task, row, expected):
    from dupre_native_coverage import check_play, complete
    from check_dupre_native import compare
    # The original timing adapter attaches *any* promotion to the moving
    # piece. A released pawn is a separate decision, never an instruction to
    # promote the moving king. Keep all prompts in the raw CPU evidence.
    normalized = deepcopy(row)
    search = normalized["search"]
    for part in [search]+search["iterations"]:
        for a in part["line"]:
            forced = False
            primary = []
            for choice in a["choices"]:
                if choice["kind"] == "engulf_release":
                    forced = True
                if choice["kind"] == "promotion" and (forced or a["kind"] == 1):
                    compare("queen",choice["option"])
                else:
                    primary.append(choice)
            a["choices"] = primary
    if task["id"].split(".")[0] in PACKED:
        compare(task["position"],row["public"])
    else:
        # The synthetic fixtures use dummy streams. CPU setup supplies the
        # standard public RNG sample, which we replay in the standalone build.
        compare(dict(task["position"], random_states=row["public"]["random_states"]), row["public"])
    check_play(dict(task,position=row["public"]),normalized,expected)
    require(complete(search,5) and row["elapsed_us"] <= 7000000, "Incomplete timed choice "+task["id"])
    name = task["id"].split(".")[0]
    picks = row["played"]["choices"]
    if name.startswith(("split_", "forced_", "release_")):
        kind,side = name.split("_")
        rival = "white" if side=="black" else "black"
        sequence = dict(split=[("split",side)]*2, forced=[("engulf_release",side),("promotion",rival)],
                        release=[("engulf_release",side)])[kind]
        compare(sequence,[(p["kind"],p["owner"]) for p in picks])
    if name.startswith("spit_"):
        require(row["played"]["kind"] == 1, "Expected Spit Out")


def branch_checks(rows):
    """Guard the meaning of the Godot samples as well as native parity."""
    from check_dupre_native import compare
    from run_dupre_native_settlement import descendants
    by_id = {t["id"]:t for t in rows}
    summary = {}
    for side, other in (("white","black"), ("black","white")):
        def case(name):
            return by_id[name+"_"+side]

        def hit(name):
            step, = [s for s in case(name)["roots"] if any(
                event["kind"] == "piece_damaged" for event in s["events"])]
            return step

        split = hit("split")
        paths = [(tuple(a["command"]["option"]),tuple(b["command"]["option"]))
                 for a in split["answers"] for b in a["answers"]]
        require(len(set(paths))==len(paths)==56 and all(a!=b for a,b in paths), "Missing ordered Split")
        edge = hit("edge")
        repeats = sum(a["command"]==b["command"] for a in edge["answers"] for b in a["answers"])
        require(repeats == 3, "Missing terminal-rank Split")
        require(hit("cramped0")["status"]=="completed" and
                len(hit("cramped1")["answers"])==1,"Cramped Split")
        release = case("release")["roots"][0]
        compare([release["state"]["choice"][k] for k in ("kind","owner")],["engulf_release",side])
        prompts = [s["state"]["choice"] for s in release["answers"] if s.get("answers")]
        compare([("promotion",other)]*3,[(c["kind"],c["owner"]) for c in prompts])
        leaves = [s for s in descendants(release) if s["status"]=="completed"]
        require(len(leaves)==17 and all(s["state"]["position"]["current_turn"]==other for s in leaves),
                "Missing release outcomes or extra Slime turn")
        for step in case("blocked")["roots"]:
            require(step["status"]=="completed" and not any(e["kind"]=="piece_released" for e in step["events"]),
                    "Unexpected release through blockers")
        for line in case("cycle")["lines"].values():
            events = [e for step in line for e in step["events"]]
            original,restored = [e["data"]["snapshot"] for e in events
                                 if e["kind"] in ("piece_engulfed","piece_released")]
            compare(original,restored)
            timers = [e["data"]["turns"] for e in events if e["kind"]=="engulf_timer_changed"]
            compare([2,1] if len(line)==3 else [2,1,0],timers)
        lethal = next(s for s in case("lethal")["roots"] if s["state"]["position"]["battle"]["over"])
        compare(other,lethal["state"]["position"]["battle"]["result"])
        require(all(p["id"]!="cargo_90" for p in lethal["state"]["position"]["pieces"]), "Cargo escaped")
        summary[side] = dict(paths=len(paths),repeated=repeats,release=len(leaves),promotion_owner=other)
    return summary


def queen_controls():
    """Change only the queen's remaining HP. Compare contact and Engulf."""
    from dupre_native_coverage import request
    result = []
    for case in controls():
        if not case["id"].startswith("cycle_"):
            continue
        for hp in (1,2):
            p = deepcopy(case["position"])
            queen = next(v for v in p["pieces"] if v["type"]=="queen")
            queen["current_hp"] = hp
            result.append(dict(request(case["id"]+str(hp),p),exact=True))
    return result

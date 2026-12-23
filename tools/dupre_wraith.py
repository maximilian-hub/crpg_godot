"""Offline public Wraith positions for the Godot oracle and native comparison."""
from copy import deepcopy
from pathlib import Path

from check_dupre_native import compare
from dupre_native_controls import position, unit
from dupre_native_slime import cargo
from dupre_supplement import read, require, sha

ROOT = Path("tools/dupre_native/wraith")
PACKED = {"wraith43": (49, 7), "fork14": (50, 0), "wraith42": (69, 2)}


def inventory(coverage):
    # Read public boards from the previous coverage run. Its old source and
    # timing checks remain tied to that version of the rules.
    archive = read(ROOT.parent/"coverage/checks.json")
    compare(archive, read(coverage/"checks.json"))
    rows = read(coverage/"inventory/grade.out")
    compare({k: r["public"] for k, r in archive["inventory"].items()},
            {r["id"]: sha(r["position"]) for r in rows})
    require(len(rows) == 27, "Missing or duplicate coverage position")
    return {r["id"]: r for r in rows}


def fixtures(boards):
    rows = []
    for name, (actions, marks) in PACKED.items():
        board = boards[name]
        p = board["position"]
        entity, = p["autonomous_entities"]
        compare((actions, marks), (len(board["actions"]), len(p["tile_effects"])))
        require(entity["type"] == "wraith" and entity["custom"]["next_move_turn"] > p["global_turn_number"],
                "Expected one waiting Wraith")
        rows.append(dict(id=name, position=p, lines={}))
        # Make a separate tactical control. Never score this as a packed game.
        due = deepcopy(p)
        due["autonomous_entities"][0]["custom"]["next_move_turn"] = p["global_turn_number"]
        rows.append(dict(id=name+"_due", position=due, lines={}))
    return rows + controls()


def controls():
    rows = []
    for owner, enemy in (("white", "black"), ("black", "white")):
        def square(r, c):
            return [r if owner == "white" else 7-r, c]

        def make(kind, side, r, c, hp=1, **kwargs):
            return unit(kind, side, *square(r, c), max_hp=hp, current_hp=hp, **kwargs)

        source = make("wraith_king", owner, 7, 4, 4)
        king = make("classic_king", enemy, 0, 7, 3)
        other = make("wraith_king", enemy, 0, 7, 4)

        def add(name, army, shots, marks=(), *, actor=owner, history=None, mark_owner=source):
            board = position(actor, sorted(army, key=lambda p: p["coordinate"]), history=history)
            for i, (target, r, c, due) in enumerate(shots):
                board["autonomous_entities"].append(dict(type="wraith", id=f"entity_{9+i}",
                    coordinate=square(r, c), owner_color=owner, source_piece_id=source["id"],
                    target_piece_id=target["id"], custom=dict(next_move_turn=due)))
            for i, (r, c) in enumerate(marks):
                board["tile_effects"].append(dict(type="cursed_mark", id=f"effect_{50+i}",
                    coordinate=square(r, c), owner_color=mark_owner["color"],
                    source_piece_id=mark_owner["id"], custom={}))
            rows.append(dict(id=name+"_"+owner, position=board, lines={}))

        target = make("rook", enemy, 2, 4)
        friend = make("bishop", enemy, 1, 6)
        add("replace", [source, king, target, friend], [(target, 4, 4, 11), (friend, 4, 5, 11)])
        add("tie", [source, king, target], [(target, 4, 4, 11)], [(3, 5), (3, 3)])
        add("detour", [source, king, target], [(target, 6, 4, 11)], [(7, 3), (4, 6), (3, 5)])
        add("chain", [source, other, dict(target, max_hp=2, current_hp=2)],
            [(target, 5, 4, 11)], [(4, 4), (3, 4)], mark_owner=other)
        add("refresh", [source, other, target], [(target, 3, 4, 11)], [(2, 4)], mark_owner=other)
        add("capture", [source, king, target, make("rook", owner, 2, 0)], [(target, 3, 4, 11)])
        add("source", [dict(source, current_hp=1), king, target], [(target, 4, 4, 11)],
            [(3, 3)], actor=enemy)
        add("bystander", [source, king, target, make("rook", enemy, 4, 1)], [(target, 4, 4, 12)], actor=enemy)
        add("pass", [dict(source, stunned=True, stun_timer=8), king], [(king, 1, 6, 11)], actor=enemy)
        add("terminal", [source, dict(king, current_hp=1), target], [(king, 1, 6, 11), (target, 4, 4, 11)])
        pawn = make("pawn", owner, 3, 3, has_moved=True)
        victim = make("pawn", enemy, 3, 4, has_moved=True)
        history = {"piece_type":"pawn", "piece_color":enemy, "to":square(3, 4), "from":square(1, 4)}
        add("passant", [source, king, pawn, victim], [(victim, 5, 4, 11)], history=history)
        rook = make("rook", enemy, 0, 7)
        add("castle", [source, dict(king, coordinate=square(0, 4)), rook], [(rook, 0, 5, 12)], actor=enemy)
        for hp in (1, 2):
            spider = make("arakne_king", enemy, 2, 3, hp)
            add(f"skitter{hp}", [source, spider], [(spider, 3, 3, 12)], actor=enemy)
        promote = make("pawn", enemy, 6, 1, has_moved=True)
        add("promote", [source, king, promote], [(promote, 5, 1, 13)], actor=enemy)
        add("before_promotion", [source, king, promote], [(promote, 7, 1, 13)], actor=enemy)
        necro = make("necromancer_king", enemy, 0, 7, 4)
        add("raise", [source, necro, target], [(target, 3, 4, 11)])
        slime = make("slime_king", enemy, 4, 4, 7, custom=cargo())
        add("split", [source, slime], [(slime, 5, 4, 11)])
        held = make("pawn", enemy, 4, 4, has_moved=True)
        for n in (1, 2):
            carrier = dict(slime, custom=cargo(held, n))
            add(f"held{n}", [source, carrier], [(held, 5, 4, 11)])
        add("spit", [source, dict(slime, custom=cargo(held, 1))], [(held, 5, 4, 11)], actor=enemy)
    return rows


def walk(roots):
    for step in roots:
        yield step
        yield from walk(step.get("answers", []))


def summarize(row):
    from collections import Counter
    steps = list(walk(row["roots"]))
    kinds = Counter(e["kind"] for t in steps for e in t["events"])
    choices = [t["state"]["choice"] for t in steps if t["status"] == "pending"]
    return dict(actions=len(row["roots"]), steps=len(steps), events=sum(kinds.values()),
                projectile_steps=kinds["autonomous_entity_moved"], passes=kinds["turn_passed"],
                rejected=len(row["rejected"])+len(choices),
                prompts=dict(Counter(c["owner"]+"/"+c["kind"] for c in choices)),
                transcript=sha(row))


def check_rules(results, boards):
    by_id = {row["id"]: row for row in results}
    for row in results:
        initial = row["initial"]
        compare(initial["legal"], [t["command"]["action"] for t in row["roots"]])
        for t in walk(row["roots"]):
            state = t["state"]
            compare(initial["position"]["random_states"], state["position"]["random_states"])
            compare(state["entity_order"], [e["id"] for e in state["position"]["autonomous_entities"]])
            choice = state["choice"]
            if choice:
                compare("pending", t["status"])
                compare(choice["options"], [a["command"]["option"] for a in t["answers"]])
                compare("rejected", t["rejected"]["status"])
            else:
                compare("completed", t["status"])
    for name in PACKED:
        for suffix in ("", "_due"):
            row = by_id[name+suffix]
            compare(boards[name]["actions"], row["initial"]["legal"])
            for t in row["roots"]:
                compare("completed", t["status"])
                require(t["state"]["position"]["current_turn"] != row["initial"]["position"]["current_turn"],
                        "Unexpected retained turn")
                compare(int(bool(suffix)), sum(e["kind"] == "autonomous_entity_moved" for e in t["events"]))
    for owner, enemy in (("white", "black"), ("black", "white")):
        def roots(label):
            return by_id[label+"_"+owner]["roots"]

        def square(r, c):
            return [r if owner == "white" else 7-r, c]

        def moves(t):
            return [e["data"]["to"] for e in t["events"] if e["kind"] == "autonomous_entity_moved"]

        def effects(t):
            return [e["coordinate"] for e in t["state"]["position"]["tile_effects"]]

        for t in roots("replace"):
            a = t["command"]["action"]
            if a["kind"]:
                require(a["target"] in (square(2, 4), square(0, 7)), "Newer target was available")
                compare(["entity_10", "entity_1000"], t["state"]["entity_order"])
            else:
                compare(["entity_9", "entity_10"], [e["data"]["entity_id"] for e in t["events"]
                                                     if e["kind"] == "autonomous_entity_moved"])
        compare([square(3, 3), square(2, 4)], moves(roots("tie")[0]))
        compare([square(5, 5)], moves(roots("detour")[0]))
        compare([square(4, 4), square(3, 4), square(2, 4)], moves(roots("chain")[0]))
        compare([], effects(roots("chain")[0]))
        mark, = roots("refresh")[0]["state"]["position"]["tile_effects"]
        compare((owner, "effect_50"), (mark["owner_color"], mark["id"]))
        passant, = [t for t in roots("passant") if t["command"]["action"]["target"] == square(2, 4)]
        compare([square(3, 4)], effects(passant))
        for t in roots("pass"):
            compare(enemy, t["state"]["position"]["current_turn"])
            require(any(e["kind"] == "turn_passed" for e in t["events"]), "Missing pass")
        for hp in (1, 2):
            path = [square(3, 3), square(4, 4)]
            step, = [t for t in roots(f"skitter{hp}") if t["command"]["action"]["path"] == path]
            board = step["state"]["position"]
            compare(hp == 1, board["battle"]["over"])
            compare(path[hp-1], board["last_move"]["to"])
        for name, kind in (("split", "split"), ("raise", "raise_dead"), ("held1", "engulf_release")):
            for t in roots(name):
                choice = t["state"]["choice"]
                compare((kind, enemy), (choice["kind"], choice["owner"]))
        for t in roots("held2"):
            entity = t["state"]["position"]["autonomous_entities"][0]
            compare((square(5, 4), 11), (entity["coordinate"], entity["custom"]["next_move_turn"]))
        compare(0, sum("answers" in t for t in roots("before_promotion")))
        prompt, = [t for t in roots("promote") if "answers" in t]
        compare(4, len(prompt["answers"]))
        chase, = prompt["state"]["position"]["autonomous_entities"]
        for answer in prompt["answers"]:
            board = answer["state"]["position"]
            new, = [p for p in board["pieces"] if p["coordinate"] == square(7, 1)]
            compare(answer["command"]["option"], new["type"])
            compare([dict(chase, target_piece_id=new["id"])], board["autonomous_entities"])
    return {row["id"]: summarize(row) for row in results}


def check_live(rows):
    compare([(owner, option) for owner in ("white","black") for option in ("queen","rook","bishop","knight")],
            [(r["owner"], r["promotion"]) for r in rows])
    for row in rows:
        for key in ("loaded","summoned","moved","preserved","settled","imported","reloaded","hit"):
            compare(True, row[key], key)
        require(row["target"] != row["promoted_id"], "Expected a fresh promotion ID")
        compare(row["owner"], row["turn"])
        compare([], row["errors"])
        compare([row["promoted_id"]], row["presented"])
        compare(row["presented"], row["chasing"])
        compare(False, row["eligible_again"])
        compare((6, 6, 5, 0), tuple(row[k] for k in ("replies","after_reload","wait_moves","mismatches")))

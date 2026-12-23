"""Mirror the important edge cases of the native pilot using fresh public boards."""
from dupre_native_controls import position, targeted, unit
from dupre_supplement import require


def shot(side, turn, at, name="entity_999"):
    return dict(type="arc_mortar", owner_color=side, coordinate=at, id=name,
                source_piece_id="", target_piece_id="", custom=dict(landing_turn=turn))


def cases():
    src = {t["id"]:t for t in targeted()}
    rows = []
    for side, enemy, home in (("white", "black", 7), ("black", "white", 0)):
        def add(name, units, moves, hazard=None, disabled=False):
            p = position(side, units, disabled=disabled)
            if hazard:
                p["autonomous_entities"] = [hazard]
            rows.append(dict(id=side+"_"+name, position=p, moves=moves.split()))

        rank = str(8-home)
        castles = [f"e{rank}c{rank}", f"e{rank}g{rank}"]
        rows.append(dict(src[side+"_castle"], moves=castles))
        rows.append(dict(src[side+"_passant"], moves=["d5e6" if home else "d4e3"]))
        rows.append(dict(src[side+"_unmoved"], moves=["d5d7" if home else "d4d2"]))
        king = unit("classic_king", side, home, 4)
        rival = unit("classic_king", enemy, 7-home, 4)
        rook = unit("rook", side, 4, 0, attack_power=2)
        knight = unit("knight", enemy, 4, 3)
        add("wound", [king, rival, rook, dict(knight, max_hp=3, current_hp=3)], "a4d4")
        add("capture", [king, rival, rook, dict(knight, max_hp=3, current_hp=2)], "a4d4")
        add("enemy_choice", [king, dict(rival, type="necromancer_king"), rook, knight], "a4d4")
        kings = [dict(k, type="necromancer_king") for k in (king, rival)]
        add("duo", kings+[rook, knight], "a4d4")
        blockers = [unit("pawn", side, x, y) for x in (3, 4, 5) for y in (2, 3, 4)
                    if (x, y) not in ((4, 2), (4, 3))]
        add("duo_last", kings[::-1]+[rook, knight]+blockers, "a4d4")
        add("passes", [dict(k, stunned=True) for k in (king, rival)] +
            [unit("bone_pawn", side, 1 if home else 6, 0)], "a7a8" if home else "a2a1")
        cannon = dict(king, type="cannon_king", coordinate=[3, 3])
        add("launch", [cannon, rival, knight], "@d5a8 @d5d4", shot(side, 13, [1, 1]))
        add("disabled", [dict(cannon, current_cooldown=2), rival], "@d5c6", disabled=True)
        add("summon", [dict(king, type="necromancer_king"), rival,
                       unit("knight", side, 3, 1)], f"@e{rank}c5")
        add("double_impact", [dict(king, coordinate=[3, 3]), dict(rival, coordinate=[3, 4]), rook],
            "a4b4", shot(enemy, 11 if home else 12, [3, 3]))
        add("pass_impact", [king, dict(rival, stunned=True, stun_timer=2), rook],
            "a4b4", shot(side, 12, [0 if home else 6, 4]))
    return rows


def confirm(rows):
    for row in rows:
        tag = row["id"].split("_", 1)[1]
        sample = row["samples"][0]
        side = sample["state"]["position"]["current_turn"]
        enemy = "white" if side=="black" else "black"
        for step in sample["steps"]:
            events = [e["kind"] for e in step["events"]]
            pos = step["state"]["position"]
            winner = pos["battle"]["result"]
            if tag=="castle":
                require("pieces_castled" in events and events.count("piece_landed")==2, tag)
            if tag=="passant":
                event = next(e["data"] for e in step["events"] if e["kind"]=="piece_captured")
                require(event["captured_at"]!=event["to"], tag)
            if tag=="unmoved":
                move = step["state"]["last_move"]
                require(abs(move["to"][0]-move["from"][0])==2, tag)
            if tag=="wound":
                require("piece_damaged" in events and "piece_landed" not in events, tag)
            if tag=="capture":
                require("piece_captured" in events and "piece_landed" in events, tag)
            if tag=="enemy_choice":
                require(step["state"]["choice"]["owner"]==enemy and len(step["answers"])==8, tag)
                for child in step["answers"]:
                    pawn = next(p for p in child["state"]["position"]["pieces"] if p["type"]=="bone_pawn")
                    require(pawn["stunned"] and pawn["stun_timer"]==1 and pawn["color"]==enemy, tag)
            if tag in ("duo", "duo_last"):
                ch = step["state"]["choice"]
                require(ch["owner"]==enemy and len(step["state"]["queue"])==1, tag)
                require(ch["sequence"]==(2 if tag=="duo" else 1), tag+" queue order")
                if tag=="duo_last":
                    require(len(step["answers"])==1 and step["answers"][0]["status"]=="completed", tag)
                    finished = [e["data"]["resolved"] for e in step["answers"][0]["events"]
                                if e["kind"]=="reaction_finished"]
                    require(finished==[True, False], tag+" exhausted square")
                else:
                    require(len(step["answers"])==8, tag)
                    for child in step["answers"]:
                        next_choice = child["state"]["choice"]
                        require(next_choice["owner"]==side and len(child["answers"])==7 and
                                child["command"]["option"] not in next_choice["options"], tag+" remaining squares")
            if tag=="passes":
                require(events.count("turn_passed")==6 and winner=="draw", tag)
            if tag=="launch":
                require(len(pos["autonomous_entities"])==2 and "cooldown_scheduled" in events, tag)
            if tag=="disabled":
                require("cooldown_ready" in events and "cooldown_scheduled" not in events, tag)
            if tag=="summon":
                require("piece_summoned" in events and "piece_stunned" not in events, tag)
            if tag=="double_impact":
                require(winner=="draw" and events.count("piece_destroyed")==2, tag)
            if tag=="pass_impact":
                require(winner==side and events.index("turn_passed")<events.index("arc_mortar_impact"), tag)

"""Deterministic move-generation probes, independent of recordings and move preferences."""
from copy import deepcopy
from random import Random

from dupre_supplement import require

SEED = 3120621
KINGS = ("classic_king", "cannon_king", "necromancer_king")
UNITS = ("pawn", "bone_pawn", "knight", "bishop", "rook", "queen")


def unit(kind, side, r, c, **fields):
    piece = dict(type=kind, color=side, coordinate=[r, c], id=f"{side}_{kind}_{r}{c}",
                 max_hp=1, current_hp=1, attack_power=1, has_moved=False, stunned=False,
                 stun_timer=0, current_cooldown=0, cooldown_reset_pending=False,
                 initial_cooldown_turn_pending=False, granted_movement_types=[], custom={})
    return dict(piece, **fields)


def position(side, pieces, disabled=False, history=None):
    return dict(schema="crpg_chess_position", version=5, current_turn=side, pieces=pieces,
                board=dict(rows=8, columns=8, type="default"), last_move=history,
                rules=dict(active_ability_cooldowns_disabled=disabled),
                battle=dict(over=False, result="", defeated_king_colors=[]),
                next_state_id=1000, global_turn_number=11, tile_effects=[], autonomous_entities=[],
                lunacy=dict(white=0, black=0, socratic_turns=dict(white=0, black=0)),
                random_states=dict(archer_volley="-9223372036854775808", lunacy="0",
                                   wraith_curse_mark="9223372036854775807"))


def targeted():
    cases = []
    for side, enemy, back in (("white", "black", 7), ("black", "white", 0)):
        def add(label, pieces, *, disabled=False, history=None, **extra):
            cases.append(dict(id=side+"_"+label, position=position(side, pieces, disabled, history), **extra))

        king = unit("classic_king", side, back, 4, id="Dupré ♔")
        rival = unit("classic_king", enemy, 7-back, 4)
        rooks = [unit("rook", side, back, file) for file in (0, 7)]
        add("castle", rooks+[king, rival, unit("rook", enemy, 7-back, 5)])
        add("blocked", [king, rival, unit("bishop", side, back, 1), rooks[0], dict(rooks[1], has_moved=True)])
        add("stunned", [dict(king, stunned=True, stun_timer=1), rival])
        r = 3 if side == "white" else 4
        pawn = unit("pawn", side, r, 3, has_moved=True)
        victim = unit("pawn", enemy, r, 4, has_moved=True)
        history = {"piece_type":"pawn", "piece_color":enemy, "to":[r, 4], "from":[1 if r == 3 else 6, 4]}
        army = [rival, pawn, king, victim]
        add("passant", army, history=history)
        add("stale", army, history=history, history_id="former_pawn")
        add("bone", [rival, dict(pawn, type="bone_pawn"), king, victim], history=history)
        add("unmoved", [rival, dict(pawn, has_moved=False), king])
        cannon = unit("cannon_king", side, 3, 3)
        add("center", [cannon, rival])
        add("corner", [dict(cannon, coordinate=[back, 7]), rival])
        add("reset", [dict(cannon, cooldown_reset_pending=True), rival])
        add("disabled", [dict(cannon, current_cooldown=3), rival], disabled=True)
        add("initial", [dict(cannon, initial_cooldown_turn_pending=True), rival])
        necro = unit("necromancer_king", side, back, 4)
        add("home", [necro, rival])
        add("file_h", [necro, rival, unit("pawn", side, 3, 7)])
        add("file_g", [necro, rival, unit("pawn", side, 3, 6)])
    return cases


def synthetic(count=256):
    rng = Random(SEED)
    result = []
    for i in range(count):
        cells = rng.sample(range(64), rng.randint(2, 40))
        units = []
        for j, sq in enumerate(cells):
            who = ("white", "black")[j if j < 2 else rng.randrange(2)]
            kind = rng.choice(KINGS if j < 2 else UNITS)
            hp = rng.randint(1, 5)
            stun = rng.choice([0, 0, 0, 0, 1, 2])
            cooldown = rng.choice([0, 0, 0, 1, 3]) if j < 2 else 0
            units.append(unit(kind, who, *divmod(sq, 8), max_hp=hp, current_hp=rng.randint(int(j < 2), hp),
                              stunned=bool(stun), stun_timer=stun, has_moved=bool(rng.getrandbits(1)),
                              current_cooldown=cooldown, cooldown_reset_pending=j < 2 and not cooldown
                              and rng.random() < 0.1, attack_power=rng.randint(1, 3)))
        rng.shuffle(units)
        result.append(dict(id=f"generated_{i}", position=position(("white", "black")[i%2], units, i%11 == 0)))
    return result


def confirm_probes(rows):
    """Make sure the controls actually exercise both sides of each rule."""
    for r in rows:
        if r["id"].startswith("generated_"):
            continue
        side, tag = r["id"].split("_", 1)
        back = 7 if side == "white" else 0
        rank = 3 if side == "white" else 4
        ahead = -1 if side == "white" else 1
        moves = [(a["from"], a["target"]) for a in r["actions"] if not a["kind"]]
        powers = [a for a in r["actions"] if a["kind"]]
        require(r["state"]["position"]["random_states"] == position(side, [])["random_states"], "RNG precision")
        if tag in ("castle", "blocked"):
            for file in (2, 6):
                require((([back, 4], [back, file]) in moves) == (tag == "castle"), r["id"])
        if tag == "stunned":
            require(not r["actions"], r["id"])
        if tag in ("passant", "stale", "bone"):
            require((([rank, 3], [rank+ahead, 4]) in moves) == (tag == "passant"), r["id"])
        if tag == "unmoved":
            require(([rank, 3], [rank+ahead*2, 3]) in moves, r["id"])
        expected = dict(center=49, corner=25 if back else 30, reset=0, disabled=49, initial=49,
                        home=0 if back else 7, file_h=38 if back else 7, file_g=38 if back else 30)
        require(len(powers) == expected.get(tag, 0), f"{r['id']} has {len(powers)} targets")


def invalid_inputs(states):
    """Each test changes one aspect of a known supported state."""
    plain = states[0]
    shot = next(s for s in states if s["position"]["autonomous_entities"])
    prompt = next(s for s in states if s["choice"] and s["choice"]["kind"] == "raise_dead")
    cases = {}

    def change(label, path, value, base=plain):
        copy = deepcopy(base)
        target = copy
        for k in path[:-1]:
            target = target[k]
        target[path[-1]] = value
        cases[label] = dict(state=copy, commands=[])

    pieces = plain["position"]["pieces"]
    for name, value in (("type", "checker"), ("id", ""), ("color", "red"), ("coordinate", [8, 0]),
                        ("max_hp", 0), ("current_hp", 256), ("attack_power", 1.5), ("stunned", 1),
                        ("stun_timer", -1), ("current_cooldown", 3), ("custom", {"unknown":True}),
                        ("granted_movement_types", ["rook"])):
        change(name, ["position", "pieces", 0, name], value)
    change("duplicate_id", ["position", "pieces", 1, "id"], pieces[0]["id"])
    change("overlap", ["position", "pieces", 1, "coordinate"], pieces[0]["coordinate"])
    change("order", ["piece_order", 0], "lost")
    change("order_repeat", ["piece_order", 1], plain["piece_order"][0])
    change("fool", ["fool"], {"white":0})
    change("queue", ["queue"], [{}])
    change("board", ["position", "board", "rows"], 10)
    change("id_counter", ["position", "next_state_id"], 1)
    change("schema", ["position", "version"], 6)
    change("tiles", ["position", "tile_effects"], [{}])
    change("chance", ["position", "lunacy", "black"], 1)
    change("stream_type", ["position", "random_states", "lunacy"], 12)
    change("stream_range", ["position", "random_states", "lunacy"], "9223372036854775808")
    change("effect", ["position", "autonomous_entities", 0, "type"], "wraith", shot)
    change("anchor", ["position", "autonomous_entities", 0, "coordinate"], [7, 7], shot)
    change("excess", ["position", "autonomous_entities"], shot["position"]["autonomous_entities"]*9, shot)
    change("owner", ["choice", "owner"], "black", prompt)
    change("options", ["choice", "options"], prompt["choice"]["options"][:-1], prompt)
    change("prompt", ["choice", "kind"], "engulf_release", prompt)
    change("history", ["last_move", "piece_color"], "white", plain)
    return cases


def submissions(states, lists):
    """Mutate one component at a time after native enumeration has been checked."""
    tasks, answers = [], []
    for state, actions in zip(states, lists):
        commands, accepted = [], []
        for kind in (0, 1):
            action = next((a for a in actions if a["kind"] == kind), None)
            if not action:
                continue
            target = action["target"]
            wrong_path = [target] if kind else []
            enemy = "black" if action["color"] == "white" else "white"
            altered = [dict(action, piece_id="missing"), dict(action, color=enemy),
                       dict(action, path=wrong_path), dict(action, path=[target, target]),
                       dict(action, path=[action["from"]]), dict(action, kind=1-kind),
                       dict(action, kind=2), dict(action, target=[-1, 0])]
            other = next((a for a in actions if a["piece_id"] != action["piece_id"]), None)
            if other:
                altered += [dict(action, piece_id=other["piece_id"]), dict(action, **{"from":other["from"]})]
            require(all(a not in actions for a in altered), "Mutation remained legal")
            commands += [action, *altered]
            accepted += [True]+[False]*len(altered)
        if not actions:
            # Deliberately submit a move while a prompt or terminal blocks play.
            commands.append(lists[0][0])
            accepted.append(False)
        tasks.append(dict(state=state, commands=commands))
        answers.append(accepted)
    return tasks, answers

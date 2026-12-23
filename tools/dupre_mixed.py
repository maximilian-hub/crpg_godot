"""Synthetic turn-entry tests. No private recordings or opening preferences."""
from copy import deepcopy

from dupre_handoff import ROOT as HANDOFF, chains, delayed
from dupre_native_controls import unit
from dupre_native_slime import cargo
from dupre_settlement_controls import shot

ROOT = HANDOFF.parent/"mixed"


def reverse_hit(p):
    # The original row mirror puts Slime first in BOTH Black fixtures.
    # Move the victim to the top-left corner of the Black impact.
    q = deepcopy(p)
    victim, = [u for u in q["pieces"] if u["type"]=="knight"]
    victim.update(coordinate=[0,4])
    q["pieces"].sort(key=lambda u:u["coordinate"])
    return q


def immediate():
    rows = [row for row in chains() if row["id"].startswith("mixed")]
    source, = [t for t in rows if t["id"]=="mixed_last.black"]
    return rows+[dict(source,id="mixed_before.black",position=reverse_hit(source["position"]))]


def later():
    starts = delayed()
    starts["delayed.mixed_before.black"] = reverse_hit(starts["delayed.mixed_last.black"])
    return starts


def pinned():
    """Prevent Slime from evading the blast. Only the distant pawn can move."""
    rows = immediate()
    for row in rows:
        row["id"] = "pinned."+row["id"]
        p = row["position"]
        for u in p["pieces"]:
            if u["color"] == p["current_turn"] and u["coordinate"] != row["start"]:
                u.update(stunned=True, stun_timer=2)
    return rows


def positions():
    return {**{t["id"]:t["position"] for t in immediate()}, **later(),
            **{t["id"]:t["position"] for t in pinned()}}


def boundaries():
    rows = []
    for row in immediate():
        if not row["id"].startswith("mixed_first"):
            continue
        side = row["position"]["current_turn"]
        enemy = "black" if side == "white" else "white"

        def sq(r,c):
            return [r if side == "white" else 7-r, c]

        def add(name):
            case = dict(deepcopy(row),id=name+"."+side)
            rows.append(case)
            return case, {tuple(u["coordinate"]):u for u in case["position"]["pieces"]}

        # Three Raise Dead calls, equal priority, queued around the Slime hit.
        case,army = add("triple")
        army[tuple(sq(5,4))].update(type="bishop")
        case["position"]["pieces"].append(unit("rook",enemy,*sq(6,5)))
        # Keep the tree small while still allowing some divergent placements.
        for r,c in ((4,3),(4,4),(4,5),(4,6),(5,6),(6,6),(7,6)):
            case["position"]["pieces"].append(unit("pawn",side,*sq(r,c)))

        # Exactly two vacancies remain after impact. Split consumes the
        # death square and the last neighbor before Raise Dead gets a turn.
        case,army = add("blocked")
        army[tuple(sq(5,5))].update(type="queen")
        for r,c in ((4,4),(4,5),(4,6),(5,6),(6,6),(7,4)):
            case["position"]["pieces"].append(unit("pawn",side,*sq(r,c)))
        army[tuple(sq(5,4))].update(max_hp=2,current_hp=2)

        # Two successive impacts can queue Split twice on the same caller.
        case,army = add("repeat")
        blast = case["position"]["autonomous_entities"]
        blast.append(dict(blast[0],id="entity_998"))

        # A king dies after both calls have been queued. Neither may fire.
        case,army = add("terminal")
        army[tuple(sq(0,0))].update(coordinate=sq(6,5),current_hp=1)

        if side == "black":
            case["position"]["autonomous_entities"][0]["coordinate"] = [0,4]
            army[tuple(sq(5,5))].update(coordinate=[0,4])

        # This time the Necromancer acts and the newly active Slime owes
        # a release. Its hostile cargo can promote after both reactions.
        case,army = add("release")
        case.update(start=sq(0,0),target=sq(0,1))
        case["position"]["current_turn"] = enemy
        case["position"]["autonomous_entities"][0]["owner_color"] = side
        held = unit("pawn",enemy,*sq(6,4),id="held_pawn")
        army[tuple(sq(6,4))].update(custom=cargo(held,1),current_cooldown=3)

        # A promotion replaces the original action context before the hit.
        case,army = add("promote")
        army[tuple(sq(0,0))].update(coordinate=sq(0,2))
        army[tuple(sq(6,0))].update(coordinate=sq(1,0))
        case.update(start=sq(1,0),target=sq(0,0))

    for t in rows:
        t["position"]["pieces"].sort(key=lambda u:u["coordinate"])
    return rows


def overflow():
    """Eight overlapping blasts on a surviving king plus one casualty."""
    row = immediate()[0]
    p = row["position"]
    for u in p["pieces"]:
        if u["type"] == "slime_king":
            u.update(max_hp=10,current_hp=10)
    p["autonomous_entities"] = [shot("black",11,[5,4],"entity_"+str(900+i)) for i in range(8)]
    return dict(row,id="overflow")


def overlapping():
    # After the same forced pawn move, both casualties compete for the
    # same Raise Dead squares. Lexical order differs from insertion order.
    p = pinned()[0]["position"]
    p["pieces"].append(unit("bishop","black",6,5))
    p["pieces"].sort(key=lambda u:u["coordinate"])
    p["autonomous_entities"].append(shot("black",11,[6,5],"entity_998"))
    return {"impact.insertion":p, "impact.sorted":dict(p,autonomous_entities=p["autonomous_entities"][::-1])}

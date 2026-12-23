"""Authored handoff tests for the offline Slime worker. No saved matches."""
from copy import deepcopy
from dupre_native_controls import unit, position
from dupre_native_slime import ROOT as SLIME, controls as slime_boards
from dupre_settlement_controls import shot

ROOT = SLIME.parent/"handoff"


def automatic():
    """Trigger reactions from the other side. Change control after the CPU sees its prompt."""
    old = {r["id"]:r["position"] for r in slime_boards()}
    rows = []
    for side,enemy in (("white","black"),("black","white")):
        def square(r,c):
            return [r if side=="white" else 7-r,c]

        def add(kind,p,start,target,picks):
            for when in range(1,picks+1):
                for fault in ("cancel","manual","disable","brain","seed","exit","side","normal"):
                    if when>1 and fault=="normal": continue
                    rows.append(dict(id=f"{kind}.{side}.{when}.{fault}",owner=side,position=p,kind=kind,
                                     start=start,target=target,picks=picks,when=when,fault=fault))

        add("split",old["split_"+side],square(4,7),square(4,4),2)
        held = deepcopy(old["release_"+side])
        slime, = [u for u in held["pieces"] if u["type"]=="slime_king"]
        slime["custom"]["engulfed_piece"]["type"] = "rook"
        add("engulf_release",held,square(0,0),square(0,1),1)
        p = position(enemy,[unit("classic_king",enemy,*square(0,0)),
                            unit("necromancer_king",side,*square(7,7)),
                            unit("knight",side,*square(4,4)),unit("rook",enemy,*square(4,7))])
        add("raise_dead",p,square(4,7),square(4,4),1)
    return rows


def chains():
    """Mirrored multi-prompt positions. Some hazards are synthetic editor states."""
    from dupre_native_slime import cargo
    rows = []
    for side,enemy in (("white","black"),("black","white")):
        def sq(r,c):
            return [r if side=="white" else 7-r,c]

        def piece(kind,color,r,c,hp=1,**fields):
            return unit(kind,color,*sq(r,c),max_hp=hp,current_hp=hp,has_moved=True,**fields)

        def add(label,actor,army,start,to,blast=None):
            p = position(actor,sorted(army,key=lambda x:x["coordinate"]))
            if blast:
                # The upper-left anchor of a mirrored 2x2 square moves by one row.
                r,c = blast
                p["autonomous_entities"] = [shot(enemy,11,[r if side=="white" else 6-r,c])]
            rows.append(dict(id=label+"."+side,position=p,start=sq(*start),target=sq(*to)))

        far = piece("classic_king",enemy,0,0,3)
        slime = piece("slime_king",side,6,4,4,custom=cargo())
        walls = [piece("pawn",side,r,c) for r,c in ((5,3),(5,4),(6,3),(7,3),(7,5))]
        hit = piece("rook",enemy,6,7)
        for name,color in (("hostile",enemy),("ally",side)):
            loaded = dict(slime,custom=cargo(piece("pawn",color,6,4),1),current_cooldown=3)
            add(name,enemy,[loaded,far,hit,*walls],(6,7),(6,4))
        # A capture landing on the last rank is followed by one or two Raise Dead prompts.
        necro = piece("necromancer_king",side,7,7,4,current_cooldown=3)
        for name,king in (("single",far),("dual",piece("necromancer_king",enemy,0,0,4,current_cooldown=3))):
            add(name,side,[king,necro,piece("pawn",side,1,2),piece("rook",enemy,0,3)],(1,2),(0,3))
        # A mortar hits the Slime on the Cannon King's turn. Add a victim and
        # a Necromancer for the unsupported case with two kinds of reaction.
        pawn = piece("pawn",side,6,0)
        cannon = piece("cannon_king",enemy,0,0,4,current_cooldown=5,custom=dict(scheduled_arc_cooldown=4))
        carrying = dict(slime,custom=cargo(piece("knight",side,6,4),1),current_cooldown=3)
        add("impact",side,[carrying,pawn,cannon],(6,0),(5,0),(5,4))
        other = piece("necromancer_king",enemy,0,0,4,current_cooldown=5)
        for name,start in (("mixed_first",5),("mixed_last",6)):
            victim = piece("knight",enemy,start,5)
            add(name,side,[slime,pawn,other,victim,*walls],(6,0),(5,0),(start,4))
    return rows


def delayed():
    """Keep both targets inside the blast through the first turn."""
    starts = {}
    for row in chains():
        if not row["id"].startswith("mixed"): continue
        p = deepcopy(row["position"])
        p["current_turn"] = "black" if p["current_turn"]=="white" else "white"
        p["autonomous_entities"][0]["custom"]["landing_turn"] = 12
        for u in p["pieces"]:
            if u["type"]=="slime_king":
                held = unit("knight",u["color"],*u["coordinate"],id="held_knight")
                u.update(custom=dict(engulf_turns_remaining=2,engulfed_piece=held),current_cooldown=3)
            elif u["type"]=="knight":
                u.update(stunned=True,stun_timer=2)
        starts["delayed."+row["id"]] = p
    return starts


def lifecycle(boards,inventory,exe):
    from dupre_native_worker import controls
    original,missing = controls(boards,inventory,exe)
    source = {r["id"]:r["position"] for r in inventory}
    cases = chains()
    rows = []
    for test in original:
        if test["fault"]=="unsupported":
            # The original worker used slime27 as its unsupported example.
            test = dict(test,id="unsupported.wraith42",position=source["wraith42"])
        rows.append(test)
    for fault in ("cancel","replace","restart","auto_cancel"):
        rows.append(dict(id=fault+".slime27",fault=fault,position=source["slime27"],ms=7000))
    for name,p in delayed().items():
        rows.append(dict(id=name,fault="descendant",position=p,ms=7000))
    for t in cases:
        if t["id"].startswith("mixed"):
            rows.append(dict(id=t["id"],fault="mixed",position=t["position"],ms=7000))
        if t["id"].startswith("single"):
            for build in ("before","after"):
                for fault in ("cancel","manual","disable","brain","seed","side","exit"):
                    rows.append(dict(id=t["id"]+"."+build+"."+fault,fault="manual_raise",
                                     old=build=="before",change=fault,position=t["position"],ms=7000))
    missing.append(dict(id="missing.slime27",fault="missing",position=source["slime27"],ms=7000))
    # The active unload must be last in its process.
    return sorted(rows,key=lambda r:r["fault"]=="unload"),missing


def own_pawns():
    from dupre_native_coverage import request
    tasks = []
    for t in slime_boards():
        if not t["id"].startswith("ally_"): continue
        side = t["id"].split("_")[1]
        p = t["position"]
        tasks.append(request("allied_forced."+side,p,ms=7000))
        # Leave only last-rank release squares open. The other side's king
        # is far away, and the carrier has no other friendly piece on board.
        walls = [unit("pawn",p["current_turn"],r if side=="white" else 7-r,c,has_moved=True)
                 for r,c in ((1,3),(1,5),(2,3),(2,4),(2,5))]
        army = sorted(p["pieces"]+walls,key=lambda piece:piece["coordinate"])
        tasks.append(request("allied_spit."+side,dict(p,current_turn=side,pieces=army),ms=7000))
    return tasks

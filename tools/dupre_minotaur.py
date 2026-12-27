"""Public, mirrored conformance positions for Charge and Retaliating Rage."""
from random import Random

from build_dupre_engine import ROOT as ENGINE
from dupre_native_controls import position, unit
from dupre_native_slime import cargo
from dupre_settlement_controls import shot

ROOT = ENGINE/"minotaur"


def controls():
    rows = []
    for side,enemy in (("white","black"),("black","white")):
        def at(r,c): return [r if side=="white" else 7-r,c]

        def make(kind,color,r,c,hp=1,**attrs):
            return unit(kind,color,*at(r,c),max_hp=hp,current_hp=hp,**attrs)

        def add(name,*pieces,actor=side,shots=(),disabled=False):
            army = sorted(pieces,key=lambda p:p["coordinate"])
            state = position(actor,army,disabled=disabled)
            state["autonomous_entities"] = list(shots)
            rows.append(dict(id=name+"."+side,position=state,lines={}))

        def missile(owner,r,c,name="entity_900"):
            return shot(owner,11,[r if side=="white" else 6-r,c],name)

        hero = make("minotaur_king",side,4,3,4)
        other = make("classic_king",enemy,0,7,3,has_moved=True)
        bruiser = make("minotaur_king",enemy,0,3,5)
        rook = make("rook",enemy,4,0)
        bridge = make("knight",side,4,6)
        pawn = make("pawn",side,6,0,has_moved=True)
        cold = dict(stunned=True,stun_timer=8)
        add("clear",hero,other)
        add("near",hero,other,make("pawn",enemy,2,3),make("pawn",side,5,3),
            make("pawn",side,4,5),make("pawn",enemy,4,2))
        add("collide",hero,other,rook,bridge,make("bishop",enemy,0,3,3),
            dict(make("rook",side,7,3,4),current_hp=1))
        add("lethal",hero,dict(other,coordinate=at(4,7),current_hp=2))
        add("ready",dict(hero,current_cooldown=3),other)
        add("disabled",dict(hero,current_cooldown=3),other,disabled=True)
        add("wall",make("minotaur_king",side,2,2,3),other)
        add("mirror",hero,bruiser,make("pawn",enemy,1,4),make("knight",side,0,4))
        add("stunned",hero,dict(bruiser,**cold))
        # Same lane. A nonlethal hit can be a win through retaliation, or
        # an immediate loss if the attacker lacks the health to trade blows.
        add("trap",dict(hero,current_hp=2),bruiser)
        add("chain",hero,bruiser)
        add("mutual",dict(hero,current_hp=1),make("minotaur_king",enemy,4,4,1),
            make("pawn",enemy,1,2),actor=enemy,shots=[missile(side,4,3)])
        add("overlap",hero,make("minotaur_king",enemy,4,4,5),make("pawn",enemy,1,5),
            actor=enemy,shots=[missile(side,4,3),missile(side,4,3,"entity_901")])
        add("blast",hero,dict(other,coordinate=at(4,7)),shots=[missile(enemy,4,6)])
        add("crowd",hero,other,rook,*(make("pawn",enemy if c%2 else side,r,c) for r,c in
            ((3,2),(3,3),(3,4),(4,4),(5,2),(5,3),(5,4))),actor=enemy)
        add("suppress",dict(hero,**cold),other,rook,actor=enemy)
        add("damage",hero,other,rook,make("knight",enemy,3,2),make("bishop",side,5,2),actor=enemy)
        add("spike",hero,make("arakne_king",enemy,4,4,3),make("pawn",side,3,4),actor=enemy)
        add("grave",hero,make("necromancer_king",enemy,0,7,3),rook,bridge)
        add("pickup",hero,make("necromancer_king",enemy,0,7,3),rook,
            make("bishop",side,3,4),make("knight",enemy,5,4),actor=enemy)
        add("gel",hero,make("slime_king",enemy,4,4,4,custom=cargo()),rook,actor=enemy)
        # An incoming mortar can queue both a manual and an automatic
        # reaction. The automatic reaction must run first even if it was
        # enqueued later, and its damage can add a second manual response.
        fixed = make("minotaur_king",side,7,7,4,**cold)
        fixed["stun_timer"] = 1
        for label,rival in (("wave",make("slime_king",enemy,7,6,4,custom=cargo(),**cold)),
                            ("raise",make("necromancer_king",enemy,0,7,4,**cold))):
            add(label,fixed,rival,pawn,make("knight",enemy,6,7,1,**cold),shots=[missile(side,6,6)])
        # The mortar damages the just-recovered king on a forced pass.
        # Its automatic reaction can kill the opposing king before play resumes.
        add("pass_win",fixed,make("classic_king",enemy,7,6,2,**cold),pawn,shots=[missile(side,6,6)])
        add("pass_both",dict(fixed,current_hp=1),make("classic_king",enemy,7,6,1,**cold),
            pawn,shots=[missile(side,6,6)])
        add("impact",hero,other,make("pawn",enemy,1,1),actor=enemy,shots=[missile(side,4,3)])
        add("duel",hero,make("minotaur_king",enemy,4,4,3),make("pawn",enemy,1,2),
            actor=enemy,shots=[missile(side,4,3)])
        caster = make("wraith_king",enemy,0,7,4)
        def chase(r,c):
            return dict(type="wraith",coordinate=at(r,c),id="entity_82",owner_color=enemy,
                        source_piece_id=caster["id"],target_piece_id=hero["id"],custom=dict(next_move_turn=11))
        add("chase",hero,caster,make("pawn",enemy,1,5),actor=enemy,shots=[chase(3,3)])
        add("contact",hero,caster,rook,shots=[chase(4,0)])
        add("contact_loss",dict(hero,current_hp=1),caster,rook,shots=[chase(4,0)])
        add("contact_wall",hero,caster,shots=[chase(4,7)])
        add("contact_short",hero,caster,make("bishop",enemy,4,0,3),shots=[chase(4,1)])
        # Contact causes collateral damage to a one-HP Wraith King.
        add("contact_win",hero,dict(caster,coordinate=at(3,0),current_hp=1),rook,shots=[chase(4,0)])
        add("pass_chase",hero,dict(caster,**cold),pawn,shots=[chase(3,3)])
        add("pass_end",hero,dict(caster,coordinate=at(3,4),current_hp=1,**cold),pawn,shots=[chase(3,3)])
        add("pending",dict(hero,cooldown_reset_pending=True),other)
    return rows


KINDS = ("classic","cannon","quarterly_initiative","arakne","necromancer","slime","wraith","minotaur")
SEED = 23122026


def pairs():
    return [(a,b) for a in KINDS for b in KINDS if "minotaur" in (a,b)]


def generated():
    """Every pairing, each army to act, on sparse and busier positions.
    Exercise low health, cooldown, unusual powers and crowded rage chains."""
    rng = Random(SEED)
    cases = []
    for i,(white,black) in enumerate(pairs()):
        for j in range(4):
            cells = iter(rng.sample(range(64),6 if j<2 else 14))
            sides = ("white","black")
            def make(kind,color,health,power,**fields):
                return unit(kind,color,*divmod(next(cells),8),has_moved=True,
                            max_hp=health,current_hp=rng.randint(1,health),attack_power=power,**fields)
            army = []
            for kind,color in zip((white,black),sides):
                army.append(make(kind+"_king",color,rng.randint(2,5),rng.randint(1,2),
                                 current_cooldown=1 if j==3 else 0,
                                 custom=cargo() if kind=="slime" else {}))
            for n in range(4 if j<2 else 12):
                kind = rng.choice(("knight","bishop","rook","queen","pawn","bone_pawn"))
                army.append(make(kind,sides[n%2],rng.choice((1,1,1,2)),rng.randint(1,2)))
            army.sort(key=lambda p:p["coordinate"])
            cases.append(dict(id=f"mix.{i}.{j}",position=position(sides[j%2],army,disabled=j==2),lines={}))
    return cases

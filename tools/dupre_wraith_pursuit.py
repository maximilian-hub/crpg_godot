"""Paired Wraith settlement controls. No player, recordings or private match seeds."""
from copy import deepcopy

from dupre_native_controls import position, unit
from dupre_native_slime import cargo
from dupre_settlement_controls import shot
from dupre_wraith_targets import ROOT as TARGETS, extra

ROOT = TARGETS.parent/"pursuit"
PATCH = ROOT/"pursuit.patch"


def extended():
    rows = []
    stress = extra()
    for owner, enemy in (("white","black"),("black","white")):
        def at(row, col):
            return [row if owner == "white" else 7-row,col]

        def move(text):
            return text if owner == "white" else text.translate(str.maketrans("12345678","87654321"))

        def piece(kind, side, r, c, hp=1, **fields):
            return unit(kind,side,*at(r,c),max_hp=hp,current_hp=hp,**fields)

        source = piece("wraith_king",owner,7,4,4)
        rival = piece("classic_king",enemy,0,7,3)
        necro = piece("necromancer_king",enemy,0,7,4)
        slime = piece("slime_king",enemy,4,4,7,custom=cargo())

        def add(name, pieces, targets=(), *, actor=owner, lines=None):
            p = position(actor,sorted(pieces,key=lambda x:x["coordinate"]))
            for i,(target,r,c) in enumerate(targets):
                p["autonomous_entities"].append(dict(type="wraith",id=f"entity_{30-i}",
                    coordinate=at(r,c),owner_color=owner,source_piece_id=source["id"],
                    target_piece_id=target["id"],custom=dict(next_move_turn=11)))
            rows.append(dict(id=name+"."+owner, position=p, lines=lines or {}))
            return p

        # No imported entities, marks or clock edits. Let both armies move
        # until the new projectile reaches its target on its third activation.
        long = ["@e1e4"] + ["h8g8","e1f1","g8h8","f1e1"]*4 + ["h8g8","e1f1"]
        add("clock",[source,rival,piece("rook",enemy,4,4)],lines=dict(track=list(map(move,long))))
        pawn = piece("pawn",enemy,6,3,has_moved=True)
        promotion = dict(piece_id=pawn["id"],color=enemy,kind=0,target=at(7,3),path=[at(7,3)],
                         choices=[dict(kind="promotion",owner=enemy,option="queen")])
        promotion["from"] = pawn["coordinate"]
        add("promoted",[source,rival,pawn],lines=dict(track=[move("@e1d2"),promotion,
            *map(move,["e1f1","h8g8","f1g1","g8h8","g1h1"])]))

        # Multiple reactions can arrive after the primary action, or while
        # passing a turn with no legal move. The chooser can differ from
        # the player whose action is currently interrupted.
        stunned = dict(source,stunned=True,stun_timer=8)
        rook = piece("rook",enemy,2,4)
        knight = piece("knight",enemy,2,2)
        add("two_raises",[source,necro,rook,knight],[(rook,3,4),(knight,3,2)])
        # Exercise a second turn-entry interruption after resuming the
        # first, and a forced pass after an otherwise completed Raise.
        p = add("raise_entry",[source,necro,rook,knight],[(rook,3,4)])
        p["autonomous_entities"].append(shot(enemy,11,at(2,2)))
        add("raise_pass",[source,dict(necro,stunned=True,stun_timer=8),rook],[(rook,3,4)])
        add("pass_raise",[stunned,necro,rook],[(rook,3,4)],actor=enemy)
        add("pass_split",[stunned,slime],[(slime,5,4)],actor=enemy)
        add("held_loss",[source,dict(slime,current_hp=1,custom=cargo(rook,2))],
            [(slime,5,4),(rook,3,4)])
        neighbor = piece("pawn",enemy,4,5)
        add("engulf",[source,slime,neighbor],[(slime,4,5),(neighbor,4,5)],actor=enemy)
        add("engulf_loss",[source,dict(slime,current_hp=1),neighbor],
            [(neighbor,4,5),(slime,4,5)],actor=enemy)
        home = dict(slime,coordinate=at(6,3),custom=cargo(pawn,1))
        add("release",[source,home],[(pawn,7,3)])
        add("spit_promote",[source,home],[(pawn,7,3)],actor=enemy)
        king = dict(rival,coordinate=at(0,4))
        tower = piece("rook",enemy,0,7)
        add("castle_both",[source,king,tower],[(tower,0,5),(king,0,6)],actor=enemy)

        # Remove projectiles and earlier mortars from a full interleaved
        # array. Keep a later mortar and exercise all 64 marked squares.
        p = deepcopy(stress["both."+owner])
        for i,e in enumerate(p["autonomous_entities"]):
            if e["type"]=="arc_mortar":
                e["custom"]["landing_turn"] = 11 if i%2==0 else 20
                e["coordinate"] = at(2,0)
        rows.append(dict(id="interleaved."+owner,position=p,lines={}))

        # Killing the source must remove its marks in insertion order.
        p = add("cleanup",[dict(source,current_hp=1),rival,rook],[(rook,4,4)],actor=enemy)
        p["tile_effects"] = [dict(type="cursed_mark",id=f"effect_{40+i}",coordinate=at(4,c),
            owner_color=owner,source_piece_id=source["id"],custom={}) for i,c in enumerate((6,2,5))]
        p["autonomous_entities"].insert(0,shot(owner,20,at(3,1)))
    return rows


def stage(out):
    """Reuse the frozen generator sources without modifying historical builds."""
    from check_dupre_native import compare
    from dupre_supplement import read
    from dupre_wraith_targets import apply, fingerprint, previous

    src = previous(out)
    apply(src,TARGETS/"targets.patch")
    apply(src,TARGETS/"packing.patch")
    compare(read(TARGETS/"checks.json")["build"]["source"],fingerprint(src))
    apply(src,PATCH)
    return src


def build(godot, out):
    from check_dupre_native import compare
    from dupre_native_depth import compile_checks
    from dupre_supplement import read
    from dupre_wraith_targets import MIXED, REPLAY, SOURCES, compile_driver, fingerprint, libraries, previous

    old = out/"previous"
    old.mkdir()
    compare(read(MIXED)["build"]["compiler"],compile_checks(old,previous(old))[1])
    src = stage(out)
    report = dict(source=fingerprint(src),compiler=compile_checks(out,src)[1])
    for name, files in (("generator",SOURCES),("replay",REPLAY)):
        _, info = compile_driver(out,True,sources=[src/f.name for f in files],name=name)
        # Debug paths vary with the temporary directory.
        report[name] = {k:v for k,v in info.items() if k!="binary"}
    report["libraries"] = libraries(godot,out,src)
    return report

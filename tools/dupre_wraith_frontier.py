"""Offline tests of the native terminal witness and Wraith move ordering."""
from pathlib import Path

from dupre_native_controls import position, unit
from dupre_native_slime import cargo
from dupre_settlement_controls import shot
from dupre_wraith_pursuit import ROOT as PURSUIT

ROOT = PURSUIT.parent/"frontier"


def controls():
    rows = []
    for side, enemy in (("white","black"),("black","white")):
        def at(r,c):
            return [r if side=="white" else 7-r,c]

        def make(kind,color,r,c,hp=1,**fields):
            return unit(kind,color,*at(r,c),max_hp=hp,current_hp=hp,**fields)

        source = make("wraith_king",side,7,4,4)
        victim = make("classic_king",enemy,0,7)
        tower = make("rook",enemy,0,5,2)
        attacker = make("rook",side,0,2)
        bridge = make("rook",side,1,1)
        near = (victim,1,6,11)
        far = (victim,2,5,11)
        older = (tower,2,7,11)

        def add(name, shots, pieces=(), marks=(), *, king=victim, caster=source):
            army = sorted([caster,king,*pieces],key=lambda u:u["coordinate"])
            board = position(side,army)
            for i,(target,r,c,due) in enumerate(shots):
                owner = caster if target["color"]==enemy else king
                board["autonomous_entities"].append(dict(type="wraith",id=f"entity_{91-i}",
                    owner_color=owner["color"],source_piece_id=owner["id"],target_piece_id=target["id"],
                    coordinate=at(r,c),custom=dict(next_move_turn=due)))
            for i,(r,c) in enumerate(marks):
                board["tile_effects"].append(dict(type="cursed_mark",id=f"effect_{30+i}",custom={},
                    coordinate=at(r,c),owner_color=side,source_piece_id=source["id"]))
            rows.append(dict(id=name+"."+side,position=board,lines={}))
            return board

        two = dict(victim,current_hp=2,max_hp=2)
        three = dict(victim,current_hp=3,max_hp=3)
        add("later",[(victim,1,6,12)])
        add("survive",[near],king=two)
        add("combined",[near],[attacker],king=two)
        add("too_tough",[near],[attacker],king=three)
        add("power",[near],[dict(attacker,attack_power=2)],king=three)
        add("replace_king",[near,older],[tower])
        add("keep_king",[older,near],[tower])
        add("gap",[far])
        add("chain",[(victim,4,3,11)],marks=[(3,4),(2,5),(1,6)])
        add("broken",[(victim,4,3,11)],marks=[(3,4),(1,6),(6,2)])

        # Both shots need the same mark. Replacing the oldest can either
        # unlock a win or throw it away. A blanket ban loses the first case.
        add("spent",[older,far],[tower],[(1,6)])
        add("first",[far,older],[tower],[(1,6)])
        pawn = make("pawn",enemy,1,6)
        add("create",[(pawn,1,5,11),far],[pawn])
        add("capture",[far],[bridge,pawn])
        rival = make("wraith_king",enemy,0,7,id=victim["id"])
        add("contact",[far,(bridge,1,6,13)],[bridge],king=rival)
        add("ambush",[near,(source,6,3,13)],king=rival,caster=dict(source,current_hp=1))

        # A promotion answer may be winning, but the initial command only
        # opens a prompt. Also test a due shot after two consecutive passes.
        stunned = dict(source,stunned=True,stun_timer=8)
        add("promotion",[near],[make("pawn",side,1,2,has_moved=True)],caster=stunned)
        add("passes",[(victim,1,6,12)],[make("bone_pawn",side,1,2,has_moved=True)],
            caster=stunned,king=dict(victim,stunned=True,stun_timer=8))

        # An impact on the next turn can finish a weakened king. Split can
        # pause completion before that impact, leaving a real choice.
        for name,king in (("mortar",two),("split",dict(two,type="slime_king",custom=cargo()))):
            p = add(name,[near],king=king)
            p["autonomous_entities"].append(shot(enemy,11,[0 if side=="white" else 6,6]))
    return rows


def stage(out, *, build_arm=None):
    """Check the original resolver, then isolate filtering from move order."""
    from check_dupre_native import compare
    from dupre_supplement import read
    from dupre_wraith_pursuit import stage as pursuit
    from dupre_wraith_targets import apply, fingerprint

    src = pursuit(out)
    compare(read(PURSUIT/"checks.json")["build"]["source"],fingerprint(src))
    if build_arm: build_arm("old",src)
    apply(src,ROOT/"screen.patch")
    if build_arm: build_arm("filter",src)
    apply(src,ROOT/"order.patch")
    if build_arm: build_arm("simple",src)
    apply(src,ROOT/"hints.patch")
    if build_arm: build_arm("hints",src)
    return src


def build(godot,out):
    from check_dupre_native import compare
    from dupre_native_depth import compile_checks
    from dupre_supplement import read
    from dupre_wraith_targets import REPLAY, SOURCES, compile_driver, fingerprint, libraries

    report = {}
    def arm(label,src):
        print("Building",label,flush=True)
        if label=="old":
            old = out/"previous"
            old.mkdir()
            compare(read(PURSUIT/"checks.json")["build"]["compiler"],compile_checks(old,src)[1])
        # inspect.cpp includes search.cpp for access to the internal frontier.
        files = ["-I",src,ROOT/"inspect.cpp",*[src/f for f in
                 ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")]]
        if label=="old": files.insert(0,"-DPREVIOUS")
        _,compiler = compile_driver(out,False,sources=files,name=label)
        report[label] = dict(source=fingerprint(src),compiler=compiler)
        if label=="hints":
            _,sanitized = compile_driver(out,True,sources=files,name="sanitized")
            report["sanitized"] = {k:v for k,v in sanitized.items() if k!="binary"}

    src = stage(out,build_arm=arm)
    report["source"] = fingerprint(src)
    report["compiler"] = compile_checks(out,src)[1]
    for name, files in (("generator",SOURCES),("replay",REPLAY)):
        compile_driver(out,True,sources=[src/f.name for f in files],name=name)
    report["libraries"] = libraries(godot,out,src)
    return report


def fixtures(godot,out):
    from check_dupre_native import compare
    from dupre_supplement import read, sha
    from dupre_wraith_pursuit import extended
    from run_dupre_native_search import group
    from run_dupre_wraith_targets import reference

    boards, original = reference(godot,out)
    archive = read(PURSUIT/"checks.json")
    compare(archive["reference"]["transcripts"],sha(original))
    script = "res://"+str(PURSUIT/"oracle.gd")
    more = group(godot,out/"extended",extended(),script)
    compare(archive["extended"]["transcripts"],sha(more))
    cases = group(godot,out/"cases",controls(),script)
    return boards,original,more,cases


def descendants(rows):
    """One public copy of each ongoing successor, including every answer."""
    from dupre_supplement import sha
    from dupre_wraith import walk
    unique = {}
    for r in rows:
        for t in walk(r["roots"]):
            s = t["state"]
            if t["status"]!="completed" or s["position"]["battle"]["over"] or not s["legal"]:
                continue
            p = s["position"]
            if any(u["type"]=="wraith_king" for u in p["pieces"]):
                unique.setdefault(sha(p),p)
    return list(unique.values())

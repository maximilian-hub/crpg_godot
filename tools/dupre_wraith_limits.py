"""Standalone Wraith search under interruptions. No worker or live code."""
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_native_controls import position, unit
from dupre_native_depth import compile_checks
from dupre_native_slime import cargo
from dupre_settlement_controls import shot
from dupre_supplement import read
from dupre_wraith_play import ROOT as PLAY, stage
from dupre_wraith_targets import apply, fingerprint

ROOT = PLAY.parent/"limits"
PREVIOUS = PLAY/"checks.json"


def build(out):
    info = read(PREVIOUS)["build"]
    src = stage(out)
    compare(info["source"],fingerprint(src))
    _,compiler = compile_checks(out,src)
    compare(info["hints"]["compiler"],compiler)
    folder = out/"tick"
    test = folder/"src"/ROOT.parents[1]
    shutil.copytree(src,test)
    apply(test,ROOT/"tick.patch")
    _,tick = compile_checks(folder,test)
    _,sanitized = compile_checks(out,src,True)
    compare(info["sanitized"],{k:v for k,v in sanitized.items() if k!="binary"})
    return dict(source=fingerprint(src),compiler=compiler,clock_source=fingerprint(test),clock=tick)


def boundaries():
    """After both bone pawns move, passing triggers an unsupported mortar Split."""
    boards = {}
    for side,enemy in (("white","black"),("black","white")):
        def at(r,c):
            return [r if side=="white" else 7-r,c]

        def king(kind,color,r,c,**fields):
            return unit(kind,color,*at(r,c),stunned=True,stun_timer=8,current_hp=3,max_hp=3,**fields)

        pieces = [king("wraith_king",side,7,4),king("slime_king",enemy,0,7,custom=cargo()),
                  unit("bone_pawn",side,*at(1,2),has_moved=True),
                  unit("bone_pawn",enemy,*at(4,0),has_moved=True)]
        p = position(side,sorted(pieces,key=lambda u:u["coordinate"]))
        due = p["global_turn_number"] + 1 + int(side=="black")
        p["autonomous_entities"] = [shot(enemy,due,[0 if side=="white" else 6,6])]
        boards["boundary."+side] = p
    return boards


def positions(inventory):
    from dupre_mixed import overlapping
    from dupre_supplement import sha
    from dupre_wraith import fixtures
    from dupre_wraith_frontier import ROOT as FRONTIER, controls
    from dupre_wraith_play import defenses
    from dupre_wraith_pursuit import extended
    rows = fixtures(inventory)+extended()+controls()
    compare(read(FRONTIER/"checks.json")["roots"]["inputs"],sha([r["position"] for r in rows]))
    panel = {r["id"]:r["position"] for r in rows}
    panel.update(defenses())
    panel.update(overlapping())
    compare(124,len(panel))
    return panel


def oracle(godot,out,panel):
    from run_dupre_native_search import group
    tasks = [dict(id=k,position=p,horizon=4 if k.startswith("delay.") else 2) for k,p in panel.items()]
    tasks.extend(dict(id=k,position=p,boundary=True) for k,p in boundaries().items())
    return group(godot,out/"safety",tasks,"res://"+str(ROOT/"oracle.gd"))

"""Stage the Wraith decision experiment. Only the standalone search driver opts in."""
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_native_controls import position, unit
from dupre_native_depth import compile_checks
from dupre_supplement import read
from dupre_wraith_frontier import ROOT as FRONTIER, stage as frontier
from dupre_wraith_targets import apply, fingerprint

ROOT = FRONTIER.parent/"play"
PREVIOUS = FRONTIER/"checks.json"
ARMS = ("old","filter","simple","hints")


def stage(out, *, build_arm=None, guarded=None):
    baseline = read(PREVIOUS)["build"]

    def prepare(name, src):
        compare(baseline[name]["source"],fingerprint(src))
        if build_arm:
            target = out/name/"src"/FRONTIER.parents[1]
            shutil.copytree(src,target)
            apply(target,ROOT/"play.patch")
            build_arm(name,target)

    src = frontier(out,build_arm=prepare)
    compare(baseline["source"],fingerprint(src))
    if guarded: guarded(src)
    apply(src,ROOT/"play.patch")
    return src


def build(out):
    report = {}
    def compile_arm(name,src):
        print("Building",name,flush=True)
        report[name] = dict(source=fingerprint(src),compiler=compile_checks(out/name,src)[1])

    def prior(src):
        old = out/"guarded"
        old.mkdir()
        report["guarded"] = compile_checks(old,src)[1]
        compare(read(PREVIOUS)["build"]["compiler"],report["guarded"])

    src = stage(out,build_arm=compile_arm,guarded=prior)
    report["source"] = fingerprint(src)
    compare(report["hints"]["source"],report["source"])
    _,sanitized = compile_checks(out,src,True)
    report["sanitized"] = {k:v for k,v in sanitized.items() if k!="binary"}
    return report


def defenses():
    """In the corner there is a tempting alternative to moving out of range."""
    boards = {}
    for side,enemy in (("black","white"),("white","black")):
        def at(r,c):
            return [r if side=="black" else 7-r,c]

        king = unit("classic_king",side,*at(0,7))
        source = unit("wraith_king",enemy,*at(7,4),max_hp=4,current_hp=4,current_cooldown=6)
        for name,wait in (("escape",0),("delay",1)):
            if wait:
                extra = [unit("pawn",side,*at(1,0)),unit("knight",enemy,*at(2,1))]
            else:
                extra = [unit("rook",enemy,*at(0,6))]
            p = position(side,sorted([king,source,*extra],key=lambda u:u["coordinate"]))
            due = p["global_turn_number"] + int(side=="black") + wait
            p["autonomous_entities"].append(dict(type="wraith",id="entity_9",
                coordinate=at(1,5+2*wait),owner_color=enemy,source_piece_id=source["id"],
                target_piece_id=king["id"],custom=dict(next_move_turn=due)))
            boards[name+"."+side] = p
    return boards

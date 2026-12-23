"""Public Quarterly controls. No annotations or saved games."""
from pathlib import Path
import subprocess

from dupre_native_controls import position, unit
from dupre_native_coverage import COVERAGE
from dupre_native_exchange import EX
from dupre_settlement_controls import shot
from dupre_supplement import read, require, sha

Q = COVERAGE.parent/"quarterly"
FAMILY = ("grant_white","grant_black","quarterly100")
KING = "quarterly_initiative_king"
OPTIONS = ("pawn","knight","bishop","rook")
BRANCHES = "res://tools/dupre_native/quarterly/branches.gd"
JUDGMENT = "res://tools/dupre_native/quarterly/judgment.gd"
GRANTS = "res://tools/dupre_native/quarterly/proof.gd"
PLAYER = "res://tools/dupre_native/quarterly/player.gd"


def controls():
    rows = []
    for side,rival,home in (("white","black",7),("black","white",0)):
        def rank(r):
            return r if home else 7-r
        def ally(kind,r,c,*grants,**kw):
            return unit(kind,side,rank(r),c,granted_movement_types=list(grants),**kw)
        def enemy(kind,r,c,**kw):
            return unit(kind,rival,rank(r),c,**kw)
        def add(name,*pieces,turn=11,disabled=False,follow=False,history=None,impact=None):
            p = position(side,sorted(pieces,key=lambda u:u["coordinate"]),disabled,history)
            p["global_turn_number"] = turn
            if impact is not None:
                p["autonomous_entities"] = [shot(rival,turn+int(side=="black"),impact)]
            rows.append(dict(id=name+"_"+side,position=p,follow=follow))

        king = ally(KING,7,4,max_hp=4,current_hp=3)
        other = enemy("classic_king",0,4)
        rook = ally("rook",4,1)
        pawn = ally("pawn",6,4)
        add("paid",king,pawn,rook,other,enemy("queen",2,2),enemy("bishop",1,3),turn=15)
        add("fatal",dict(king,current_hp=1),rook,other)
        add("free",dict(king,current_hp=1),rook,other,turn=12)
        add("stunned",dict(king,stunned=True,stun_timer=2),pawn,other,turn=12)
        add("waiting",dict(king,current_cooldown=1),rook,other,turn=12)
        add("reset",dict(king,cooldown_reset_pending=True),rook,other)
        add("disabled",dict(king,current_cooldown=2),rook,other,turn=12,disabled=True,follow=True)
        add("ally",king,pawn,ally("bishop",6,5,max_hp=2,current_hp=2),other,turn=12)
        add("blast",king,rook,enemy("cannon_king",0,4,current_cooldown=2,custom={"scheduled_arc_cooldown":4}),
            impact=[rank(4) if home else rank(5),1],follow=True)
        add("promote",king,ally("pawn",2,1,"knight","rook",has_moved=True),other,
            enemy("bishop",0,2),turn=12)
        add("overlap",king,ally("queen",3,3,"rook","bishop","knight","pawn"),
            ally("pawn",4,3,"rook"),other,enemy("knight",2,2),turn=12)
        add("rays",king,ally("knight",4,4,"rook","bishop"),other,
            ally("pawn",4,3),enemy("rook",4,6),enemy("queen",4,7),enemy("pawn",2,2))
        add("dormant",king,dict(rook,stunned=True,stun_timer=2),other,enemy("knight",2,2))
        add("passant",king,ally("pawn",3,3,"knight",has_moved=True),enemy("pawn",3,4),other,
            history=dict(piece_type="pawn",piece_color=rival,to=[rank(3),4],**{"from":[rank(1),4]}))
        add("borrowed",king,ally("bishop",3,3,"pawn",has_moved=True),enemy("pawn",3,4),other,
            history=dict(piece_type="pawn",piece_color=rival,to=[rank(3),4],**{"from":[rank(1),4]}))
        add("duplicate",dict(king,current_cooldown=2),ally("rook",4,4,"rook"),other)
        add("mirror",king,ally("rook",7,0,"bishop"),enemy(KING,0,4,max_hp=4,current_hp=4),
            enemy("pawn",1,2),turn=12,follow=True)
    return rows


def cases(inventory):
    picked = {r["id"]:r["position"] for r in inventory if r["id"] in FAMILY}
    require(set(picked)==set(FAMILY),"Missing packed Quarterly board")
    return [dict(id=k,position=picked[k],follow=k.startswith("grant")) for k in FAMILY]+controls()


def stage_sources(folder):
    from dupre_native_depth import stage
    from run_dupre_native_generator import SOURCES
    from run_dupre_native_settlement import SOURCES as STEPS
    import shutil
    src = stage(folder)
    for patch in [COVERAGE/"arakne.patch",EX/"impact.patch",Q/"quarterly.patch"]:
        subprocess.run(["patch","-f","-F","0","-p1","-i",patch.resolve()],cwd=src,check=True,timeout=20)
    for file in (SOURCES[-1],STEPS[-1]):
        shutil.copyfile(file,src/file.name)
    return src


def build(godot,out):
    from dupre_native_depth import compile_checks, build_extension
    from dupre_supplement import save
    from run_dupre_native_generator import SOURCES, compile_driver
    from run_dupre_native_settlement import SOURCES as STEPS
    src = stage_sources(out)
    info = {}
    for key,files in (("generator",SOURCES),("replay",STEPS)):
        _,info[key] = compile_driver(out,False,sources=[src/p.name for p in files],name=key)
    _,info["checks"] = compile_checks(out,src)
    info["extension"] = build_extension(godot,out)
    _,info["sanitized"] = compile_checks(out,src,True)
    save(out/"builds.json",info)


def check_grant(row):
    from check_dupre_native import compare
    from dupre_native_coverage import early_win
    from dupre_supplement import move
    side = row["public"]["current_turn"]
    win = "b8a6" if side=="white" else "b1a3"
    compare([dict(kind="movement_type_grant",option="knight",owner=side)],row["played"]["choices"])
    follow = row["follow"]
    require(row["played"]["next"]==side and follow["public"]["current_turn"]==side and
            follow["played"]["winner"]==side and move(follow["played"])==win and
            early_win(follow["search"]) and follow["search"]["execution_matches"],"Lost retained win")
    if not row["search"]["stop"]:
        compare(row["search"]["line"][1:],follow["search"]["line"],"fresh second search")
    return move(row["played"])


def reference_inputs(previous):
    from check_dupre_native import compare, frozen
    from dupre_native_coverage import controls as arakne
    from run_dupre_native_coverage import CHECKS, protocol
    archive = read(CHECKS)
    compare(archive,read(previous/"checks.json"),"coverage")
    compare(archive["protocol"],protocol(frozen()),"coverage sources")
    roots = read(previous/"inventory/grade.out")
    extras = read(previous/"controls/grade.out")
    compare({k:r["public"] for k,r in archive["inventory"].items()},{r["id"]:sha(r["position"]) for r in roots})
    compare([r["id"] for r in extras],[t["id"] for t in arakne()])
    require(len(roots)==27 and len(extras)==12,"Missing coverage control")
    return roots,extras

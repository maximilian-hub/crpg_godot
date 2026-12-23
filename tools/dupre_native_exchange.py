"""Offline controls for bounded exchange search and the preceding coverage player."""
from pathlib import Path
from dupre_native_controls import unit, position
from dupre_native_coverage import COVERAGE, request
from dupre_settlement_controls import shot
from dupre_supplement import read, require

EX = COVERAGE.parent/"exchange"
DESIGN = read(EX/"design.json")
MODES = tuple(map(int,DESIGN["arms"]))+(read(EX/"followup.json")["mode"],read(EX/"danger.json")["mode"])
PLAYER = "res://tools/dupre_native/exchange/player.gd"


def impacts():
    # A hit changes the actor before a Necromancer is asked to raise a pawn.
    # Exercise missing mover IDs on abilities and two casualties on one blast.
    batch = []
    for own,rival,row in (("white","black",7),("black","white",0)):
        for responding in (False,True):
            for count in (1,2):
                left,right = ("cannon_king","necromancer_king") if responding else ("necromancer_king","cannon_king")
                pieces = [unit(left,own,row,4),unit(right,rival,7-row,4),
                          unit("pawn",own,4,0),unit("knight",rival,3,3)]
                if count==2:
                    pieces.append(unit("bishop",own,4,4))
                p = position(own,sorted(pieces,key=lambda u:u["coordinate"]))
                p["autonomous_entities"] = [shot(rival,11+int(own=="black"),[3,3])]
                moves = ["a4a5" if row else "a4a3"]
                if responding:
                    moves.append("@e1d4" if row else "@e8d4")
                batch.append(dict(id=f"{own}.{responding}.{count}",position=p,moves=moves))
    return batch


def sparse():
    """A fixed 96-board tactical screen. No search results enter the generator."""
    from random import Random
    rng = Random(312214)
    result = []
    for i in range(96):
        side,rival = ("white","black") if i%2==0 else ("black","white")
        coords = rng.sample(range(64),5)
        pieces = []
        for j,(kind,color) in enumerate([("classic_king",side),("classic_king",rival),
                (("queen","rook")[i//2%2],side),("rook",rival),
                (("knight","bishop")[i//4%2],rival)]):
            hp = 2 if j==1 and i%4>=2 else 1
            pieces.append(unit(kind,color,*divmod(coords[j],8),has_moved=True,max_hp=hp,current_hp=hp))
        result.append(dict(id="sparse"+str(i),position=position(side,sorted(pieces,key=lambda u:u["coordinate"]))))
    return result


def scenario():
    # Two kings, an open file and a swap. Vacating d6 opens a rook defense of d5.
    cases = []
    for label,victim in (("poison","pawn"),("prize","queen")):
        units = [unit("classic_king","white",7,0),unit("classic_king","black",0,7),
                 unit("rook","white",1,3),unit("rook","black",2,3),unit(victim,"white",3,3)]
        for u in units: u["has_moved"] = True
        cases.append(dict(id=label,position=position("black",sorted(units,key=lambda v:v["coordinate"]))))
    return cases


def stage_sources(folder):
    import subprocess
    import shutil
    from dupre_native_depth import stage
    from run_dupre_native_settlement import SOURCES
    src = stage(folder)
    for patch in [COVERAGE/"arakne.patch",EX/"impact.patch",EX/"engine.patch"]:
        subprocess.run(["patch","-f","-F","0","-p1","-i",patch.resolve()],cwd=src,check=True,timeout=20)
    shutil.copyfile(SOURCES[-1],src/SOURCES[-1].name)
    return src


def build(godot,out):
    from dupre_native_depth import compile_checks, build_extension
    from run_dupre_native_settlement import SOURCES, compile_driver
    from dupre_supplement import save
    src = stage_sources(out)
    builds = {}
    _,builds["checks"] = compile_checks(out,src)
    _,builds["replay"] = compile_driver(out,False,sources=[src/p.name for p in SOURCES],name="replay")
    builds["extension"] = build_extension(godot,out)
    _,builds["sanitized"] = compile_checks(out,src,True)
    save(out/"builds.json",builds)
    return builds


def query(name,p,mode,d=5,work=-1,ms=-1):
    return dict(request(name,p,d,work,ms),exchange=mode)


def search_chunks(exe,tasks,size=6):
    from dupre_native_depth import run_search
    return [s for i in range(0,len(tasks),size) for s in run_search(exe,tasks[i:i+size])]


def inputs(previous):
    from check_dupre_native import compare, frozen
    from dupre_native_depth import panel
    from dupre_supplement import sha, digest
    from run_dupre_native_coverage import CHECKS, protocol
    archived = read(CHECKS)
    compare(archived,read(previous/"checks.json"))
    compare(archived["protocol"],protocol(frozen()))
    require(digest(previous/"checks")==read(previous/"builds.json")["checks"]["binary"],"Changed reference")
    boards = read(previous/"boards.json")
    compare({k:v["public"] for k,v in archived["inventory"].items() if "rejection" not in v},
            {k:sha(p) for k,p in boards.items()})
    for k,p in panel(frozen()).items():
        compare(p,boards.setdefault(k,p))
    require(len(boards)==22,"Incomplete combined controls")
    return boards


def goals(previous):
    from check_dupre_native import compare
    from dupre_supplement import sha
    from run_dupre_native_coverage import CHECKS
    from run_dupre_native_depth import REPORT
    from time_dupre_native_depth import objectives
    expected = read(CHECKS)["proofs"]
    proof = read(previous/"proofs/grade.out")
    compare({r["id"]:sha(r) for r in proof},{k:v["digest"] for k,v in expected.items()})
    result = objectives(read(REPORT)["evidence"]["cases"])
    from dupre_native_coverage import notation
    for r in proof:
        result[r["id"]] = [notation(x["action"]) for x in r["rows"] if x["proofs"]==[True]]
    return result

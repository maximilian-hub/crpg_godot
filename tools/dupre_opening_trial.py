"""Stage a binary-only candidate with the tested Openings player and fresh test outputs."""
from pathlib import Path
import shutil

from build_dupre_book import players
from build_dupre_engine import LIB, checked
from check_dupre_book_handoff import ARCHIVE as BUFFER, engine_version
from check_dupre_book_preparation import stage
from check_dupre_native import compare
from dupre_book_play import STEPS, launch
from dupre_supplement import digest, read, require, save, sha
from install_dupre_openings import approved
from run_dupre_wraith_targets import integers
from time_dupre_root_order import stamp

SOURCE = Path(__file__)


def verify_player(folder,engine):
    info = read(folder/"builds.json")
    accepted = read(BUFFER)["mark"]["stage"]["buffered"]
    compare(sorted(accepted),sorted(info))
    for mode,config in info.items():
        path = folder/mode
        compare(dict(accepted[mode],library=digest(engine/LIB)),config)
        compare(config["library"],digest(path/LIB))
        compare(config["ticket"],digest(path/"ordered"/"ticket.gd"))
        compare(config["controller"],stamp(path/"ordered"))
        compare(config["driver"],stamp(path))
    return info


def prepare(godot,base,package,book,engine,folder):
    # Validate the complete unmodified stage before swapping one private
    # library. The launcher, player scripts, ticket and clock stay untouched.
    old,_,release = players(book)
    known = approved()
    compare(release["library"],known["version"]["worker"])
    cfg = engine_version(folder,stage(godot,base,package,old,folder,True))
    compare(cfg,read(BUFFER)["mark"]["stage"]["buffered"])
    require(old==engine or checked(engine,engine.parent/"src")["worker"]["library"]==digest(engine/LIB),
            "Unqualified worker")
    for mode,info in cfg.items():
        dest = folder/mode/LIB
        compare(release["library"],digest(dest))
        if engine!=old:
            require(dest.is_file() and not dest.is_symlink() and dest.stat().st_nlink==1,"Shared library path")
            shutil.copyfile(engine/LIB,dest)
            info["library"] = digest(dest)
    save(folder/"builds.json",cfg)
    return verify_player(folder,engine)


def run_rounds(godot,stage_path,mode,label,jobs):
    rows,_ = launch(godot,stage_path,mode,label,STEPS,jobs)
    compare([job["id"] for job in jobs],[r["id"] for r in rows])
    return sha([jobs,rows])


def load_rounds(stage_path,mode,label,jobs,checksum):
    batch = stage_path/mode/label
    code = stage_path/(label+"."+mode+".gd")
    compare(STEPS.read_text().replace("<player>",str(stage_path/mode/"observer.gd")),code.read_text())
    compare(jobs,read(batch/"in.json"))
    rows = integers(read(batch/"out.json"))
    compare(checksum,sha([jobs,rows]))
    compare([job["id"] for job in jobs],[r["id"] for r in rows])
    return rows

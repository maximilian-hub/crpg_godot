"""Assemble an isolated eight-king preview with the screened opening player."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_dupre_engine import LIB, ROOT as ENGINE, checked
from check_dupre_book import ARCHIVE as SCREEN
from check_dupre_book_handoff import PATCH as CLOCK
from check_dupre_book_preparation import PATCH as CACHE_CHECK, GRANT, REPORT as CONTROLS
from check_dupre_native import compare
from dupre_book_play import CONTROLLER, OPENER
from dupre_deeper import apply
from dupre_grants import CONTROLLER as ANSWERS
from dupre_lab_package import FILES as BASE, LICENSE, PAYLOAD, assets, dependencies, inputs, output, rules, valid
from dupre_repertoire import BOOK
from dupre_supplement import digest, read, require, save
from time_dupre_root_order import stamp

ROOT = ENGINE/"opening-lab"
CACHE = Path(".cache/dupre_openings")
APP = "com.crpg.dupre.openings"
VERSION = "dupre-openings-1"
LAUNCH = Path("Play Dupre Openings.command")
PANEL = ROOT/"panel.patch"
FILES = (*BASE,"ordered/opening.gd")
TESTED = ROOT/"release.json"


def version():
    build = read(SCREEN)["build"]
    compare(build,read(CONTROLS)["player"])
    return dict(source=build["source"],worker=build["library"],book=digest(BOOK),survey=digest(SCREEN),
                preparation=digest(CONTROLS),handoff=digest(CLOCK),panel=digest(PANEL))


def data_files():
    return dict(inputs(Path.cwd()),**{str(BOOK):digest(BOOK)})


def manifest(path):
    return {name:digest(path/name) for name in FILES}


def controller(checked):
    # These are drivers used to probe the player, outside the runtime payload.
    return {name:value for name,value in checked.items() if name not in ("mixed.gd","player.gd")}


def stage(path):
    assets()
    folder = path/"ordered"
    folder.mkdir(parents=True)
    for name,src in PAYLOAD.items(): shutil.copyfile(src,path/name)
    apply(folder,ANSWERS)
    apply(folder,CONTROLLER)
    shutil.copyfile(OPENER,folder/OPENER.name)
    for patch in (CACHE_CHECK,GRANT): apply(folder,patch)
    compare(controller(read(CONTROLS)["staged"]["new"]["maximum"]["controller"]),stamp(folder))
    apply(folder,CLOCK)
    apply(path,PANEL)
    return stamp(folder)


def validate(path,godot):
    compare(valid(path.name),digest(path/"build.json"))
    data = read(path/"build.json")
    compare([VERSION,version(),output(godot,"--version")],[data["version"],data["tested"],data["godot"]])
    compare(rules(),data["rules"])
    compare(data_files(),data["inputs"])
    compare(manifest(path),data["files"])
    compare(stamp(path/"ordered"),data["controller"])
    compare(dependencies(path/LIB),data["dependencies"])
    subprocess.run(["codesign","--verify","--strict",'-R=identifier "'+APP+'"',path/LIB],check=True)
    return data


def assemble(godot,engine,src,out):
    build = checked(engine,src)
    proof = version()
    compare([proof["source"],proof["worker"],output(godot,"--version")],
            [build["source"],build["worker"]["library"],build["worker"]["godot"]])
    target = out/CACHE
    target.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as temp:
        folder = Path(temp)
        controls = stage(folder/"staged")
        path = folder/"build"
        (path/"ordered").mkdir(parents=True)
        for name in FILES:
            if name not in (LIB,LICENSE): shutil.copyfile(folder/"staged"/name,path/name)
        lib = path/LIB
        shutil.copyfile(engine/LIB,lib)
        lib.chmod(0o755)
        compare(proof["worker"],digest(lib))
        deps = dependencies(lib)
        license_path = Path(output("pkg-config","--variable=libdir","libcjson")).parent/"LICENSE"
        shutil.copyfile(license_path,path/LICENSE)
        subprocess.run(["codesign","--sign","-","--identifier",APP,lib],check=True)
        save(path/"build.json",dict(version=VERSION,tested=proof,files=manifest(path),godot=build["worker"]["godot"],
            rules=rules(),inputs=data_files(),dependencies=deps,controller=controls))
        result = target/digest(path/"build.json")
        if not result.exists(): path.rename(result)
    validate(result,godot)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","out"): parser.add_argument("--"+k,required=True,type=Path)
    args = parser.parse_args()
    source = args.book.resolve()
    print(assemble(args.godot.resolve(),source/"engine",source/"src",args.out.resolve()))

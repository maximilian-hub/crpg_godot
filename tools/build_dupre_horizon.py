"""Build an isolated higher ceiling with no new search policy or player settings."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_dupre_book import players
from build_dupre_engine import CORE, ROOT as ENGINE, build, checked, files
from check_dupre_native import compare
from dupre_deeper import ROOT as ORIGIN, apply
from dupre_native_controls import position, unit
from dupre_opening_package import TESTED
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_generator import compile_driver

ROOT = ENGINE/"horizon"
PLAN = ROOT/"protocol.json"
MAX = 20
BEFORE = "constexpr int max_depth = 7;"
AFTER = f"constexpr int max_depth = {MAX};"


def board(side):
    """Two knights with exactly one move each. Synthetic stack and clock stress only."""
    pieces = []
    for color in ("white","black"):
        def square(r,c):
            return (r,c) if color=="white" else (7-r,7-c)
        pieces.append(unit("knight",color,*square(7,0)))
        for j,(r,c) in enumerate(((5,1),(5,0),(4,1),(4,3),(5,4),(7,4))):
            kind = ("wraith_king" if color=="white" else "classic_king") if j==0 else "knight"
            pieces.append(unit(kind,color,*square(r,c),stunned=True,stun_timer=32))
    return position(side,sorted(pieces,key=lambda v:v["coordinate"]))


def replace(code,before,after):
    compare(1,code.count(before),before)
    return code.replace(before,after)


def prepared(parent,src):
    compare(read(TESTED)["version"]["source"],sha(files(parent)))
    compare(MAX,read(PLAN)["ceiling"])
    require(MAX<=20 and 4*MAX**2<=2048,"Outside history saturation range")
    shutil.copytree(parent,src,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    header = src/"search.hpp"
    header.write_text(replace(header.read_text(),BEFORE,AFTER))
    return sha(files(src))


def boundary(src,folder):
    limits = [7,9,19]
    script = (ORIGIN/"guard.cpp").read_text()
    for old,new in (("max_depth == 7","max_depth == 20"),("ids.pairs == 64","ids.pairs == 168"),
                    ("limits.depth = 7;","limits.depth = max_depth;"),("full.iterations.size() == 7","full.iterations.size() == max_depth"),
                    ("{5,6}","{"+",".join(map(str,limits))+"}")):
        script = replace(script,old,new)
    folder.mkdir()
    guard = folder/"guard.cpp"
    guard.write_text(script)
    test = folder/"src"
    shutil.copytree(src,test)
    patch = folder/"ticks.patch"
    patch.write_text(replace((ORIGIN/"ticks.patch").read_text(),BEFORE,AFTER))
    apply(test,patch)
    units = [test/name for name in CORE if name not in ("search.cpp","resolve.cpp")]
    shutil.copyfile(guard,test/"guard.cpp")
    exe,info = compile_driver(folder,True,sources=[*units,test/"guard.cpp"],name="guard")
    tests = [board(c) for c in ("white","black")]
    p = subprocess.run([exe],input=json.dumps(tests),text=True,capture_output=True,timeout=120)
    require(not p.returncode and not p.stderr,str((p.returncode,p.stderr[-1300:])))
    checks = json.loads(p.stdout)
    for key in ("deadlines","work","cancel"): compare(5*len(limits)*len(tests),checks[key])
    compare(0,checks["late"])
    return dict(compiler=info["compiler"],flags=info["flags"],checks=checks,inputs=sha(tests),
                depths=limits,guard=digest(guard),ticks=digest(patch),instrumented=sha(files(test)))


def identity(folder,book):
    _,_,parent = players(book)
    src = folder/"src"
    optimized = checked(folder/"engine",src)
    sanitizer = checked(folder/"guard",src)
    compare(parent["source"],read(TESTED)["version"]["source"])
    with tempfile.TemporaryDirectory() as temp:
        compare(prepared(book/"src",Path(temp)/"expected"),optimized["source"])
    compare(optimized["source"],sanitizer["source"])
    require("-fsanitize=address,undefined" in sanitizer["drivers"]["checks"]["flags"],"Missing sanitizer")
    return dict(parent=parent["source"],source=optimized["source"],optimized=optimized["drivers"]["checks"]["binary"],
                sanitized=sanitizer["drivers"]["checks"]["binary"],worker=optimized["worker"]["library"],
                plan=digest(PLAN),script=digest(Path(__file__)),fixture=digest(ORIGIN/"guard.cpp"),
                clock=digest(ORIGIN/"ticks.patch"))


def layout(out,book):
    stamp = read(out/"build.json")
    compare(identity(out,book),stamp["sources"])
    folder = out/"limits"
    guard = stamp["guard"]
    compare([guard["guard"],guard["ticks"],guard["instrumented"]],
            [digest(folder/"guard.cpp"),digest(folder/"ticks.patch"),sha(files(folder/"src"))])
    return stamp


def prepare(godot,book,out):
    out.mkdir()
    prepared(book/"src",out/"src")
    build(out/"engine",out/"src",godot=godot)
    build(out/"guard",out/"src",sanitize=True)
    guard = boundary(out/"src",out/"limits")
    save(out/"build.json",dict(sources=identity(out,book),guard=guard))
    return layout(out,book)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(prepare(*(getattr(args,k).resolve() for k in keys))["guard"]["checks"])

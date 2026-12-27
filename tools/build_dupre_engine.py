"""Build the editable native Dupré search, replay driver or Godot worker in a new directory."""
import argparse
from pathlib import Path
import os
import shlex
import subprocess

from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_generator import compile_driver, output

ROOT = Path(__file__).resolve().with_name("dupre_engine")
# A single command may select an isolated historical source snapshot.
# The default build never traverses or applies earlier experiments.
SRC = Path(os.environ.get("DUPRE_ENGINE_SOURCE", ROOT/"src")).resolve()
CORE = ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp","search.cpp","search_wire.cpp")
DRIVERS = {
    "generator": ("moves.cpp","codec.cpp","generator.cpp"),
    "replay": ("moves.cpp","codec.cpp","resolve.cpp","replay.cpp"),
    "checks": (*CORE,"search_checks.cpp"),
}
LIB = "libdupre_worker.dylib"
FLAGS = ["-std=c++17","-O3","-Wall","-Wextra","-Werror","-dynamiclib",
         "-Wl,-exported_symbol,_dupre_init","-Wl,-install_name,@rpath/"+LIB]


def files(src):
    return {p.name:digest(p) for p in sorted(src.iterdir()) if p.suffix in (".cpp",".hpp")}


def worker(godot,out,src):
    """Compile only the real worker, linked to the Godot C ABI for this executable.
    Packaging and enabling a preview are separate operations."""
    abi = out/"abi"
    abi.mkdir()
    subprocess.run([godot,"--headless","--log-file",out/"abi.log","--dump-gdextension-interface"],
                   cwd=abi,check=True,capture_output=True,timeout=90)
    header = abi/"gdextension_interface.h"
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    includes = shlex.split(output("pkg-config","--cflags","libcjson"))
    lib = out/LIB
    cxx = os.environ.get("CXX","clang++")
    subprocess.run([cxx,*FLAGS,"-I",abi,"-I",src,*includes,src/"bridge.cpp",src/"worker.cpp",
                    *(src/p for p in CORE),archive,"-o",lib],check=True,timeout=240)
    return dict(godot=output(godot,"--version"),abi=digest(header),archive=digest(archive),
                compiler=output(cxx,"--version").splitlines()[0],flags=FLAGS,library=digest(lib),
                deps=[s.strip() for s in output("otool","-L",lib).splitlines()[2:]])


def build(out,src=SRC,*,drivers=("checks",),sanitize=False,godot=None):
    require(not sanitize or not godot,"Build sanitizer drivers separately from the optimized worker")
    require(drivers or godot,"Specify a driver or a Godot executable")
    inventory = files(src)
    require(all(p in inventory for p in CORE),"Missing core source")
    out.mkdir(parents=True)
    result = dict(source=sha(inventory),files=inventory,drivers={})
    for name in drivers:
        units = [src/p for p in DRIVERS[name]]
        _,info = compile_driver(out,sanitize,sources=units,name=name)
        result["drivers"][name] = info
    if godot: result["worker"] = worker(godot,out,src)
    require(inventory==files(src),"Source changed during build")
    save(out/"build.json",result)
    return result


def checked(out,src=SRC):
    info = read(out/"build.json")
    require(info["files"]==files(src) and info["source"]==sha(info["files"]),"Stale search sources")
    for name,b in info["drivers"].items():
        require(digest(out/name)==b["binary"],"Changed "+name)
    if "worker" in info:
        require(digest(out/LIB)==info["worker"]["library"],"Changed worker")
    return info


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path,help="New build directory outside the project")
    parser.add_argument("--drivers",nargs="*",choices=tuple(DRIVERS),default=["checks"])
    parser.add_argument("--sanitize",action="store_true")
    parser.add_argument("--godot",type=Path,help="Also build the macOS desktop library for this Godot")
    args = parser.parse_args()
    dest = args.out.resolve()
    build(dest,drivers=args.drivers,sanitize=args.sanitize,godot=args.godot.resolve() if args.godot else None)
    print(checked(dest)["source"],dest)

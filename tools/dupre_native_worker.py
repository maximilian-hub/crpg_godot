"""Build a disposable single-board worker from the verified Quarterly sources."""
import os
from pathlib import Path
import platform
import shlex
import subprocess

from dupre_native_extension import CORE, FLAGS
from dupre_native_quarterly import Q, stage_sources
from dupre_supplement import digest, require
from run_dupre_native_generator import output

W = Q.parent/"worker"
WORKER = "res://tools/dupre_native/worker/player.gd"


def build(verified, reference, out):
    require(platform.system()=="Darwin" and Path.cwd() not in out.resolve().parents
            and out.resolve()!=Path.cwd(), "Use a new temporary macOS build directory")
    out.mkdir(parents=True)
    src = stage_sources(out)
    abi = verified/"ext/abi"
    require(digest(abi/"gdextension_interface.h")==reference["abi"],"Changed Godot ABI")
    for path in src.iterdir():
        require(digest(path)==digest(verified/"src"/Q.parent/path.name),"Changed input "+path.name)
    subprocess.run(["patch","-f","-F","0","-p1","-i",(W/"engine.patch").resolve()],
                   cwd=src,check=True,timeout=20)
    cxx = os.environ.get("CXX","clang++")
    version = output("pkg-config","--modversion","libcjson")
    require(version==reference["cjson"],"Changed cJSON")
    static = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    cflags = shlex.split(output("pkg-config","--cflags","libcjson"))
    # Keep cJSON's parser state private, even if the host also links it.
    flags = [*FLAGS,"-dynamiclib","-Wl,-exported_symbol,_dupre_init","-Wl,-install_name,@rpath/libdupre_worker.dylib"]
    library = out/"libdupre_worker.dylib"
    subprocess.run([cxx,*flags,"-I",abi,"-I",src,"-I",W,*cflags,src/"bridge.cpp",W/"worker.cpp",
                    *(src/f.name for f in CORE),static,"-o",library],check=True,timeout=180)
    deps = output("otool","-L",library).splitlines()[2:]
    require(deps and all(d.strip().startswith(("/usr/lib/","/System/")) for d in deps),str(deps))
    config = out/"worker.gdextension"
    config.write_text('[configuration]\nentry_symbol="dupre_init"\ncompatibility_minimum="4.5"\n'
                      '[libraries]\nmacos="libdupre_worker.dylib"\n')
    return dict(godot=reference["godot"],abi=reference["abi"],cjson=version,archive=digest(static),
                compiler=output(cxx,"--version").splitlines()[0],flags=flags,host=platform.platform(),
                library=digest(library),config=digest(config),deps=[s.strip() for s in deps],
                archs=output("lipo","-archs",library).split())


def controls(boards, inventory, exe):
    from dupre_native_coverage import request
    from dupre_native_depth import run_search
    # The second full turn would overflow the native counter. Verify a
    # genuinely supported one-ply search followed by a rejected descendant.
    edge = dict(boards["italian"],global_turn_number=2147483647)
    one,two = run_search(exe,[request("boundary",edge,d) for d in (1,2)])
    require(one["status"]=="completed" and one["depth"]==1 and two=={"status":"unsupported"},
            "Missing supported parent and unsupported child")
    roots = {r["id"]:r["position"] for r in inventory}
    rows = []

    def add(fault, name="mortar119", ms=7000):
        rows.append(dict(id=fault+"."+name,fault=fault,ms=ms,position=edge if name=="edge" else roots[name]))

    for fault in "restart revision disable side brain seed exit cancel replace auto_cancel".split():
        add(fault)
    for fault in "route thought actor piece promotion stale drop clear cancel_prompt disable_prompt".split():
        add(fault,"knight_white")
    add("cancel_grant","grant_black")
    for name in ("italian","gambit"):
        add("auto",name)
    add("expired","italian",1)
    add("short",ms=180)
    add("late","race")
    add("unsupported","slime27")
    add("descendant","edge")
    add("unload")
    missing = dict(id="missing",fault="missing",position=boards["italian"],ms=7000)
    return rows,[missing]


def stress(out, boards, sanitizer="address,undefined"):
    import json
    from dupre_native_coverage import request
    src = out/"src"/Q.parent
    cxx = os.environ.get("CXX","clang++")
    flags = ["-std=c++17","-O1","-Wall","-Wextra","-Werror","-fno-omit-frame-pointer",
             "-fsanitize="+sanitizer,"-fno-sanitize-recover=all"]
    lib = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    cflags = shlex.split(output("pkg-config","--cflags","libcjson"))
    exe = out/("stress_"+sanitizer)
    subprocess.run([cxx,*flags,"-I",src,"-I",W,*cflags,W/"stress.cpp",W/"worker.cpp",
                    *(src/f.name for f in CORE),lib,"-o",exe],check=True,timeout=240)
    data = ""
    for name in ("mortar119","race"):
        t = request(name,boards[name],ms=7000)
        del t["id"]
        data += json.dumps(t)+"\n"
    run = subprocess.run([exe],text=True,input=data,capture_output=True,timeout=60)
    require(not run.returncode and not run.stderr and run.stdout.startswith("100 replacements"),
            str((run.returncode,run.stdout,run.stderr[-1700:])))
    return dict(flags=flags,result=run.stdout.strip())

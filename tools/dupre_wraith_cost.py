"""Assemble offline workers without modifying the six-king preview or earlier studies."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess

from check_dupre_native import compare
from dupre_supplement import digest, read, require
from dupre_wraith_targets import CORE, MIXED, W, apply, fingerprint, ordered_player, output, prior
from dupre_wraith_worker import ROOT as WORKER, harness
from run_dupre_native_generator import compile_driver
from time_dupre_wraith_cost import LOCK, ROOT

WORKER_LOCK = WORKER/"checks.json"


def roster_files(mixed,src):
    """Separate C++ namespaces keep different Board and Action layouts isolated."""
    compare(read(MIXED)["build"]["source"],fingerprint(mixed))
    src.mkdir()
    for file in [*mixed.glob("*.hpp"),*(mixed/p.name for p in CORE)]:
        text = file.read_text()
        require("namespace dupre" in text and "using namespace dupre" not in text,file.name)
        (src/file.name).write_text(text.replace("namespace dupre","namespace ordinary"))
    return [src/p.name for p in CORE]


def library(godot,base,folder,src,extra):
    abi = base/"abi"
    info = read(prior.OPENING/"worker.json")["worker"]
    compare(info["godot"],output(godot,"--version"))
    compare(info["abi"],digest(abi/"gdextension_interface.h"))
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    compare(info["archive"],digest(archive))
    flags = shlex.split(output("pkg-config","--cflags","libcjson"))
    lib = folder/prior.LIB
    subprocess.run([os.environ.get("CXX","clang++"),*info["flags"],"-I",abi,"-I",src,"-I",W,
                    *flags,src/"bridge.cpp",base/"worker.cpp",*(src/p.name for p in CORE),
                    *extra,archive,"-o",lib],check=True,timeout=240)
    compare(info["deps"],[s.strip() for s in output("otool","-L",lib).splitlines()[2:]])
    return lib


def build(godot,worker,mixed,horizon,folder,name):
    base = worker/"pair"
    lock = read(WORKER_LOCK)["arms"]["pair"]["build"]
    compare(lock["worker"],digest(base/"worker.cpp"))
    folder.mkdir()
    extra = []
    expected = read(LOCK)["build"]["pair" if name=="pair" else "pair-risk"]
    original = horizon/("pair" if name=="pair" else "pair-risk")
    src = folder/"src"/W.parent
    shutil.copytree(original/"src"/W.parent,src)
    compare(expected["source"],fingerprint(src))
    compare(expected["compiler"]["binary"],digest(original/"checks"))
    if name=="split":
        apply(src,ROOT/"dispatch.patch")
        extra = roster_files(mixed/"src"/W.parent,folder/"ordinary")
        files = [src/p.name for p in CORE]+[src/"search_checks.cpp"]+extra
        compile_driver(folder,False,sources=files,name="checks")
    else:
        require(name in ("pair","risk"),"unknown build")
        shutil.copyfile(original/"checks",folder/"checks")
        (folder/"checks").chmod(0o755)
    if name=="pair":
        lib = folder/prior.LIB
        compare(lock["library"],digest(base/prior.LIB))
        shutil.copyfile(base/prior.LIB,lib)
    else:
        lib = library(godot,base,folder,src,extra)
    compare(read(prior.OPENING/"worker.json")["worker"]["config"],digest(base/prior.CONFIG))
    shutil.copyfile(base/prior.CONFIG,folder/prior.CONFIG)
    ordered_player(folder)
    harness(folder)
    compare(lock["ticket"],digest(folder/"ordered/ticket.gd"))
    return dict(search=digest(folder/"checks"),source=fingerprint(src),library=digest(lib),bytes=lib.stat().st_size,
                ordinary=fingerprint(folder/"ordinary") if extra else None)


def stress(folder,worker,boards,panel):
    """Cancel and replace in both directions across the roster boundary."""
    import json
    from dupre_native_coverage import request
    src = folder/"src"/W.parent
    test = folder/"stress.cpp"
    prior.substitute(W/"stress.cpp",test,[("&cancel,&searched);","&cancel,&searched,true);")])
    lib = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    flags = ["-std=c++17","-O1","-Wall","-Wextra","-Werror","-fno-omit-frame-pointer",
             "-fsanitize=address,undefined","-fno-sanitize-recover=all"]
    cflags = shlex.split(output("pkg-config","--cflags","libcjson"))
    exe = folder/"stress"
    units = [src/f.name for f in CORE]
    if folder.name=="split": units += [folder/"ordinary"/f.name for f in CORE]
    subprocess.run([os.environ.get("CXX","clang++"),*flags,"-I",src,"-I",W,*cflags,test,
                    worker/"pair/worker.cpp",*units,lib,"-o",exe],check=True,timeout=240)
    results = {}
    for slow,fast in (("pass_raise.white","race"),("mortar119","contact.black")):
        payload = []
        for name in (slow,fast):
            p = panel[name] if name in panel else boards[name]["position"]
            t = request(name,p,ms=7000)
            del t["id"]
            payload.append(json.dumps(t))
        proc = subprocess.run([exe],text=True,input="\n".join(payload)+"\n",capture_output=True,timeout=60)
        require(not proc.returncode and not proc.stderr and proc.stdout.startswith("100 replacements"),
                str((proc.returncode,proc.stdout,proc.stderr[-1700:])))
        results[slow+"/"+fast] = proc.stdout.strip()
    return dict(test=digest(test),flags=flags,results=results)


def references(out):
    """Rebuild the two ordinary search drivers without replaying a pre-promotion codec."""
    from dupre_native_depth import compile_checks
    from dupre_wraith_targets import QUEUE, previous
    from time_dupre_wraith_cost import BASE
    mixed = out/"mixed"
    mixed.mkdir()
    src = previous(mixed)
    six = out/"six"
    plain = six/"src"/W.parent
    shutil.copytree(src,plain)
    subprocess.run(["patch","-R","-f","-F","0","-p1","-i",QUEUE.resolve()],
                   cwd=plain,check=True,timeout=20)
    compare(read(prior.MATERIAL)["build"]["control"]["source"],fingerprint(plain))
    for key,folder,p in (("old",six,plain),("queue",mixed,src)):
        _,compiler = compile_checks(folder,p)
        compare(read(BASE)[key],compiler["binary"])


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=references.__doc__)
    parser.add_argument("--out",type=Path,required=True)
    out = parser.parse_args().out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a new external directory")
    out.mkdir()
    references(out)

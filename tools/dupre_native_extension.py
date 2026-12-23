"""Build the offline search extension outside the game, using the tested transfer ABI."""
import os
from pathlib import Path
import platform
import shlex
import subprocess

from dupre_supplement import digest, read, require
from run_dupre_native_generator import output
from run_dupre_native_transfer import BRIDGE, FLAGS, ROOT

CORE = [ROOT/p for p in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp","search.cpp","search_wire.cpp")]


def extension(godot, folder):
    folder = folder.resolve()
    require(platform.system()=="Darwin" and Path.cwd() not in folder.parents, "Use a temporary macOS build")
    folder.mkdir()
    abi = folder/"abi"
    abi.mkdir()
    engine = output(godot,"--version")
    require(engine==read(ROOT/"reference.json")["protocol"]["reference"]["build"]["godot"], "Engine mismatch")
    subprocess.run([godot,"--headless","--log-file",folder/"dump.log","--dump-gdextension-interface",
                    "--dump-extension-api"],cwd=abi,check=True,capture_output=True,timeout=90)
    api = read(abi/"extension_api.json")
    sizes = next(t["sizes"] for t in api["builtin_class_sizes"] if t["build_configuration"]=="float_64")
    require(api["header"]["precision"]=="single" and
            {s["name"]:s["size"] for s in sizes if s["name"] in ("String","StringName")}==
            dict(String=8,StringName=8),"Unsupported ABI")

    # Leave the frozen transfer-only control byte-for-byte intact. Substitute
    # only its payload handler and registered class/method in the build tree.
    adapter = folder/"adapter.cpp"
    source = BRIDGE.read_text()
    marker = "// Force a real round trip through a native buffer, including UTF-8."
    require(source.count(marker)==source.count("dest, bytes.data(), n)")==1,"Changed transfer ABI")
    adapter.write_text('#include "search_wire.hpp"\n'+source.replace("DupreTransferProbe","DupreSearchProbe")
        .replace('method("transfer")','method("think")').replace(marker,"bytes = dupre::wire::think(bytes);")
        .replace("dest, bytes.data(), n)","dest, bytes.data(), bytes.size())"))
    library = folder/"libdupre_search.dylib"
    cxx = os.environ.get("CXX","clang++")
    pkg = shlex.split(output("pkg-config","--cflags","--libs","libcjson"))
    subprocess.run([cxx,*FLAGS,"-I",abi,"-I",ROOT,adapter,*CORE,*pkg,"-dynamiclib","-o",library],
                   check=True,timeout=180)
    config = folder/"search.gdextension"
    config.write_text('[configuration]\nentry_symbol="dupre_init"\ncompatibility_minimum="4.5"\n'
                      '[libraries]\nmacos="libdupre_search.dylib"\n')
    return config,dict(godot=engine,compiler=output(cxx,"--version").splitlines()[0],flags=FLAGS,
                       host=platform.platform(),cjson=output("pkg-config","--modversion","libcjson"),
                       archs=output("lipo","-archs",library).split(),library=digest(library),
                       adapter=digest(adapter),abi=digest(abi/"gdextension_interface.h"))

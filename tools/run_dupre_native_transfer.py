"""Build an isolated macOS extension and time a single public JSON round trip. No native search."""
import argparse
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from statistics import median

from dupre_supplement import digest, read, require, sha
from run_dupre_native_reference import ROOT

BRIDGE = ROOT/"bridge.cpp"
DRIVER = ROOT/"transfer.gd"
FLAGS = ["-std=c++17","-O3","-Wall","-Wextra","-Werror"]


def summarize(results,public):
    require(set(results)==set(public),"Incomplete transfer")
    cases = {}
    for n,r in results.items():
        samples = r["samples"]
        require(r["bytes"]>0 and len(samples)==100 and
                all(len(s)==4 and min(s)>=0 and sum(s[:3])==s[3] for s in samples),"Invalid timing "+n)
        labels = ("serialize","native","parse","total")
        cases[n] = dict(bytes=r["bytes"],repeats=len(samples),snapshot=sha(public[n]),
                        median_us=dict(zip(labels,map(median,zip(*samples)))),
                        p95_us=sorted(s[-1] for s in samples)[94])
    return cases


def measure(godot,positions,out,ios):
    require(platform.system()=="Darwin","The load probe is macOS only")
    require(Path.cwd() not in out.parents,"Keep the generated extension outside the game")
    out.mkdir(exist_ok=True,parents=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    public = read(positions)
    ref = read(ROOT/"reference.json")
    require({n:sha(p) for n,p in public.items()}=={n:c["snapshot"] for n,c in ref["cases"].items()},
            "Only the frozen public inputs may enter the probe")
    abi,project,home = out/"abi",out/"probe",out/"home"
    for path in (abi,project,home):
        path.mkdir()

    def run(*args,cwd=out):
        proc = subprocess.run(args,cwd=cwd,text=True,capture_output=True,
                              env=dict(os.environ,HOME=str(home),TMPDIR=str(out)),timeout=90)
        log = proc.stdout+proc.stderr
        errors = [s for s in log.splitlines() if "ERROR:" in s and 'Condition "ret != noErr"' not in s]
        require(not proc.returncode and not errors and "leaked" not in log,log[-3000:])
        return proc.stdout.strip()

    engine = run(godot,"--version")
    require(engine==ref["protocol"]["reference"]["build"]["godot"],"Use the pinned engine")
    run(godot,"--headless","--log-file",out/"api.log","--dump-gdextension-interface","--dump-extension-api",cwd=abi)
    api = read(abi/"extension_api.json")
    sizes = next(t["sizes"] for t in api["builtin_class_sizes"] if t["build_configuration"]=="float_64")
    require(api["header"]["precision"]=="single" and
            {s["name"]:s["size"] for s in sizes if s["name"] in ("String","StringName")}==
            dict(String=8,StringName=8),"Unsupported ABI")
    lib = project/"libdupre.dylib"
    flags = FLAGS+["-I",abi,BRIDGE.resolve()]
    run("clang++",*flags,"-dynamiclib","-arch","x86_64","-arch","arm64","-o",lib)
    archs = run("lipo","-archs",lib).split()
    require(set(archs)=={"x86_64","arm64"},"Incomplete universal library")
    build = dict(godot=engine,compiler=run("clang++","--version").splitlines()[0],host=platform.platform(),
                 machine=platform.machine(),flags=FLAGS,archs=archs,library=digest(lib),
                 sources={p.name:digest(p) for p in (Path(__file__),BRIDGE,DRIVER,
                                                    abi/"gdextension_interface.h",abi/"extension_api.json")})
    if ios:
        sdk = run("xcrun","--sdk","iphoneos","--show-sdk-path")
        obj = out/"ios.o"
        run("xcrun","--sdk","iphoneos","clang++",*flags,"-target","arm64-apple-ios13.0","-isysroot",sdk,
            "-c","-o",obj)
        require(run("lipo","-archs",obj)=="arm64","Missing arm64 object")
        build.update(ios_sdk=run("xcrun","--sdk","iphoneos","--show-sdk-version"),ios_object=digest(obj))

    (project/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Dupre Probe"\n')
    (project/"probe.gdextension").write_text(
        '[configuration]\nentry_symbol="dupre_init"\ncompatibility_minimum="4.5"\n'
        '[libraries]\nmacos="res://libdupre.dylib"\n')
    shutil.copy(DRIVER,project)
    raw = out/"samples.json"
    run(godot,"--headless","--path",project,"--log-file",out/"load.log","--script","res://transfer.gd",
        "--",positions,raw,cwd=project)
    cases = summarize(read(raw),public)
    result = dict(build=build,results=digest(raw),cases=cases)
    (out/"transfer.json").write_text(json.dumps(result,indent=2)+"\n")
    for n,c in cases.items():
        print(n,c["bytes"],"bytes",c["median_us"],"p95",c["p95_us"])


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--public",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--ios-object",action="store_true",help="also compile an arm64 object with the iPhoneOS SDK")
    args = ap.parse_args()
    measure(args.godot,args.public.resolve(),args.out.resolve(),args.ios_object)

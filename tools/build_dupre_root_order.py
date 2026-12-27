"""Compare prior-best move ordering in isolated copies of the archived lab engine."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import ROOT as ENGINE, SRC, build, checked, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_lab_package import version
from dupre_supplement import digest, read, require, save, sha

ROOT = ENGINE/"root-order"
PROTOCOL = ROOT/"protocol.json"
ARMS = ("early","late")


def stage(godot,base,out,src=SRC):
    ref = checked(base,src)
    compare([version()["source"],version()["worker"]],[ref["source"],ref["worker"]["library"]])
    out.mkdir()
    builds = {}
    for name in ARMS:
        dest = out/name
        source = dest/"src"
        shutil.copytree(src,source)
        patch = ROOT/(name+".patch")
        apply(source,patch)
        changes = [k for k,v in files(source).items() if ref["files"].get(k)!=v]
        compare(["search.cpp"],changes)
        info = build(dest/"engine",source,godot=godot)
        compare(ref["drivers"]["checks"]["flags"],info["drivers"]["checks"]["flags"])
        compare(ref["worker"]["flags"],info["worker"]["flags"])
        builds[name] = dict(patch=digest(patch),source=info["source"],binary=info["drivers"]["checks"]["binary"],
                           worker=info["worker"]["library"])
    data = dict(parent=ref["source"],protocol=digest(PROTOCOL),builds=builds)
    save(out/"arms.json",data)
    return data


def arm(folder,name):
    spec = read(folder/"arms.json")
    compare([spec["protocol"],spec["parent"]],[digest(PROTOCOL),version()["source"]])
    path = folder/name
    info = checked(path/"engine",path/"src")
    compare(spec["builds"][name],dict(patch=digest(ROOT/(name+".patch")),source=info["source"],
           binary=info["drivers"]["checks"]["binary"],worker=info["worker"]["library"]))
    return path/"engine"


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","base","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(stage(args.godot.resolve(),args.base.resolve(),args.out.resolve()))

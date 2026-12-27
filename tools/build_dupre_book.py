"""Build the proposed opening preference in an isolated copy of the combined player."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import ROOT as ENGINE, build, checked, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_repertoire import ROOT
from dupre_supplement import digest, read, require, save, sha

PARENT = ENGINE/"combined/checks.json"
PLAN = ROOT/"screen.json"
PATCH = ROOT/"screen.diff"


def version(folder):
    parent = read(PARENT)["source"]
    a,b = [checked(folder/k,folder/"src") for k in ("engine","guard")]
    compare(a["source"],b["source"])
    require("-fsanitize=address,undefined" in b["drivers"]["checks"]["flags"],"Missing sanitizer")
    return dict(parent=parent,patch=digest(PATCH),plan=digest(PLAN),source=a["source"],
                optimized=a["drivers"]["checks"]["binary"],sanitized=b["drivers"]["checks"]["binary"],
                library=a["worker"]["library"])


def prepare(parent,path):
    compare(read(PARENT)["source"],sha(files(parent)))
    shutil.copytree(parent,path,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    apply(path,PATCH)
    a,b = files(parent),files(path)
    compare(set(a),set(b))
    compare(["search.cpp","search.hpp","search_wire.cpp"],[k for k in a if a[k]!=b[k]])
    return sha(b)


def players(folder):
    stamp = version(folder)
    compare(stamp,read(folder/"builds.json"))
    return folder/"engine",folder/"guard",stamp


def run(godot,parent,folder):
    folder.mkdir()
    expected = prepare(parent,folder/"src")
    build(folder/"engine",folder/"src",godot=godot)
    build(folder/"guard",folder/"src",sanitize=True)
    stamp = version(folder)
    compare(expected,stamp["source"])
    save(folder/"builds.json",stamp)
    return stamp


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--parent",type=Path,default=ENGINE/"src")
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    print(run(args.godot.resolve(),args.parent.resolve(),args.out.resolve()))

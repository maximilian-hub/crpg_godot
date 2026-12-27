"""Build the previously played route trial in an isolated directory."""
import argparse
from pathlib import Path
import shutil

from build_dupre_book import players
from build_dupre_engine import ROOT as ENGINE, build, checked, files
from check_dupre_horizon import ARCHIVE as SEALED
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_supplement import digest, read, save

ROOT = ENGINE/"loops"
PLAN = ROOT/"protocol.json"
PATCH = ROOT/"priority.patch"
MEMORY = ROOT/"memory.patch"


def prepare(parent,src):
    shutil.copytree(parent,src,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    apply(src,PATCH)
    a,b = files(parent),files(src)
    compare(a.keys(),b.keys())
    compare(["search.cpp","search.hpp","search_wire.cpp"],sorted(k for k in a if a[k]!=b[k]))


def identity(book,trial):
    _,_,version = players(book)
    compare(read(SEALED)["build"]["sources"]["parent"],version["source"])
    info,guard = [checked(trial/d,trial/"src") for d in ("engine","guard")]
    return dict(parent=version["source"],plan=digest(PLAN),builder=digest(Path(__file__)),
                change=digest(PATCH),memory=digest(MEMORY),source=info["source"],worker=info["worker"]["library"],
                optimized=info["drivers"]["checks"]["binary"],sanitized=guard["drivers"]["checks"]["binary"])


def layout(book,trial):
    info = identity(book,trial)
    compare(info,read(trial/"trial.json"))
    return info


def assemble(godot,book,out):
    out.mkdir()
    prepare(book/"src",out/"src")
    build(out/"engine",out/"src",godot=godot)
    build(out/"guard",out/"src",sanitize=True)
    result = identity(book,out)
    save(out/"trial.json",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(assemble(*(getattr(args,k).resolve() for k in paths)))

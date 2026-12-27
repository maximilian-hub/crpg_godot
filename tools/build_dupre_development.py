"""Build isolated root-order experiments from the checked openings worker."""
import argparse
from pathlib import Path
import shutil

from build_dupre_book import players
from build_dupre_engine import ROOT as ENGINE, build, checked, files
from check_dupre_book import ARCHIVE
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_supplement import digest, read, save

ROOT = ENGINE/"development"
PLAN = ROOT/"protocol.json"
ARMS = tuple(read(PLAN)["arms"])


def arm(folder,label):
    if label not in ARMS: raise ValueError("Unknown experiment")
    return folder/label/"engine"


def stamp(folder,book):
    _,_,parent = players(book)
    compare(read(ARCHIVE)["build"],parent)
    studies = {}
    for label in ARMS:
        folder_src = folder/label/"src"
        info = checked(arm(folder,label),folder_src)
        before,after = files(book/"src"),files(folder_src)
        compare(before.keys(),after.keys())
        compare(["search.cpp"],[name for name in before if before[name]!=after[name]])
        studies[label] = dict(patch=digest(ROOT/(label+".patch")),source=info["source"],
                              binary=info["drivers"]["checks"]["binary"],worker=info["worker"]["library"])
    return dict(parent=parent,plan=digest(PLAN),builder=digest(Path(__file__)),arms=studies)


def engines(folder,book):
    compare(read(folder/"builds.json"),stamp(folder,book))
    return {name:arm(folder,name) for name in ARMS}


def assemble(godot,book,out):
    out.mkdir()
    for label in ARMS:
        src = out/label/"src"
        shutil.copytree(book/"src",src)
        apply(src,ROOT/(label+".patch"))
        build(arm(out,label),src,godot=godot)
    data = stamp(out,book)
    save(out/"builds.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","book","out"): parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    print(assemble(args.godot.resolve(),args.book.resolve(),args.out.resolve())["arms"])

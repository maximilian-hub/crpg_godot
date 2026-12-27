"""Assemble the development challenger and an otherwise identical no-strategy control."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import ROOT as ENGINE, SRC, build, checked, files
from build_dupre_grant_bound import BOUND, QUIET
from check_dupre_native import compare
from check_dupre_strategy import REPORT as STRATEGIES
from dupre_deeper import apply
from dupre_grants import BRANCH, CONTROLLER
from dupre_root_order import ROOT as ORDER
from dupre_strategy import PARENT, PATCH
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import ROOT as GRANTS

ROOT = ENGINE/"combined"
PROTO = ROOT/"protocol.json"
EXPLICIT = ROOT/"selected.patch"
ORDERING = ORDER/"late.patch"
SOURCES = (PROTO,Path(__file__),EXPLICIT,ORDERING,PATCH,BRANCH,BOUND,QUIET,CONTROLLER,
           STRATEGIES,ORDER/"timed.json",GRANTS/"timed.json",GRANTS/"quiet.json",PARENT)


def ingredients():
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in SOURCES}


def strategy(src):
    # The independently tested grant counter is in three lines of
    # context of the proof diff. Temporarily lift just this declaration
    # to require context-exact application of both original changes.
    path = src/"search.hpp"
    fields = path.read_text()
    counter, = [line for line in fields.splitlines(True) if "Total grant_prompts" in line]
    after = "    Total prompts{}, choices{}, pruned{}, policy_choices{};\n"
    compare(1,fields.count(after+counter))
    path.write_text(fields.replace(counter,""))
    apply(src,PATCH)
    modified = path.read_text()
    compare(1,modified.count(after))
    path.write_text(modified.replace(after,after+counter))
    apply(src,EXPLICIT)


def prepare(parent,out,control=None):
    compare(read(PARENT)["source"],sha(files(parent)))
    before = read(GRANTS/"quiet.json")["version"]
    compare([digest(BRANCH),digest(BOUND),digest(QUIET),digest(PATCH),digest(ORDERING)],
            [before["reference"]["patch"],before["bound"],before["quiet"],read(STRATEGIES)["patch"],
             read(ORDER/"timed.json")["seal"]["players"]["builds"]["late"]["patch"]])
    shutil.copytree(parent,out)
    for patch in (BRANCH,BOUND,QUIET): apply(out,patch)
    compare(before["source"],sha(files(out)))
    apply(out,ORDERING)
    if control: shutil.copytree(out,control)
    strategy(out)
    a,b = files(parent),files(out)
    compare(["judgment.cpp","judgment.hpp","search.cpp","search.hpp","search_wire.cpp"],
            [k for k,v in b.items() if a.get(k)!=v])
    return sha(b)


def stamp(folder):
    ref = checked(folder/"reference",folder/"control")
    player,guard = [checked(folder/k,folder/"src") for k in ("engine","guard")]
    compare(player["source"],guard["source"])
    compare(ref["drivers"]["checks"]["flags"],player["drivers"]["checks"]["flags"])
    require("-fsanitize=address,undefined" in guard["drivers"]["checks"]["flags"],"Sanitizer missing")
    return dict(parent=read(PARENT)["source"],sources=ingredients(),control=ref["source"],
                reference=ref["drivers"]["checks"]["binary"],source=player["source"],
                binary=player["drivers"]["checks"]["binary"],worker=player["worker"]["library"])


def engines(folder):
    compare(read(folder/"builds.json"),stamp(folder))
    return folder/"reference",folder/"engine",folder/"guard"


def trial(godot,parent,folder):
    folder.mkdir()
    expected = prepare(parent,folder/"src",folder/"control")
    build(folder/"engine",folder/"src",godot=godot)
    build(folder/"reference",folder/"control")
    build(folder/"guard",folder/"src",sanitize=True)
    data = stamp(folder)
    compare(expected,data["source"])
    save(folder/"builds.json",data)
    print(data["source"],data["worker"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--parent",type=Path,default=SRC)
    args = parser.parse_args()
    trial(args.godot.resolve(),args.parent.resolve(),args.out.resolve())

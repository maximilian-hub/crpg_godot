"""Build the isolated grant bound on top of the full option search."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import build, checked, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_grants import engines
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import ROOT

BOUND = ROOT/"leaf.patch"
PLAN = ROOT/"leaf.json"
QUIET = ROOT/"quiet.patch"


def stamp(branch,out):
    engines(branch)
    variant = read(out/"variant.json")
    require(variant in ({"quiet":None},{"quiet":digest(QUIET)}),"Unrecognized pursuit control")
    fast,slow = (checked(out/name,out/"src") for name in ("engine","guard"))
    compare(fast["source"],slow["source"])
    require("-fsanitize=address,undefined" in slow["drivers"]["checks"]["flags"],"Sanitizer not enabled")
    return dict(reference=read(branch/"branch.json"),script=digest(Path(__file__)),bound=digest(BOUND),**variant,
                protocol=digest(PLAN),source=fast["source"],worker=fast["worker"]["library"],
                binary=fast["drivers"]["checks"]["binary"])


def trial(godot,branch,out,quiet=False):
    engines(branch)
    out.mkdir()
    source = out/"src"
    shutil.copytree(branch/"src",source)
    apply(source,BOUND)
    if quiet: apply(source,QUIET)
    save(out/"variant.json",dict(quiet=digest(QUIET) if quiet else None))
    a,b = files(branch/"src"),files(source)
    compare(["judgment.cpp","judgment.hpp","search.cpp","search.hpp","search_wire.cpp"],
            [k for k,v in b.items() if a.get(k)!=v])
    build(out/"engine",source,godot=godot)
    build(out/"guard",source,sanitize=True)
    data = stamp(branch,out)
    save(out/"trial.json",data)
    print(data["source"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet",action="store_true",help="Also bound grants with inactive pursuit")
    for k in ("godot","branch","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    trial(args.godot.resolve(),args.branch.resolve(),args.out.resolve(),args.quiet)

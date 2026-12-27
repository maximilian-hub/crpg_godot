"""Try to falsify a two-ply win via command corruption and interruptions."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from build_dupre_engine import CORE, files
from build_dupre_planned import ROOT, layout
from check_dupre_native import compare
from dupre_deeper import ROOT as OLD, apply
from dupre_engine_baseline import verified
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_generator import compile_driver

GUARD = ROOT/"guard.cpp"
TICKS = OLD/"ticks.patch"


def controls(baseline):
    verified(baseline)
    boards = read(baseline/"boards.json")
    # Both Wraith chase fixtures also changed in the full regression.
    # Include them in every proof, mutation, clock and delivery test.
    keys = [name for side in ("white","black") for name in
            (f"knight_{side}",f"queen_{side}",f"grant_{side}",f"chase.{side}")]
    return {k:boards[k] for k in keys}


def guard(book,trial,baseline,out):
    version = layout(book,trial)
    boards = controls(baseline)
    out.mkdir()
    src = out/"src"
    shutil.copytree(trial/"src",src)
    apply(src,TICKS)
    shutil.copyfile(GUARD,src/"guard.cpp")
    sources = [src/f for f in CORE if f!="search.cpp"]+[src/"guard.cpp"]
    exe,compiler = compile_driver(out,True,sources=sources,name="guard")
    p = subprocess.run([exe],input=json.dumps(list(boards.values())),text=True,capture_output=True,timeout=120)
    require(not p.returncode and not p.stderr,str((p.returncode,p.stderr[-1800:])))
    checks = json.loads(p.stdout)
    compare(checks["deadlines"],checks["cancel"])
    compare(len(boards)*3,checks["work"])
    require(checks["deadlines"]>=len(boards)*6 and checks["mutations"]>=len(boards)*20,"Missing interruption or corruption")
    return dict(build=version,checks=checks,inputs=sha(boards),source=sha(files(src)),guard=digest(GUARD),
                tick=digest(TICKS),script=digest(Path(__file__)),compiler=compiler["compiler"],flags=compiler["flags"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("book","trial","baseline","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = guard(*(getattr(args,k).resolve() for k in paths))
    save(args.out/"interruptions.json",result)
    print(result["checks"])

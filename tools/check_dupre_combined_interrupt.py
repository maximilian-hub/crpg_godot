"""Test the new proof on grants, wrong answers and cancellations at every proof operation."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from build_dupre_combined import ROOT, engines
from build_dupre_engine import CORE, compile_driver
from check_dupre_finish import TICKS
from check_dupre_grants import studies
from check_dupre_native import compare
from check_dupre_strategy_interrupt import TEST
from dupre_deeper import apply
from dupre_supplement import digest, read, require, save, sha

PATCH = ROOT/"interrupt.patch"


def check(folder,out):
    engines(folder)
    out.mkdir()
    src = out/"src"
    shutil.copytree(folder/"src",src)
    shutil.copyfile(TEST,src/"interrupt.cpp")
    apply(src,TICKS)
    apply(src,PATCH)
    tests = [dict(position=t["position"]) for t in studies().values()]
    code = ["-I",src,*(src/f for f in CORE if f not in ("search.cpp","search_wire.cpp")),src/"interrupt.cpp"]
    exe,build = compile_driver(out,True,sources=code,name="interrupt")
    require("-fsanitize=address,undefined" in build["flags"] and "-DNDEBUG" not in build["flags"],
            "Missing assertions or sanitizers")
    proc = subprocess.run([exe],input=json.dumps(tests),text=True,capture_output=True,timeout=900)
    require(not proc.returncode and not proc.stderr,str((proc.returncode,proc.stderr[-1200:])))
    counts = json.loads(proc.stdout)
    compare([len(tests),3*len(tests),16*len(tests)],[counts[k] for k in ("positions","false_lines","adversarial")])
    require(counts["cancel"]==counts["clock"]+len(tests) and counts["clock"]>counts["work"]>0,
            "Incomplete clock coverage")
    data = dict(source=read(folder/"builds.json")["source"],harness=digest(TEST),timer=digest(TICKS),
                patch=digest(PATCH),inputs=sha(tests),script=digest(Path(__file__)),counts=counts,
                flags=build["flags"],compiler=build["compiler"])
    save(out/"interrupt.json",data)
    print(counts)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("folder","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    check(args.folder.resolve(),args.out.resolve())

"""Exercise both synthetic clocks and real work limits in the isolated verifier."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from build_dupre_engine import CORE, compile_driver, files
from check_dupre_finish import TICKS, speculative
from check_dupre_native import compare
from check_dupre_strategy import REPORT
from dupre_deeper import apply
from dupre_engine_cases import group, resource
from dupre_finish import JUDGE, controls, queen
from dupre_strategy import ROOT
from dupre_supplement import digest, read, require, save, sha
from time_dupre_transfer import panels

TEST = ROOT/"interrupt.cpp"


def cases(godot,out):
    rows = {k:dict(position=p) for k,p in controls().items()
            if k.split(".")[0] in ("promote","grant","knight")}
    jobs = [dict(id=k,position=r["position"],move=queen(r["position"])) for k,r in rows.items()
            if k.startswith("knight.")]
    oracle = group(godot,out/"checks",jobs,resource(JUDGE))
    compare([t["id"] for t in jobs],[r["id"] for r in oracle])
    for x in oracle:
        t = rows[x["id"]]
        t["speculative"] = speculative(t["position"],x)
    items = panels()
    for k in ("rook.24","charge.0"): rows[k] = dict(position=items[k]["position"])
    return list(rows.values())


def check(godot,src,out):
    out.mkdir()
    tests = cases(godot,out)
    validation = read(REPORT)
    compare(validation["source"],sha(files(src)))
    copy = out/"src"
    shutil.copytree(src,copy)
    apply(copy,TICKS)
    code = ["-I",copy,*(copy/f for f in CORE if f not in ("search.cpp","search_wire.cpp")),TEST]
    exe,info = compile_driver(out,True,sources=code,name="interrupt")
    require("-fsanitize=address,undefined" in info["flags"] and "-DNDEBUG" not in info["flags"],
            "Expected sanitizer and active assertions")
    save(out/"cases.json",tests)
    proc = subprocess.run([exe],input=json.dumps(tests),text=True,capture_output=True,timeout=600)
    require(not proc.returncode and not proc.stderr,str((proc.returncode,proc.stderr[-1200:])))
    counts = json.loads(proc.stdout)
    compare([len(tests),2,len(tests)*11+2],[counts[t] for t in ("positions","false_lines","adversarial")])
    require(counts["cancel"]==counts["clock"]+len(tests) and counts["clock"]>counts["work"]>0,
            "Insufficient interruption coverage")
    report = dict(source=validation["source"],test=digest(TEST),script=digest(Path(__file__)),
                  timer=digest(TICKS),inputs=sha(tests),flags=info["flags"],compiler=info["compiler"],counts=counts)
    save(out/"interrupt.json",report)
    print(counts)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","src","out"): parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    check(args.godot.resolve(),args.src.resolve(),args.out.resolve())

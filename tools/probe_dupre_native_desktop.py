"""Rehearse desktop sandbox controls with the verified worker and no persistent changes."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from check_dupre_native import compare
from dupre_native_quarterly import Q, reference_inputs
from dupre_supplement import digest, move, read, require, save, sha
from run_dupre_native_generator import output
from run_dupre_native_worker import ARCHIVE, sources

DESKTOP = Q.parent/"desktop"
SCENE = DESKTOP/"smoke.gd"


def host_files():
    files = [Path("tools/probe_dupre_native_desktop.py"),SCENE,DESKTOP/"host.gd",ARCHIVE,
             Path("scripts/sandbox/board_sandbox.gd"),Path("scenes/sandbox/board_sandbox.tscn"),
             Path("scenes/chess_game.tscn"),Path("scripts/state/chess_game_record.gd"),
             Path("scripts/state/chess_game_record_codec.gd")]
    return {str(p):digest(p) for p in files}


def rules():
    return sha({str(p):digest(p) for p in Path("scripts/core/pure").glob("*.gd")})


def verify(rows, build):
    require(set(rows)=={"opening","automatic","knight_white","slime27"},"Incomplete sandbox checks")
    # The in-memory JSON round trip returns numeric coordinates as floats.
    opening = [(r["move"]["from"],r["move"]["target"],r["move"]["path"]) for r in rows["opening"]]
    require(opening==[([6,1],[5,1],[[5,1]]),([0,1],[2,2],[[2,2]])],"Opening route mismatch")
    require(rows["automatic"]["move"]["color"]=="black","Wrong automatic controller")
    compare(rows["knight_white"]["selections"],[dict(kind="promotion",option="knight")])
    for row in rows["opening"]+[rows["automatic"],rows["knight_white"],rows["slime27"]]:
        p = row["preview"]
        require(p["build"]==build and p["rules"]==rules() and p["study"]=="development"
                and 0<p["elapsed_us"]<=7000000,"Invalid decision provenance")
        if row is rows["slime27"]:
            require(p["player"]=="emergency" and p["depth"]==0 and p["fallback"]==p["stop"]=="unsupported",
                    "Unsupported board mislabeled")
        else:
            require(p["depth"]==5 and p["player"]=="worker" and not p["fallback"] and p["stop"]=="completed",
                    "Unexpected fallback")


def smoke(godot,previous,worker,out):
    require(Path.cwd() not in out.parents and Path.cwd()!=out,"Use a new temporary directory")
    out.mkdir(parents=True)
    report = read(worker/"checks.json")
    compare(report["protocol"],read(ARCHIVE)["protocol"])
    compare(report["protocol"]["sources"],sources())
    native = report["worker"]
    extension = worker/"worker.gdextension"
    require(output(godot,"--version")==native["godot"] and digest(extension)==native["config"] and
            digest(worker/"libdupre_worker.dylib")==native["library"],"Changed host or worker")
    cases = [dict(id=r["id"],position=r["position"]) for r in reference_inputs(previous)[0]
             if r["id"] in ("knight_white","slime27")]
    data = dict(build=native["library"],rules=rules(),cases=cases)
    src,dst = out/"input.json",out/"output.json"
    save(src,data)
    cmd = [godot,"--headless","--path",".","--log-file",out/"desktop.log","--script",
           "res://"+str(SCENE),"--",src,dst]
    run = subprocess.run(cmd,env=dict(os.environ,DUPRE_WORKER_EXTENSION=str(extension)),
                         capture_output=True,text=True,timeout=90)
    log = run.stdout+run.stderr
    errors = [line for line in log.splitlines() if ("ERROR" in line or "leaked" in line or "INVALID " in line)
              and 'Condition "ret != noErr"' not in line]
    require(not run.returncode and not errors and dst.exists(),str(errors[:8])+log[-700:])
    rows = read(dst)
    verify(rows,native["library"])
    evidence = dict(files=host_files(),inputs=sha(data),headless=True,rows=rows)
    (out/"smoke.json").write_text(json.dumps(evidence,indent=2)+"\n")
    print("Sandbox passed, automatic reply",move(rows["automatic"]["move"]))


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    for flag in ("coverage","worker","out"):
        ap.add_argument("--"+flag,required=True,type=Path)
    args = ap.parse_args()
    smoke(args.godot,args.coverage.resolve(),args.worker.resolve(),args.out.resolve())

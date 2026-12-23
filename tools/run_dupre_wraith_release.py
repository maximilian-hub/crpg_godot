"""Check a failed switch in a disposable copy, or play through the installed launcher."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save
from dupre_wraith_package import CACHE, CONFIG, LIB, SIX_CHECKS, verify
from install_dupre_wraith import (ACTIVE, ARCHIVE, DEFAULT_GODOT, LAUNCH, RELEASE, ROOT, SEVEN_COMMAND,
                                  SIX, SIX_COMMAND, change, launch, qualified, replace_launcher, selected,
                                  validate_six)
from run_dupre_slime_release import MISSING, process
from run_dupre_wraith_package import BOARD

CHECKS = ROOT/"checks.json"
START = ROOT/"start.gd"
KINGS = ["classic","cannon","necromancer","arakne","quarterly_initiative","slime","wraith"]


def sources():
    paths = [ARCHIVE,SIX_CHECKS,START,SIX_COMMAND,SEVEN_COMMAND,Path("tools/install_dupre_wraith.py"),
             Path("tools/run_dupre_wraith_release.py")]
    return {str(p):digest(p) for p in paths}


def recovery(trial,godot):
    # Test failures only inside a fresh copy. Never change the supplied project.
    compare(RELEASE,read(trial/"checks.json")["release"])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/"project"
        shutil.copytree(trial/"project",root,ignore=shutil.ignore_patterns("*.crpggame"))
        compare(SIX,selected(root))
        def broken(root,godot,target):
            config = root/CACHE/target/CONFIG
            held = root.parent/"held"
            config.rename(held)
            try: return launch(root,godot,target)
            finally: held.rename(config)
        try: change(root,godot,True,start=broken)
        except ValueError as exc:
            require("DUPRE WRAITH DISABLED" in str(exc) and MISSING in str(exc),str(exc))
        else: raise ValueError("Accepted broken startup")
        compare(SIX,selected(root))
        restored = launch(root,godot,None)
        # Reproduce the state after the atomic rename but before checking
        # startup. Even the local backup and all seven-king files can be lost.
        replace_launcher(root,SEVEN_COMMAND.read_bytes())
        (root/CACHE).rename(root.parent/"unavailable")
        compare(RELEASE,selected(root))
        recovered = change(root,godot,False)
        compare(SIX,selected(root))
        compare(SIX,(root/ACTIVE).read_text())
        return dict(failed=restored,interrupted=recovered,launcher=digest(root/LAUNCH))


def check_mirror(row,king,render):
    seven = king=="wraith"
    manifest = read(ARCHIVE)["manifest"]
    scene = CACHE/RELEASE/"preview.tscn" if seven else ROOT.parent/"slime/preview.tscn"
    compare(["res://"+str(scene),"DUPRÉ TEST · "+king.upper(),"Black · 5 ply · 7 s max",
             "classic",king+"_king",render,[1,2],"white"],
            [row[k] for k in ("scene","title","status","defaults","mirror","rendered","flags","human")])
    compare([s+"_king" for s in (KINGS if seven else KINGS[:-1])],row["kings"])
    decision = row["decision"]
    build = manifest["files"][LIB] if seven else read(SIX_CHECKS)["signed"]
    compare([RELEASE if seven else SIX,build,manifest["rules"],"development","worker","",5,"completed"],
            [decision[k] for k in ("release","build","rules","study","player","fallback","depth","stop")])
    require(0<decision["elapsed_us"]<=7000000 and decision["work"]>0,"No in-budget worker reply")
    for field,side,piece,start,end in (("first","white","pawn",[6,4],[4,4]),("reply","black","knight",[0,1],[2,2])):
        compare([side,piece,start,end,[end]],[row[field][k] for k in ("color","piece_type","from","target","path")])
    require(row["summary"].startswith("Black · Test · 5 ply · "),"Missing reply label")


def mirror(godot,out,king,render):
    root = Path.cwd()
    compare(SIX,(root/ACTIVE).read_text())
    compare(RELEASE if king=="wraith" else SIX,selected(root))
    validate_six(root,SIX,godot)
    if king=="wraith": compare(qualified(read(ARCHIVE)),verify(root,RELEASE,godot))
    args = ["--max-fps","60"] if render else ["--headless"]
    run = subprocess.run([root/LAUNCH,*args,"--audio-driver","Dummy","--log-file",out/"game.log",
                          "--script",START.resolve(),"--",king],env=dict(os.environ,GODOT=str(godot)),
                         capture_output=True,text=True,timeout=75)
    log = run.stdout+run.stderr
    (out/"console.txt").write_text(log)
    errors = [s for s in log.splitlines() if ("ERROR" in s or "leaked" in s or "INVALID " in s)
              and 'Condition "ret != noErr"' not in s]
    marker = "DUPRE "+king.upper()+" READY "+selected(root)
    require(not errors and not run.returncode and marker in log,str(errors[:4])+log[-500:])
    result, = [json.loads(s[len("MIRROR CHECK "):]) for s in log.splitlines() if s.startswith("MIRROR CHECK ")]
    check_mirror(result,king,render)
    return result


def validate(record):
    compare(sources(),record["sources"])
    compare(dict(gameplay="pass",max_fps=10),record["sandbox"])
    compare(dict(failed="DUPRE SLIME READY "+SIX,interrupted="DUPRE SLIME READY "+SIX,
                 launcher=digest(SIX_COMMAND)),record["recovery"])
    for case,king in (("first","wraith"),("rollback","slime"),("restored","wraith"),("window","wraith")):
        check_mirror(record[case],king,case=="window")
        if king=="wraith":
            for key in ("first","reply"): compare(record["first"][key],record[case][key])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,default=os.environ.get("GODOT") or DEFAULT_GODOT)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--from-trial",type=Path,help="Rehearsal directory for the recovery test")
    parser.add_argument("case",choices=["recovery","first","rollback","restored","window","sandbox","report"])
    args = parser.parse_args()
    godot = args.godot.resolve()
    out = args.out.resolve()/args.case
    out.mkdir(parents=True)
    if args.case=="recovery":
        if not args.from_trial: parser.error("recovery needs --from-trial")
        result = recovery(args.from_trial,godot)
    elif args.case=="sandbox":
        # This gameplay test quits a few frames after triggering hurt.wav.
        # Allow the audio to finish. No AI timing is measured in this scene.
        process(godot,Path.cwd(),out,["--max-fps","10",BOARD])
        require("BOARD SANDBOX CHARACTERIZATION: PASS" in (out/"console.txt").read_text(),"Sandbox failed")
        result = dict(gameplay="pass",max_fps=10)
    elif args.case=="report":
        compare(RELEASE,selected(Path.cwd()))
        result = {key:read(out.parent/key/"result.json") for key in
                  ("recovery","first","rollback","restored","window","sandbox")}
        result["sources"] = sources()
        validate(result)
    else:
        result = mirror(godot,out,"slime" if args.case=="rollback" else "wraith",args.case=="window")
    save(out/"result.json",result)
    print(args.case,"passed")

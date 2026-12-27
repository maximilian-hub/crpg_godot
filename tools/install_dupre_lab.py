"""Install or check the approved Minotaur preview. Independent of Wraith, Slime and the game."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_dupre_engine import LIB, SRC, build, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_baseline import engine as historical_source
from dupre_finish import ROOT as FINISH
from dupre_lab_package import CACHE, LAUNCH, TESTED, assemble, valid, validate, version
from dupre_supplement import digest, read, require, sha
from qualify_dupre_lab import EVIDENCE, compare_runs

DEFAULT = Path("../Godot 4.5.2.app/Contents/MacOS/Godot")


def approved():
    known = read(TESTED)
    release = valid(known["release"])
    compare(known["version"],version())
    compare(known["evidence"],{p.name:digest(p) for p in EVIDENCE})
    compare(known["measured"],compare_runs(*(read(p) for p in EVIDENCE),release))
    require(str(CACHE/release/"preview.tscn") in LAUNCH.read_text() and os.access(LAUNCH,os.X_OK),
            "Launcher must select the tested release")
    return known


def verify(godot,package,known):
    compare(known["release"],package.name)
    manifest = validate(package,godot)
    compare([known["worker"],known["rules"],known["godot"]],
            [manifest["files"][LIB],manifest["rules"],manifest["godot"]])


def from_source(godot,folder,*,archived=False):
    # Later experiments may have changed src. Recreate only this revision.
    wanted = version()["source"]
    src = SRC
    if archived or sha(files(src))!=wanted:
        src = historical_source(folder/"previous")
        apply(src,FINISH/"changes.diff")
    compare(wanted,sha(files(src)))
    build(folder/"engine",src,drivers=(),godot=godot)
    return assemble(godot,folder/"engine",folder,src)


def install(godot,package=None,verify_only=False):
    known = approved()
    dest = CACHE/known["release"]
    if not verify_only and not dest.exists():
        CACHE.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            root = Path(tmp)
            if package is None:
                package = from_source(godot,root)
            verify(godot,package,known)
            stage = root/"staged"/dest.name
            shutil.copytree(package,stage)
            verify(godot,stage,known)
            stage.rename(dest)
    verify(godot,dest,known)
    return dest


def smoke(godot,release,window=False):
    with tempfile.TemporaryDirectory() as tmp:
        flags = ["--max-fps","60"] if window else ["--headless"]
        p = subprocess.run([LAUNCH.resolve(),*flags,"--audio-driver","Dummy","--quit-after","24",
                            "--log-file",Path(tmp)/"launch.log"],capture_output=True,text=True,
                            env=dict(os.environ,GODOT=str(godot)),timeout=60)
    log = p.stdout+p.stderr
    errors = [line for line in log.splitlines() if any(w in line for w in ("ERROR","leaked","DISABLED"))
              and 'Condition "ret != noErr"' not in line]
    marker = "DUPRE LAB READY "+release
    require(p.returncode==0 and not errors and marker in log,str(errors[:4])+log[-440:])
    return marker


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,default=os.environ.get("GODOT",DEFAULT))
    parser.add_argument("--package",type=Path,help="Existing certified package for a local installation")
    parser.add_argument("--verify-only",action="store_true")
    parser.add_argument("--window",action="store_true",help="Use a real window for the launcher check")
    args = parser.parse_args()
    godot = args.godot.resolve()
    dest = install(godot,args.package,args.verify_only)
    print(smoke(godot,dest.name,args.window))

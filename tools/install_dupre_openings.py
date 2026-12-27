"""Install or verify the approved, independent Dupré Openings preview."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_dupre_book import PARENT, prepare as opening
from build_dupre_combined import prepare as combined
from build_dupre_engine import LIB, ROOT as ENGINE, build, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_baseline import engine as historical_source
from dupre_finish import ROOT as FINISH
from dupre_opening_package import CACHE, LAUNCH, TESTED, assemble, valid, validate, version
from dupre_supplement import read, require, sha
from install_dupre_lab import DEFAULT
from qualify_dupre_openings import EVIDENCE, compare_runs, evidence


def approved():
    known = read(TESTED)
    release = valid(known["release"])
    compare(known["version"],version())
    compare(known["evidence"],evidence())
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
    # Rebuild from the qualified versions even after new development.
    folder = folder.resolve()
    parent = ENGINE/"src"
    if archived or not parent.exists() or sha(files(parent))!=read(PARENT)["source"]:
        earlier = historical_source(folder/"previous")
        apply(earlier,FINISH/"changes.diff")
        parent = folder/"combined"
        combined(earlier,parent)
    src = folder/"source"
    compare(version()["source"],opening(parent,src))
    build(folder/"engine",src,drivers=(),godot=godot)
    return assemble(godot,folder/"engine",src,folder)


def install(godot,package=None,verify_only=False):
    known = approved()
    dest = CACHE/known["release"]
    if not verify_only and not dest.exists():
        CACHE.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            root = Path(tmp)
            if package is None: package = from_source(godot,root)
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
    marker = "DUPRE OPENINGS READY "+release
    require(p.returncode==0 and not errors and marker in log,str(errors[:4])+log[-440:])
    return marker


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,default=os.environ.get("GODOT",DEFAULT))
    parser.add_argument("--package",type=Path,help="Existing tested build")
    parser.add_argument("--verify-only",action="store_true")
    parser.add_argument("--window",action="store_true",help="Open a window for the launcher check")
    args = parser.parse_args()
    godot = args.godot.resolve()
    dest = install(godot,args.package,args.verify_only)
    print(smoke(godot,dest.name,args.window))

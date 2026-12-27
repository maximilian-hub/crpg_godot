"""Install or verify the signed Dupré Advanced desktop trial. Keep other releases intact."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import LIB, build, files
from check_dupre_native import compare
from dupre_advanced_package import CACHE, LAUNCH, TESTED, assemble, valid, validate
from dupre_advanced_source import COMPOSITION, CURRENT, restore
from dupre_supplement import read, require, sha
from install_dupre_lab import DEFAULT
from qualify_dupre_advanced import evidence, results


def approved():
    known = read(TESTED)
    release = valid(known["release"])
    compare(known["evidence"],evidence())
    compare(known["measured"],results(release,known["version"]))
    expected = 'scene="'+str(CACHE/release/"preview.tscn")+'"'
    require([expected]==[s for s in LAUNCH.read_text().splitlines() if s.startswith("scene=")]
            and os.access(LAUNCH,os.X_OK),"Check the launcher and its release")
    return known


def verify(godot,package,known):
    compare(known["release"],package.name)
    data = validate(package,godot,expected=known["version"])
    compare([known["worker"],known["rules"],known["godot"],known["measured"]["native"]["response_code"]],
            [data["files"][LIB],data["rules"],data["godot"],data["controller"]])


def from_source(godot,folder,*,archived=False):
    folder = folder.resolve()
    spec = read(COMPOSITION)
    src = CURRENT
    if archived or not src.is_dir() or sha(files(src))!=spec["source"]:
        src = restore(folder/"frozen")
    compare(spec["files"],files(src))
    build(folder/"engine",src,drivers=(),godot=godot)
    return assemble(godot,folder/"engine",src,spec,read(TESTED)["version"]["caps"],folder)


def install(godot,package=None,*,verify_only=False,rebuild=False):
    """Keep a good installed version usable through a failed compile or a bad copy."""
    require(sum(map(bool,(verify_only,package,rebuild)))<=1,"Select one installation mode")
    known = approved()
    dest = CACHE/known["release"]
    require(not dest.is_symlink(),"Unexpected link at installation")
    if verify_only: require(dest.exists(),"Missing preview. Run the installer without --verify-only.")
    if not verify_only and (rebuild or package is not None or not dest.exists()):
        CACHE.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=CACHE) as tmp:
            root = Path(tmp).resolve()
            if package is None: package = from_source(godot,root,archived=rebuild)
            verify(godot,package,known)
            if not dest.exists():
                stage = root/"copy"/dest.name
                shutil.copytree(package,stage)
                verify(godot,stage,known)
                stage.rename(dest)
    verify(godot,dest,known)
    return dest


def smoke(godot,release,window=False):
    with TemporaryDirectory() as tmp:
        flags = ["--max-fps","60"] if window else ["--headless"]
        run = subprocess.run([LAUNCH.resolve(),*flags,"--audio-driver","Dummy","--quit-after","24",
                              "--log-file",Path(tmp)/"launch.log"],capture_output=True,text=True,
                             env=dict(os.environ,GODOT=str(godot)),timeout=60)
    log = run.stdout+run.stderr
    errors = [line for line in log.splitlines() if any(s in line for s in ("ERROR","leaked","DISABLED"))
              and 'Condition "ret != noErr"' not in line]
    marker = "DUPRE ADVANCED READY "+release
    require(run.returncode==0 and not errors and marker in log,str(errors[:4])+log[-440:])
    return marker


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,default=os.environ.get("GODOT",DEFAULT))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--package",type=Path,help="Check and install this staged copy if absent")
    mode.add_argument("--verify-only",action="store_true",help="Check the existing installation")
    mode.add_argument("--rebuild",action="store_true",help="Also verify a fresh build from the archived source")
    parser.add_argument("--window",action="store_true",help="Render the short launcher test")
    args = parser.parse_args()
    godot = args.godot.resolve()
    dest = install(godot,args.package,verify_only=args.verify_only,rebuild=args.rebuild)
    print(smoke(godot,dest.name,args.window))

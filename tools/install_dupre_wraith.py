"""Switch only the experimental desktop launcher between the two qualified releases."""
import argparse
import fcntl
import os
from pathlib import Path
import shutil
import tempfile

from check_dupre_native import compare
from dupre_supplement import digest, read, require
from dupre_wraith_package import (CACHE, FILES, SIX, launch, original_hash, replace_launcher,
                                  validate_six, verify)
from install_dupre_slime import ACTIVE, LAUNCH
from run_dupre_wraith_package import ARCHIVE, validate_results

ROOT = Path("tools/dupre_preview/wraith")
SIX_COMMAND = ROOT.parent/"slime/launcher.txt"
SEVEN_COMMAND = ROOT/"launcher.txt"
SEVEN_HASH = "d3840e5dc3c9eab01a9798f1f40bf21be17ccdde5d6fd4c7165bb8b7921feeae"
RELEASE = "36fed8f515898338fc5ff78714edf9599b7e18d84e0e9c50704ca858bcbf847e"
DEFAULT_GODOT = Path("../Godot 4.5.2.app/Contents/MacOS/Godot")


def selected(root):
    path = root/LAUNCH
    require(path.is_file() and not path.is_symlink(),"Expected the experimental launcher")
    identity = digest(path)
    if identity==original_hash(): return SIX
    if identity==SEVEN_HASH: return RELEASE
    raise ValueError("Unrecognized launcher. Preserving local changes.")


def qualified(record):
    compare(RELEASE,record["release"])
    require("rendered" in record,"Missing window trial")
    validate_results(record)
    return record["manifest"]


def stage(root,godot,trial):
    manifest = qualified(read(ARCHIVE))
    target = root/CACHE/RELEASE
    if not target.exists():
        require(trial is not None,"No installed Wraith package. Supply --from-trial per the play guide.")
        compare(manifest,qualified(read(trial/"checks.json")))
        source = trial/"project"
        compare(manifest,verify(source,RELEASE,godot))
        with tempfile.TemporaryDirectory(dir=root/CACHE) as tmp:
            # Copy the signed bytes and approved files only. Publish all of them together.
            payload = Path(tmp)/"payload"
            for name in (*FILES,"build.json"):
                dest = payload/name
                dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(source/CACHE/RELEASE/name,dest)
                compare(RELEASE if name=="build.json" else manifest["files"][name],digest(dest))
            payload.rename(target)
    compare(manifest,verify(root,RELEASE,godot))


def change(root,godot,enable,trial=None,start=launch):
    # One atomic selector. Either recognized state can be rolled back even
    # after a hard stop, or after losing the entire Wraith cache.
    root = root.resolve()
    cache = root/CACHE
    cache.mkdir(parents=True,exist_ok=True)
    with (cache/"switch.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        previous = selected(root)
        compare(original_hash(),digest(SIX_COMMAND))
        compare(SIX,(root/ACTIVE).read_text())
        validate_six(root,SIX,godot)
        if enable:
            compare(SEVEN_HASH,digest(SEVEN_COMMAND))
            stage(root,godot,trial)
        desired = RELEASE if enable else SIX
        old = (root/LAUNCH).read_bytes()
        compare(previous,selected(root))
        if desired!=previous:
            replace_launcher(root,(SEVEN_COMMAND if enable else SIX_COMMAND).read_bytes())
        try:
            compare(desired,selected(root))
            marker = start(root,godot,RELEASE if enable else None)
            compare(("DUPRE WRAITH READY " if enable else "DUPRE SLIME READY ")+desired,marker)
            compare(desired,selected(root))
            compare(SIX,(root/ACTIVE).read_text())
            return marker
        except BaseException:
            if desired!=previous and selected(root)==desired:
                replace_launcher(root,old)
                compare(previous,selected(root))
            raise


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--activate",action="store_true")
    modes.add_argument("--rollback",action="store_true")
    parser.add_argument("--godot",type=Path,default=os.environ.get("GODOT") or DEFAULT_GODOT)
    parser.add_argument("--from-trial",type=Path,help="Completed rehearsal directory for first installation")
    args = parser.parse_args()
    if args.from_trial and not args.activate: parser.error("--from-trial requires --activate")
    print(change(Path.cwd(),args.godot.resolve(),args.activate,args.from_trial))

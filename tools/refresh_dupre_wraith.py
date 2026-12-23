"""Revalidate the installed Mac preview for the Wraith promotion rules change."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile

from install_dupre_slime import (ACTIVE, ARCHIVE, CACHE, CONFIG, LIB, LICENSE, PREVIOUS,
                                 compare, digest, previous, read, require, rules,
                                 save, switch, validate)

# Both pairs pin the complete manifest, including every input and signed binary.
RELEASE = "13b7a3dfae19a5640090abdf3e000174075a194514c8017d368a5e088227fbe6"
LEGACY = "3e1f8a8a432c1614f37704f4529bf55363fbc0e85b14bd62277bd4a7246fff57"
UPDATED = "3daea9d99f64e0998fedfdd64a053abead9d914d222ed003ca0b406025457e7b"


def manifest(source, expected, dest, new):
    compare(expected, digest(source))
    data = read(source)
    data["rules"] = rules()
    data["inputs"] = {name: digest(Path(name)) for name in data["inputs"]}
    save(dest, data)
    compare(new, digest(dest))


def refresh(godot, activate):
    root = Path.cwd()
    old = read(ARCHIVE)["release"]
    active = ACTIVE.read_text().strip() if ACTIVE.exists() else ""
    require(active in ("", old, RELEASE), "Unexpected active preview")
    legacy = PREVIOUS/"build.json"
    original = digest(legacy)
    require(original in (LEGACY, UPDATED), "Unknown legacy preview")
    with tempfile.TemporaryDirectory(dir=CACHE) as temp:
        stage = Path(temp)/"payload"
        if not (CACHE/RELEASE).exists():
            stage.mkdir()
            manifest(CACHE/old/"build.json", old, stage/"build.json", RELEASE)
            for name in (LIB, CONFIG, LICENSE):
                shutil.copy2(CACHE/old/name, stage/name)
            stage.rename(CACHE/RELEASE)
        validate(root, RELEASE, godot)
        if original == LEGACY:
            backup = CACHE/(LEGACY+".json")
            if not backup.exists(): shutil.copy2(legacy, backup)
            compare(LEGACY, digest(backup))
            updated = Path(temp)/"legacy.json"
            manifest(legacy, LEGACY, updated, UPDATED)
            shutil.copy2(legacy, Path(temp)/"original")
            os.replace(updated, legacy)
        try:
            previous(root, godot)
            switch(root, godot, RELEASE if activate else "")
        except BaseException:
            if original == LEGACY: os.replace(Path(temp)/"original", legacy)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--activate", action="store_true")
    mode.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    refresh(args.godot, args.activate)
    print("Preview ready", ACTIVE.read_text().strip() or "legacy")

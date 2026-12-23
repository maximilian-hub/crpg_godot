"""Sign and switch the opt-in Intel Mac preview. Never overwrite the five-king cache."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save
from install_dupre_preview import CACHE as PREVIOUS
from probe_dupre_native_desktop import rules
from run_dupre_slime_desktop import (ARCHIVE as DESKTOP, CONFIG, HANDOFF, LIB, OPENING, PREVIEW,
                                     ROOT as TRIAL, output, verify as verify_desktop)
from run_dupre_native_slime import ROOT as SLIME, sources as slime_sources

ROOT = PREVIEW/"slime"
ARCHIVE = ROOT/"checks.json"
CACHE = Path(".cache/dupre_slime")
LAUNCH = Path("Play Experimental Dupre.command")
LICENSE = "cJSON-LICENSE.txt"
ACTIVE = CACHE/"active"


def inputs():
    paths = [ROOT/f for f in ("preview.gd","preview.tscn","runtime.gd")]
    paths += [Path("tools/dupre_native")/name for name in
              ("desktop/host.gd","handoff/cpu.gd","slime/cpu.gd","worker/cpu.gd","worker/ticket.gd")]
    paths += [Path("scripts/sandbox/board_sandbox.gd"),Path("scenes/sandbox/board_sandbox.tscn")]
    for folder in ("core","ai","state"):
        paths.extend((Path("scripts")/folder).rglob("*.gd"))
    return {str(p):digest(p) for p in sorted(paths)}


def validate_source(godot,folder):
    verify_desktop(read(DESKTOP))
    require(read(DESKTOP)["rendered"],"Missing rendered evidence")
    compare(read(HANDOFF),read(folder/"checks.json"))
    compare(read(SLIME/"checks.json")["sources"],slime_sources())
    reference = read(OPENING/"worker.json")["worker"]
    compare(reference["godot"],output(godot,"--version"))
    compare(reference["config"],digest(folder/CONFIG))
    compare(read(DESKTOP)["build"],digest(folder/LIB))


def validate(root,release,godot):
    require(len(release)==64 and all(c in "0123456789abcdef" for c in release),"Invalid release")
    path = root/CACHE/release
    compare(release,digest(path/"build.json"))
    data = read(path/"build.json")
    compare("slime-1",data["version"])
    compare(output(godot,"--version"),data["godot"])
    compare(read(DESKTOP)["build"],data["worker"])
    compare(read(OPENING/"worker.json")["worker"]["config"],data["config"])
    compare(rules(),data["rules"])
    compare(inputs(),data["inputs"])
    for name,h in data["inputs"].items(): compare(h,digest(root/name),name)
    for name,key in ((LIB,"build"),(CONFIG,"config"),(LICENSE,"license")):
        compare(data[key],digest(path/name),name)
    subprocess.run(["codesign","--verify","--strict",path/LIB],check=True)
    return data


def prepare(root,godot,folder):
    validate_source(godot,folder)
    cache = root/CACHE
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        stage = Path(temp)/"payload"
        stage.mkdir()
        for name in (LIB,CONFIG): shutil.copyfile(folder/name,stage/name)
        lib = stage/LIB
        lib.chmod(0o755)
        worker = digest(lib)
        compare(read(DESKTOP)["build"],worker)
        compare(read(OPENING/"worker.json")["worker"]["config"],digest(stage/CONFIG))
        compare("x86_64",output("lipo","-archs",lib))
        deps = output("otool","-L",lib).splitlines()[2:]
        require(deps and all(s.strip().startswith(("/usr/lib/","/System/")) for s in deps),str(deps))
        subprocess.run(["codesign","--sign","-","--identifier","com.crpg.dupre.slime",lib],check=True)
        license_file = Path(output("pkg-config","--variable=libdir","libcjson")).parent/"LICENSE"
        shutil.copyfile(license_file,stage/LICENSE)
        save(stage/"build.json",dict(version="slime-1",build=digest(lib),worker=worker,config=digest(stage/CONFIG),
                                     license=digest(stage/LICENSE),inputs=inputs(),godot=output(godot,"--version"),
                                     rules=rules()))
        release = digest(stage/"build.json")
        if not (cache/release).exists(): stage.rename(cache/release)
    validate(root,release,godot)
    return release


def pointer(root,content):
    active = root/ACTIVE
    active.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=active.parent) as work:
        p = Path(work)/"active"
        p.write_bytes(content)
        os.replace(p,active)


def previous(root,godot):
    path = root/PREVIOUS
    data = read(path/"build.json")
    compare(read(OPENING/"worker.json")["worker"]["library"],data["worker"])
    compare(data["build"],digest(path/LIB))
    compare(data["config"],digest(path/CONFIG))
    compare(data["godot"],output(godot,"--version"))
    compare(data["rules"],rules())
    for name,h in data["inputs"].items(): compare(h,digest(root/name),name)
    subprocess.run(["codesign","--verify","--strict",path/LIB],check=True)


def launch(root,godot,release):
    with tempfile.TemporaryDirectory() as work:
        proc = subprocess.run([root/LAUNCH,"--headless","--audio-driver","Dummy","--quit-after","12",
                               "--log-file",Path(work)/"start.log"],cwd=root,env=dict(os.environ,GODOT=godot),
                              capture_output=True,text=True,timeout=60)
    log = proc.stdout+proc.stderr
    errors = [s for s in log.splitlines() if ("ERROR" in s or "leaked" in s)
              and 'Condition "ret != noErr"' not in s]
    require(not proc.returncode and not errors and "DUPRE SLIME DISABLED" not in log,
            str(errors[:3])+log[-600:])
    require(("DUPRE SLIME READY "+release in log) if release else ("DUPRE SLIME READY" not in log),
            "Launcher selected the wrong preview "+log[-700:])


def switch(root,godot,release):
    if release: validate(root,release,godot)
    else: previous(root,godot)
    old = (root/ACTIVE).read_bytes() if (root/ACTIVE).exists() else b""
    pointer(root,release.encode())
    try:
        launch(root,godot,release)
    except BaseException:
        pointer(root,old)
        raise


def main(args):
    root = Path.cwd()
    if args.rollback:
        switch(root,args.godot,"")
        print("Five-king preview restored")
        return
    from run_dupre_slime_release import verify
    report = read(ARCHIVE)
    verify(report)
    release = report["release"]
    if args.handoff: compare(release,prepare(root,args.godot,args.handoff))
    switch(root,args.godot,release)
    print("Slime preview active",release)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--handoff",type=Path)
    mode.add_argument("--activate",action="store_true",help="Reactivate the verified local Slime build")
    mode.add_argument("--rollback",action="store_true",help="Restore the previous promotion repair")
    main(parser.parse_args())

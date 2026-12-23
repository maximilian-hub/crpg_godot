"""Create a self-contained local Wraith package for a separate Godot project."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save
from dupre_wraith_display import ROOT as DISPLAY, candidate, current, label_build
from install_dupre_slime import (ACTIVE, ARCHIVE as SIX_CHECKS, CONFIG, LAUNCH, LIB,
                                 LICENSE, output, rules, validate as validate_six)
from refresh_dupre_wraith import RELEASE as SIX
from run_dupre_wraith_display import ARCHIVE as TRIAL, sources as trial_sources

ROOT = DISPLAY.parent/"package"
CACHE = Path(".cache/dupre_wraith")
BACKUP = CACHE/"six.command"
SCENE = ("preview.tscn","preview.gd","host.gd","ordered/base.gd","ordered/guard.gd",
         "ordered/slime.gd","ordered/ticket.gd")
FILES = (*SCENE,"runtime.gd",CONFIG,LIB,LICENSE)
IDENTIFIER = "com.crpg.dupre.wraith"


def inputs(root):
    paths = [Path("scenes/sandbox/board_sandbox.tscn"),Path("scenes/chess_game.tscn"),
             Path("scripts/view/chess_king_death_effect.gd"),Path("scripts/view/chess_presentation_adapter.gd")]
    for folder in ("core","ai","state","pieces","sandbox"):
        paths.extend(p.relative_to(root) for p in (root/"scripts"/folder).rglob("*.gd"))
    return {str(p):digest(root/p) for p in sorted(paths)}


def dependencies(lib):
    compare("x86_64",output("lipo","-archs",lib))
    deps = [s.strip() for s in output("otool","-L",lib).splitlines()[2:]]
    require(deps and all(s.startswith(("/usr/lib/","/System/")) for s in deps),str(deps))
    return deps


def package_scene(candidate_dir,payload):
    # Keep just the player and view chain. Use paths relative to each script
    # so the package can move between projects without any external files.
    (payload/"ordered").mkdir()
    for name in SCENE:
        source = (candidate_dir/name).read_text()
        prefix = str(candidate_dir/Path(name).parent)+"/"
        source = source.replace(prefix,"")
        if name=="preview.gd":
            compare(1,source.count("Runtime.load_local()"))
            source = source.replace("Runtime.load_local()","Runtime.new().load_local()")
        require(str(candidate_dir) not in source,"External path in "+name)
        (payload/name).write_text(source)
    shutil.copyfile(ROOT/"runtime.gd",payload/"runtime.gd")


def files(path):
    return {k:digest(path/k) for k in FILES}


def verify(root,release,godot):
    require(len(release)==64 and all(c in "0123456789abcdef" for c in release),"Bad release ID")
    path = root/CACHE/release
    compare(release,digest(path/"build.json"))
    data = read(path/"build.json")
    trial = read(TRIAL)
    compare(["wraith-1",trial["labels"]["build"],trial["libraries"]["seven"]],
            [data["version"],data["tested"],data["worker"]])
    compare(output(godot,"--version"),data["godot"])
    compare(rules(),data["rules"])
    compare(inputs(Path.cwd()),data["inputs"])
    compare(data["inputs"],inputs(root))
    compare(files(path),data["files"])
    compare(data["dependencies"],dependencies(path/LIB))
    subprocess.run(["codesign","--verify","--strict","-R=identifier \""+IDENTIFIER+"\"",path/LIB],check=True)
    return data


def original_hash():
    return read(SIX_CHECKS)["sources"][str(LAUNCH)]


def prepare(root,godot,wins):
    root = root.resolve()
    require(root!=Path.cwd() and Path.cwd() not in root.parents,"Use a separate imported project")
    compare(original_hash(),digest(root/LAUNCH))
    compare(SIX,(root/ACTIVE).read_text())
    prior = validate_six(root,SIX,godot)
    trial = read(TRIAL)
    compare(trial["sources"],trial_sources())
    compare(inputs(Path.cwd()),inputs(root))
    cache = root/CACHE
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        staging = Path(tmp)/"source"
        staging.mkdir()
        identity = label_build(staging,candidate(staging,wins,current(godot)))
        compare(trial["labels"]["build"],identity)
        payload = Path(tmp)/"payload"
        payload.mkdir()
        package_scene(staging,payload)
        for name in (LIB,CONFIG): shutil.copyfile(staging/"cache"/identity/name,payload/name)
        lib = payload/LIB
        lib.chmod(0o755)
        compare(trial["libraries"]["seven"],digest(lib))
        compare(prior["config"],digest(payload/CONFIG))
        deps = dependencies(lib)
        license_path = Path(output("pkg-config","--variable=libdir","libcjson")).parent/"LICENSE"
        compare(prior["license"],digest(license_path))
        shutil.copyfile(license_path,payload/LICENSE)
        subprocess.run(["codesign","--sign","-","--identifier",IDENTIFIER,lib],check=True)
        save(payload/"build.json",dict(version="wraith-1",tested=identity,worker=trial["libraries"]["seven"],
             files=files(payload),godot=prior["godot"],rules=prior["rules"],dependencies=deps,inputs=inputs(root)))
        release = digest(payload/"build.json")
        if not (cache/release).exists(): payload.rename(cache/release)
    verify(root,release,godot)
    if not (root/BACKUP).exists(): shutil.copy2(root/LAUNCH,root/BACKUP)
    compare(original_hash(),digest(root/BACKUP))
    return release


def launcher(root,release):
    compare(original_hash(),digest(root/BACKUP))
    original = (root/BACKUP).read_bytes()
    if not release: return original
    old = b'tools/dupre_preview/slime/preview.tscn'
    compare(1,original.count(old))
    return original.replace(old,str(CACHE/release/"preview.tscn").encode())


def replace_launcher(root,content):
    with tempfile.TemporaryDirectory(dir=root/CACHE) as tmp:
        new = Path(tmp)/"launch"
        new.write_bytes(content)
        new.chmod(0o755)
        os.replace(new,root/LAUNCH)


def launch(root,godot,release,render=False):
    options = ["--max-fps","60"] if render else ["--headless"]
    with tempfile.TemporaryDirectory() as tmp:
        run = subprocess.run([root/LAUNCH,*options,"--audio-driver","Dummy","--quit-after","15",
                              "--log-file",Path(tmp)/"start.log"],cwd=root,env=dict(os.environ,GODOT=godot),
                             capture_output=True,text=True,timeout=60)
    log = run.stdout+run.stderr
    errors = [s for s in log.splitlines() if ("ERROR" in s or "leaked" in s or "DISABLED" in s)
              and 'Condition "ret != noErr"' not in s]
    require(not run.returncode and not errors,str(errors[:4])+log[-620:])
    marker = "DUPRE WRAITH READY "+release if release else "DUPRE SLIME READY "+SIX
    require(marker in log,"Launcher selected the wrong scene "+log[-500:])
    return marker


def switch(root,godot,release,enable,render=False,start=launch):
    # The launcher is the only switch. The earlier cache is never written.
    root = root.resolve()
    require(root!=Path.cwd() and Path.cwd() not in root.parents,"Rehearse outside the source project")
    compare(SIX,(root/ACTIVE).read_text())
    validate_six(root,SIX,godot)
    if enable: verify(root,release,godot)
    old = launcher(root,None if enable else release)
    require((root/LAUNCH).read_bytes()==old,"Unexpected launcher. Refusing to replace it.")
    target = release if enable else None
    replace_launcher(root,launcher(root,target))
    try:
        return start(root,godot,target,render)
    except BaseException:
        replace_launcher(root,old)
        raise

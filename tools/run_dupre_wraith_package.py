"""Rehearse the opt-in package and rollback in a freshly imported Intel Mac project."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save
from dupre_wraith_display import ENDING, PREVIEW, READY, ROOT as DISPLAY, cases, controller, options, prior
from dupre_wraith_package import (CACHE, ROOT, SIX, TRIAL, current, launch, original_hash, prepare, switch, verify)
from dupre_wraith_package_checks import grade
from install_dupre_slime import ACTIVE, CACHE as SIX_CACHE, CONFIG, LAUNCH, LIB, LICENSE
from run_dupre_wraith_display import compare_move, validate_controls
from run_dupre_slime_release import CHANGED, H, MISMATCH, MISSING, copy_project, process

ARCHIVE = ROOT/"checks.json"
BOARD = Path("tests/sandbox/board_sandbox_characterization.tscn")
FAULTS = dict(missing=MISSING,library=MISMATCH,config=MISMATCH,license=MISSING,manifest=MISMATCH,
              controller=MISMATCH,rules=CHANGED,valid="")


def protect(root):
    require(root.resolve()==root and root.name=="project" and root.parent!=Path.cwd() and
            Path.cwd() not in root.parents and root not in Path.cwd().parents,"Use the isolated rehearsal project")


def clone(godot,out):
    root = copy_project(out,godot)
    protect(root)
    shutil.copytree(SIX_CACHE/SIX,root/SIX_CACHE/SIX)
    shutil.copy2(ACTIVE,root/ACTIVE)
    return root


def redirect(release):
    return [("res://"+str(PREVIEW/f),"res://"+str(CACHE/release/f)) for f in ("preview.tscn","preview.gd")]


def started(root,godot,release):
    # Drop the configuration between validation and the actual launcher call.
    # This exercises a genuine disabled-player startup, including recovery.
    config = root/CACHE/release/CONFIG
    held = root.parent/"held.gdextension"
    def fail(root,godot,release,render):
        config.rename(held)
        try: return launch(root,godot,release,render)
        finally: held.rename(config)
    try: switch(root,godot,release,True,start=fail)
    except ValueError as exc:
        require("DUPRE WRAITH DISABLED" in str(exc) and MISSING in str(exc),str(exc))
    else: raise ValueError("Missing configuration passed startup")
    compare(original_hash(),digest(root/LAUNCH))
    return launch(root,godot,None)


def loader(godot,root,release,out):
    protect(root)
    out.mkdir()
    probe = out/"loader.gd"
    prior.substitute(H/"loader.gd",probe,redirect(release))
    path = root/CACHE/release
    tests = dict(missing=path/LIB,library=path/LIB,config=path/CONFIG,license=path/LICENSE,
                 manifest=path/"build.json",controller=path/"ordered/ticket.gd",
                 rules=root/"scripts/core/pure/classic_chess_core.gd",valid=None)
    observed = {}
    for name,file in tests.items():
        print("Loader",name,flush=True)
        folder = out/name
        folder.mkdir()
        dst = folder/"result.json"
        held = folder/"original"
        if file: file.rename(held)
        try:
            if name=="library": shutil.copyfile(root/SIX_CACHE/SIX/LIB,file)
            elif name in ("config","controller","manifest","rules"): file.write_bytes(held.read_bytes()+b"\n")
            if file:
                try: verify(root,release,godot)
                except (ValueError,FileNotFoundError): pass
                else: raise ValueError("Installer accepted "+name)
            process(godot,root,folder,["--script",probe,"--",dst])
        finally:
            if file: held.replace(file)
        valid = name=="valid"
        observed[name] = read(dst)
        compare(dict(message=FAULTS[name],selected=valid,loaded=valid,disabled=not valid,
                     regular=not valid,worker=valid),observed[name],name)
    verify(root,release,godot)
    save(out/"checks.json",observed)


def ordinary(godot,root,out):
    # The normal sandbox must still start with the native cache present.
    protect(root)
    out.mkdir()
    (root/BOARD.parent).mkdir(exist_ok=True,parents=True)
    for p in (BOARD,BOARD.with_suffix(".gd")): shutil.copy2(p,root/p)
    process(godot,root,out,[BOARD])
    require("BOARD SANDBOX CHARACTERIZATION: PASS" in (out/"console.txt").read_text(),"Regular sandbox")
    print("Regular sandbox passed",flush=True)


def faults(godot,out):
    root = out/"project"
    protect(root)
    release = (out/"id").read_text()
    restored = started(root,godot,release)
    print("Reverted failed launch",restored,flush=True)
    save(out/"failed.json",dict(restored=restored,launcher=digest(root/LAUNCH)))
    loader(godot,root,release,out/"loader")
    ordinary(godot,root,out/"ordinary")


def scripts(out,worker,wins,release):
    # Redirect the inherited observers to the real packaged resources.
    # All of the code the player uses remains under its signed release ID.
    panel = out/"seven"
    panel.mkdir(parents=True)
    prior.substitute(PREVIEW/"check.gd",panel/"base.gd",redirect(release))
    for source,target,original,local in (
            (READY/"scene.gd","scene.gd",PREVIEW/"check.gd","base.gd"),
            (DISPLAY/"clock.gd","clock.gd",READY/"scene.gd","scene.gd")):
        prior.substitute(source,panel/target,[("res://"+str(original),str(panel/local))])
    fixtures,faults = cases(worker,wins)
    keys = options("seven")
    save(panel/"cases.json",{k:fixtures[k] for k in keys})
    save(panel/"options.json",dict(order=keys,turns={k:5 for k in ENDING},
         faults={k:faults[k] for k in keys if k in faults},images=["wraith43","boundary.white","zero.white","queen20"]))
    save(out/"takeover.json",{k:fixtures[k] for k in ("ambush.white","chase.white","chase.black")})
    cpu = out/"controls"
    controller(out,cpu)
    (cpu/"clock.gd").rename(cpu/"controls.gd")
    prior.substitute(DISPLAY/"automatic.gd",cpu/"automatic.gd",[
        ("res://"+str(DISPLAY/"controls.gd"),str(cpu/"controls.gd"))])
    prior.substitute(ROOT/"takeover.gd",cpu/"clock.gd",[
        ("res://"+str(DISPLAY/"automatic.gd"),str(cpu/"automatic.gd"))])


def play(godot,out,worker,wins,render):
    root = out/"project"
    protect(root)
    release = (out/"id").read_text()
    folder = out/("rendered" if render else "headless")
    scripts(folder,worker,wins,release)
    # Return to the original six-king launcher even on a failed scene check.
    log = [switch(root,godot,release,True,render)]
    try:
        for name in ("seven","controls"):
            work = folder/name
            print(folder.name,name,flush=True)
            process(godot,root,work,["--script",work/"clock.gd","--",work],render)
            game = read(work/"results.json")
            compare([],game["errors"])
            compare(render,game["rendered"])
            print(name,len(game["results"]),"observations",flush=True)
    finally:
        log.append(switch(root,godot,release,False,render))
    compare(original_hash(),digest(root/LAUNCH))
    print("Rollback",log[-1],flush=True)
    save(folder/"launch.json",log)


def sources():
    paths = [ROOT/"runtime.gd",ROOT/"takeover.gd",H/"loader.gd",BOARD,BOARD.with_suffix(".gd"),TRIAL,
             Path(__file__),Path("tools/dupre_wraith_package.py"),Path("tools/dupre_wraith_package_checks.py"),
             Path("tools/dupre_wraith_display.py"),Path("tools/run_dupre_wraith_display.py"),
             Path("tools/run_dupre_slime_release.py"),Path("tools/install_dupre_slime.py")]
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths}


def validate_results(data):
    compare(sources(),data["sources"])
    release = data["release"]
    manifest = data["manifest"]
    # The launcher selects the hash of the actual (ordered) manifest bytes.
    compare(release,sha256((json.dumps(manifest,separators=(",",":"))+"\n").encode()).hexdigest())
    compare("wraith-1",manifest["version"])
    compare("pass",data["sandbox"])
    compare(digest(ROOT/"runtime.gd"),manifest["files"]["runtime.gd"])
    compare(["DUPRE SLIME READY "+SIX,original_hash()],
            [data["rollback"]["restored"],data["rollback"]["launcher"]])
    prior = read(TRIAL)
    compare(prior["labels"]["build"],manifest["tested"])
    compare(prior["libraries"]["seven"],manifest["worker"])
    six = "DUPRE SLIME READY "+SIX
    compare(sorted(FAULTS),sorted(data["loader"]))
    for name,message in FAULTS.items():
        valid = name=="valid"
        compare(dict(disabled=not valid,loaded=valid,message=message,regular=not valid,
                     selected=valid,worker=valid),data["loader"][name],name)
    for mode in ("headless","rendered"):
        if mode=="rendered" and mode not in data: continue
        run = data[mode]
        compare(["DUPRE WRAITH READY "+release,six],run["launch"])
        compare([48,18],[run["replay"]["primaries"],run["replay"]["answers"]])
        validate_controls(run["takeover"]["controls"])
        compare(prior["rendered"]["takeover"]["controls"],run["takeover"]["controls"])
        old = prior["rendered"]["seven"]["decisions"]
        rows = run["panel"]["decisions"]
        compare(sorted(old),sorted(rows))
        for k,row in rows.items():
            if old[k]["player"]=="regular":
                compare(["regular",old[k]["source"],old[k]["label"]],[row["player"],row["source"],row["label"]])
            else: compare_move(row,old[k],True)
        compare(list(ENDING),[r["id"] for r in run["automatic"]["runs"]])


def inspect(godot,out):
    root = out/"project"
    protect(root)
    # Both launchers and release pointers must be back at the original version.
    for directory in (root,Path.cwd()):
        compare(original_hash(),digest(directory/LAUNCH))
        compare(SIX,(directory/ACTIVE).read_text())
    current(godot)
    release = (out/"id").read_text()
    manifest = verify(root,release,godot)
    require("BOARD SANDBOX CHARACTERIZATION: PASS" in (out/"ordinary/console.txt").read_text(),"Sandbox failed")
    return dict(sources=sources(),release=release,manifest=manifest,
                bytes=(root/CACHE/release/LIB).stat().st_size,rollback=read(out/"failed.json"),
                loader=read(out/"loader/checks.json"),sandbox="pass")


def report(godot,out,worker,wins,render):
    data = inspect(godot,out)
    if render: data["headless"] = read(out/"headless.json")["headless"]
    mode = "rendered" if render else "headless"
    data[mode] = grade(godot,out/mode,worker,wins,data["release"],data["manifest"],render)
    validate_results(data)
    if ARCHIVE.exists(): compare(read(ARCHIVE)["release"],data["release"])
    save(out/("checks.json" if render else "headless.json"),data)
    print(mode,data["release"],data[mode]["replay"],flush=True)


def run(godot,out,worker,wins,render):
    require(out!=Path.cwd() and Path.cwd() not in out.parents,"Use a separate temporary project")
    root = out/"project"
    if render:
        headless = read(out/"headless.json")
        validate_results(headless)
        compare(inspect(godot,out),{k:v for k,v in headless.items() if k!="headless"})
        require(not (out/"rendered").exists(),"Use the headless trial before rendering")
    else:
        out.mkdir()
        clone(godot,out)
        release = prepare(root,godot,wins)
        (out/"id").write_text(release)
        faults(godot,out)
    play(godot,out,worker,wins,render)
    report(godot,out,worker,wins,render)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","wins","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--render",action="store_true")
    args = parser.parse_args()
    run(args.godot.resolve(),args.out.resolve(),args.worker.resolve(),args.wins.resolve(),args.render)

"""Stage disposable desktop trials alongside the unmodified signed six-king preview."""
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_readiness import (CONFIG, LIB, PREVIEW, ROOT as READY, WINS, boards,
                                    candidate, controls, current, prior, stage)
from run_dupre_wraith_readiness import ARCHIVE, sources as ready_sources
from run_dupre_slime_release import process

ROOT = READY.parent/"display"
DESKTOP = READY.parents[1]/"slime_desktop/check.gd"
ARMS = ("six","risk","seven")
ENDING = ("pass_raise.black","pass_raise.white")
REGULAR = ("giant22","queen20")
PACK = ("wraith43","fork14","wraith42","mortar119")
LABELS = ("wraith43","boundary.white","zero.white","queen20")


def cases(worker,wins):
    pack,panel,_ = boards(worker)
    _,fixtures,_,faults = controls(worker,wins)
    fixtures.update({k:pack[k] for k in PACK+REGULAR})
    fixtures["ambush.white"] = panel["ambush.white"]
    return fixtures,faults


def options(arm):
    if arm=="six":
        keys = ("mortar119","wraith42")
    elif arm=="risk":
        keys = ENDING
    else:
        keys = PACK + ENDING + ("recover.white","recover.black","boundary.white","zero.white",
                                "expire.white","impact.insertion","impact.sorted") + REGULAR
    return list(keys)


def revision(path,original,manifest,library):
    cache = path/"cache"
    save(cache/"manifest.json",manifest)
    release = digest(cache/"manifest.json")
    dest = cache/release
    dest.mkdir()
    shutil.copyfile(cache/"manifest.json",dest/"build.json")
    shutil.copyfile(cache/original/CONFIG,dest/CONFIG)
    shutil.copyfile(library,dest/LIB)
    compare(manifest["build"],digest(dest/LIB))
    (cache/"active").write_text(release)
    return release


def earlier_worker(path,godot,wins):
    # Change only the library and the hashes bound to it in an external copy.
    original = candidate(path,wins,current(godot))
    compare(read(ARCHIVE)["builds"]["seven"],original)
    control = read(WINS)["control"]["library"]
    manifest = read(path/"cache/manifest.json")
    manifest.update(build=control,worker=control)
    return revision(path,original,manifest,wins/"risk"/LIB)


def label_build(path,original):
    # Preserve the measured build. Give the title-only change its own identity.
    preview = path/"preview.gd"
    prior.substitute(preview,preview,[("DUPRÉ TEST · SLIME","DUPRÉ TEST · WRAITH"),
                                     ("DUPRE SLIME READY","DUPRE WRAITH READY"),
                                     ("DUPRE SLIME DISABLED","DUPRE WRAITH DISABLED")])
    manifest = read(path/"cache/manifest.json")
    manifest["staged"]["preview.gd"] = sha(preview.read_text().replace(str(path),"<stage>"))
    return revision(path,original,manifest,path/"cache"/original/LIB)


def setup(godot,worker,wins,out):
    compare(read(ARCHIVE)["sources"],ready_sources())
    builds = stage(godot,wins,out)
    compare(read(ARCHIVE)["builds"],builds)
    risk = out/"risk"
    risk.mkdir()
    builds["risk"] = earlier_worker(risk,godot,wins)
    for p,refs in (("base.gd",("preview.gd","preview.tscn")),("scene.gd",("base.gd",))):
        prior.substitute(out/"seven"/p,risk/p,[(str(out/"seven"/f),str(risk/f)) for f in refs])
    save(out/"builds.json",builds)
    fixtures,faults = cases(worker,wins)
    save(out/"takeover.json",{k:fixtures[k] for k in ("ambush.white","chase.white","chase.black")})
    for arm in ARMS:
        directory = out/arm
        prior.substitute(ROOT/"clock.gd",directory/"clock.gd",[
            ("res://"+str(READY/"scene.gd"),str(directory/"scene.gd"))])
        keys = options(arm)
        save(directory/"cases.json",{k:fixtures[k] for k in keys})
        save(directory/"options.json",dict(order=keys,turns={k:5 for k in ENDING if k in keys},
             faults={k:faults[k] for k in keys if k in faults},
             images=[k for k in keys if k in ("wraith43","boundary.white","zero.white","queen20","wraith42")]))
    controller(out,out/"controls")
    return builds


def play(godot,out,arm,render):
    source = out/arm
    target = out/("rendered" if render else "headless")/arm
    target.mkdir(parents=True)
    for name in ("cases.json","options.json"): shutil.copyfile(source/name,target/name)
    print("Testing",target,flush=True)
    process(godot,Path.cwd(),target,["--script",source/"clock.gd","--",target],render)
    data = read(target/"results.json")
    compare(render,data["rendered"])
    compare([],data["errors"])
    print(arm,len(data["results"]),"decisions",flush=True)


CONTROLS = ("search","restart","queued","held","human.white","human.black",
            "promote.white","promote.black","split","raise","blink","fade",*ENDING)


def controller(out,folder,order=CONTROLS):
    source = out/"seven"
    folder.mkdir(parents=True)
    prior.substitute(DESKTOP,folder/"parent.gd",[
        ("res://"+str(PREVIEW/"check.gd"),str(source/"base.gd"))])
    prior.substitute(ROOT/"controls.gd",folder/"clock.gd",[
        ("res://"+str(DESKTOP),str(folder/"parent.gd"))])
    save(folder/"options.json",dict(order=list(order)))
    inputs = read(source/"cases.json")
    # Keep the additional inputs out of the measured Step panel.
    inputs.update(read(out/"takeover.json"))
    save(folder/"cases.json",inputs)


def run(godot,worker,wins,out,render,labels=False,frames=False):
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a fresh external directory")
    if frames: out = out/"frames"
    elif labels: out = out/"labels"
    out.mkdir()
    builds = setup(godot,worker,wins,out)
    if labels or frames:
        path = out/"seven"
        builds["seven"] = label_build(path,builds["seven"])
        save(out/"builds.json",builds)
        if frames:
            probe = out/"probe"
            controller(out,probe,(*ENDING,*reversed(ENDING)))
            (probe/"clock.gd").rename(probe/"controls.gd")
            prior.substitute(ROOT/"automatic.gd",probe/"clock.gd",[
                ("res://"+str(ROOT/"controls.gd"),str(probe/"controls.gd"))])
            play(godot,out,"probe",render)
            current(godot)
            return
        save(path/"options.json",dict(order=LABELS,images=LABELS,turns={},faults={"zero.white":"zero"}))
        data = read(path/"cases.json")
        save(path/"cases.json",{k:data[k] for k in LABELS})
    for arm in (("seven",) if labels else ("seven","risk","six","controls")):
        play(godot,out,arm,render)
    current(godot)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","wins","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--render",action="store_true")
    extra = parser.add_mutually_exclusive_group()
    extra.add_argument("--frames",action="store_true",help="Time Auto decisions and their animation frames separately")
    extra.add_argument("--labels",action="store_true",help="Run the corrected heading in a fresh labels subfolder")
    args = parser.parse_args()
    run(args.godot.resolve(),args.worker.resolve(),args.wins.resolve(),args.out.resolve(),args.render,args.labels,args.frames)

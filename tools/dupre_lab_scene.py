"""Exercise the exact signed scene outside the project. No active release pointer required."""
from pathlib import Path
from check_dupre_native import compare
from dupre_deeper_timed import prior
from dupre_engine_baseline import verified
from dupre_lab_package import ROOT, validate
from dupre_minotaur import controls, pairs
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_display import CONTROLS, DESKTOP, PREVIEW, READY, ROOT as DISPLAY
from run_dupre_slime_release import process
from run_dupre_wraith_targets import integers

BOTH = ["white","black"]
GROUPS = ("direct","hazards","openings","mixed","controls","ownership")


def cases(boards,name):
    base = boards.copy()
    # Both chapters have a "chase" fixture. The controls exercise promotion
    # under pursuit. The separate hazards panel exercises Rage on pursuit.
    for t in controls():
        if name=="hazards" and t["id"].startswith(("chase.","duel.")):
            base[t["id"]] = t["position"]
        if name=="direct" and t["id"].startswith(("trap.","lethal.")):
            base[t["id"]] = t["position"]
    faults = {}
    turns = {}
    paces = {}
    images = []
    if name=="direct":
        keys = ["charge48","win44","lethal.white","trap.white","lethal.black","trap.black"]
        turns["charge48"] = 2
        paces.update({"win44":BOTH,"lethal.black":["black"],"trap.white":["white"]})
        images = ["charge48","trap.white"]
    elif name=="hazards":
        keys = ["boundary.white","boundary.black","pass_raise.black","pass_raise.white","impact.sorted",
                "impact.insertion","chase.white","chase.black"]
        for k in keys:
            if k.startswith(("chase","boundary")): turns[k] = 2
            if k.startswith("pass_raise"): turns[k] = 5
            if k.endswith("white"): paces[k] = BOTH
        for key,fault in (("duel.white","expire"),("duel.black","zero"),("ambush.white","late")):
            keys.append(key)
            faults[key] = fault
        images = ["duel.white","boundary.white"]
    elif name=="openings":
        keys = ["start/"+a+"/"+b for a,b in pairs()]
        for k in keys:
            base[k] = None
            paces[k] = BOTH
            turns[k] = 2
        images = ["start/minotaur/minotaur"]
    elif name=="mixed":
        keys = ["8.white.queen","8.black.queen","wraith43","giant22","queen20"]
        paces = {"8.black.queen":BOTH,"wraith43":["white"],"giant22":BOTH}
        images = ["8.white.queen","giant22"]
    elif name=="ownership":
        keys = ["8.white.queen","8.black.queen","wraith43"]
    elif name=="controls":
        keys = ["wraith43","fork14","chase.white","chase.black","impact.sorted","pass_raise.white","pass_raise.black",
                "ambush.white"]
    else: raise ValueError(name)
    return {k:base[k] for k in keys},dict(order=list(CONTROLS) if name=="controls" else keys,
                         turns=turns,faults=faults,balanced=paces,images=images)


def harness(out,package,label):
    # Only dependency paths change, never the release or its CPU code.
    def replace(src,dst,dependencies):
        prior.substitute(src,out/dst,[("res://"+str(a),str(b)) for a,b in dependencies])
    first = PREVIEW/"check.gd"
    replace(first,"base.gd",[(PREVIEW/f,package/f) for f in ("preview.gd","preview.tscn")])
    if label in ("controls","ownership"):
        replace(DESKTOP,"parent.gd",[(first,out/"base.gd")])
        parent = "launch.gd" if label=="controls" else "controls.gd"
        replace(DISPLAY/"controls.gd",parent,[(DESKTOP,out/"parent.gd")])
        if label=="ownership":
            replace(ROOT/"ownership.gd","launch.gd",[(DISPLAY/"controls.gd",out/parent)])
    else:
        replace(READY/"scene.gd","scene.gd",[(first,out/"base.gd")])
        replace(DISPLAY/"clock.gd","clock.gd",[(READY/"scene.gd",out/"scene.gd")])
        replace(ROOT/"trials.gd","launch.gd",[(DISPLAY/"clock.gd",out/"clock.gd")])


def run(godot,baseline,package,out,names,render=False):
    verified(baseline)
    validate(package,godot)
    boards = read(baseline/"boards.json")
    out.mkdir()
    for label in names:
        cells,opts = cases(boards,label)
        folder = out/label
        folder.mkdir()
        save(folder/"cases.json",cells)
        save(folder/"options.json",opts)
        harness(folder,package,label)
        process(godot,Path.cwd(),folder,["--script",folder/"launch.gd","--",folder],render)
        data = integers(read(folder/"results.json"))
        compare([render,[]],[data["rendered"],data["errors"]])
        print(label,len(data["results"]),flush=True)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","package","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--groups",nargs="+",choices=GROUPS,default=GROUPS)
    parser.add_argument("--render",action="store_true")
    cli = parser.parse_args()
    run(*(getattr(cli,k).resolve() for k in keys),cli.groups,cli.render)

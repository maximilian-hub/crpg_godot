"""Collect signed preview observations in Godot through the sandbox menus."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_engine_baseline import verified
from dupre_lab_scene import BOTH, cases as legacy, harness
from dupre_opening_package import ROOT, validate
from dupre_supplement import digest, read, save, sha
from run_dupre_slime_release import process
from run_dupre_wraith_targets import integers
from time_dupre_book_games import PLAN as STARTS
from time_dupre_transfer import panels

STEPS = ROOT/"sequences.gd.in"
MODES = ("controls","ownership")
GROUPS = ("starts","contrast","plans","mixed","direct","hazards",*MODES)


def cases(boards,label):
    if label in ("starts","contrast","plans"):
        if label=="starts":
            fixtures = {"start/"+s+"/"+s:None for s in read(STARTS)["mirrors"]}
            turns = {k:2 for k in fixtures}
            turns["start/classic/classic"] = 6
            pace = {k:BOTH for k in fixtures if "classic" not in k}
            images = ["start/classic/classic","start/wraith/wraith"]
            skip = {}
        elif label=="contrast":
            fixtures = {"start/"+a+"/"+b:None for a,b in (("classic","classic"),("cannon","slime"),
                                                            ("minotaur","quarterly_initiative"))}
            turns = {k:4 for k in fixtures}
            pace = {k:["white"] if "cannon" in k else ["black"] for k in fixtures}
            skip = dict(zip(fixtures,[BOTH,["white"],["black"]]))
            images = ["start/cannon/slime"]
        else:
            sample = panels()
            fixtures = {k:sample[k]["position"] for k in ("engulf.4","grant.0")}
            pace,turns,images,skip = {"grant.0":BOTH},{},["grant.0"],{}
        return fixtures,dict(order=list(fixtures),turns=turns,balanced=pace,seeds={},faults={},images=images,skip=skip)
    base,opts = legacy(boards,label)
    return base,dict(opts,skip={},seeds={})


def scripts(folder,package,label):
    harness(folder,package,label)
    if label not in MODES:
        path = folder/"scene.gd"
        data = path.read_text()
        compare(1,data.count("brain.max_book_moves==0"))
        path.write_text(data.replace("brain.max_book_moves==0","brain.max_book_moves==7"))
        (folder/"launch.gd").write_text(STEPS.read_text().replace("<clock>",str(folder/"clock.gd")))
    return {p.name:sha(p.read_text().replace(str(folder),"<folder>").replace(str(package),"<package>"))
            for p in sorted(folder.glob("*.gd"))}


def play(godot,baseline,package,out,labels,rendered=False):
    verified(baseline)
    validate(package,godot)
    boards = read(baseline/"boards.json")
    out.mkdir(exist_ok=True)
    for label in labels:
        inputs,opts = cases(boards,label)
        folder = out/label
        folder.mkdir()
        save(folder/"cases.json",inputs)
        save(folder/"options.json",opts)
        controller = scripts(folder,package,label)
        print("Starting",label,flush=True)
        process(godot,Path.cwd(),folder,["--script",folder/"launch.gd","--",folder],rendered)
        data = integers(read(folder/"results.json"))
        compare([rendered,[]],[data["rendered"],data["errors"]])
        save(folder/"seal.json",dict(label=label,release=package.name,script=digest(Path(__file__)),
            controller=controller,inputs=sha(inputs),options=sha(opts),results=sha(data)))
        print("Recorded",label,len(data["results"]),sha(data),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","package","out")
    for key in keys: parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--groups",nargs="+",choices=GROUPS,default=GROUPS)
    parser.add_argument("--render",action="store_true")
    args = parser.parse_args()
    play(*(getattr(args,k).resolve() for k in keys),args.groups,args.render)

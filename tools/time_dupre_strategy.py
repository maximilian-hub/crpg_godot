"""Use the archived seven-second lab player with only its search library changed."""
from pathlib import Path
import shutil

from build_dupre_engine import LIB, checked
from check_dupre_native import compare
from check_dupre_strategy import REPORT
from dupre_strategy import PATCH, POLICY
from dupre_supplement import digest, read, require, save, sha
from dupre_transfer_defense import PROOF, boards_after, certify
from time_dupre_transfer import (PACE, arguments as common, follow, initial, inspect, labs,
                                 ordinary, panels, prepare, protocol, seal)


def arguments(description):
    parser = common(description)
    for name in ("source","base","finder"): parser.add_argument("--"+name,type=Path,required=True)
    return parser


def run_args(args):
    return [getattr(args,k).resolve() for k in ("godot","engine","source","base","finder","package","out")]


def validate(godot,engine,source,base,package):
    labs(godot,base,package)
    info = checked(engine,source)
    data = read(REPORT)
    compare([checked(base)["source"],digest(PATCH),digest(POLICY),protocol(),info["source"],
             info["worker"]["library"],info["drivers"]["checks"]["binary"]],
            [data[k] for k in ("parent","patch","protocol","transfer","source","worker","binary")])
    return data


def controller(out,package,data,create=False):
    # inspect() requires the same library and the same four scripts.
    # Match those files against the two independently validated sources.
    target = out/PACE
    build = inspect(out,7,target)
    compare(data["worker"],digest(target/LIB))
    for filename,expected in build["controller"].items():
        compare(expected,digest(package/"ordered"/filename))
    scripts = {p.name:digest(p) for p in target.glob("*.gd")}
    stamp = dict(release=package.name,validation=digest(REPORT),script=digest(Path(__file__)),
                 driver=scripts,source=data["source"],build=build)
    seal(out,"candidate",stamp,create)
    return build


def play(godot,engine,source,base,finder,package,out,stage):
    data = validate(godot,engine,source,base,package)
    items = panels()
    if stage in ("roots","all"):
        build = prepare(godot,base,package,out,7)
        inspect(out,7,package)
        shutil.copyfile(engine/LIB,out/PACE/LIB)
        save(out/"builds.json",{PACE:dict(build,library=digest(out/PACE/LIB))})
        build = controller(out,package,data,True)
        records = initial(out,build,items,godot=godot)
        print("Sealed",len(items)*len(records),"first decisions",digest(out/"initial.json"),flush=True)
        ordinary(out,build,items,records,godot=godot)
        print("Sealed fresh continuations",digest(out/"ordinary.json"),flush=True)
    if stage in ("replies","all"):
        build = controller(out,package,data)
        records = initial(out,build,items)
        ordinary(out,build,items,records)
        review = certify(godot,finder,items,records,out/"defense")
        print("Verified",review["verified"],"separate strategies",digest(out/"defense"/PROOF),flush=True)
        follow(out,build,items,boards_after(review),"spoiler",2,godot=godot)
        print("Sealed resistance",digest(out/"spoiler.json"),flush=True)


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--stage",choices=("roots","replies","all"),default="all")
    args = parser.parse_args()
    play(*run_args(args),args.stage)

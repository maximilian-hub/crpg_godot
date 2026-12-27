"""Build an isolated policy or ordering trial against the qualified Openings engine."""
import argparse
from pathlib import Path
import shutil

from build_dupre_book import players
from build_dupre_engine import ROOT, build, checked, files
from check_dupre_horizon import ARCHIVE as SEALED
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_supplement import digest, read, save, sha

RAISE = ROOT/"raise"
RESCUE = RAISE/"response.gd"
CONTROLLER = RAISE/"controller.patch"
WRAITH = ROOT/"restarts"
EXPERIMENTS = {
    "rescue":(RAISE/"rescue.json",RAISE/"placement.patch",["judgment.cpp"],[RESCUE,CONTROLLER]),
    **{k:(WRAITH/"protocol.json",WRAITH/(k+".patch"),["search.cpp"],[]) for k in ("restart","dismiss")}
}


def prepare(arm,parent,src):
    _,change,modified,_ = EXPERIMENTS[arm]
    shutil.copytree(parent,src,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    apply(src,change)
    before,after = files(parent),files(src)
    compare(before.keys(),after.keys())
    compare(modified,sorted(k for k in after if before[k]!=after[k]))
    return sha(after)


def identity(arm,book,trial):
    _,_,version = players(book)
    compare(read(SEALED)["build"]["sources"]["parent"],version["source"])
    plan,patch,_,components = EXPERIMENTS[arm]
    info,guard = [checked(trial/d,trial/"src") for d in ("engine","guard")]
    return dict(arm=arm,parent=version["source"],plan=digest(plan),builder=digest(Path(__file__)),
                change=digest(patch),components={p.name:digest(p) for p in components},
                source=info["source"],worker=info["worker"]["library"],
                optimized=info["drivers"]["checks"]["binary"],sanitized=guard["drivers"]["checks"]["binary"])


def layout(arm,book,trial):
    info = identity(arm,book,trial)
    compare(read(trial/"trial.json"),info)
    return info


def assemble(arm,godot,book,out):
    out.mkdir()
    expected = prepare(arm,book/"src",out/"src")
    build(out/"engine",out/"src",godot=godot)
    build(out/"guard",out/"src",sanitize=True)
    result = identity(arm,book,out)
    compare(expected,result["source"])
    save(out/"trial.json",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("experiment",choices=tuple(EXPERIMENTS))
    paths = ("godot","book","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(assemble(args.experiment,*(getattr(args,k).resolve() for k in paths)))

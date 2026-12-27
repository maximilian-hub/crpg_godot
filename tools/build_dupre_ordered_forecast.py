"""Try ordinary move ordering in the second pass of the forecast verifier."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import build_dupre_engine as native
import build_dupre_guided_grants as previous
from build_dupre_continuation import controller
from check_dupre_native import compare
from dupre_advanced_package import CACHE,TESTED,output,rules,validate
from dupre_forcing import ROOT
from dupre_supplement import digest,read,require,sha

PLAN = ROOT/"ordered.json"
HEADER = ROOT/"ordered.hpp"


def sources(dest):
    previous.sources(dest)
    (dest/HEADER.name).write_bytes(HEADER.read_bytes())
    token = "result.examined += n;"
    previous.modify(dest/"strategy.hpp",[
        ('#include "memo.hpp"','#include "memo.hpp"\n#include "ordered.hpp"'),
        (token,token+"""
            if (limits.wide && limits.forecast && ply && visits.size()>1)
                ordered::prioritize(b,legal,visits,pick,left,earlier[ply],screen,*enemy);""")])
    return sha(native.files(dest))


def build(godot,out):
    compare(dict(first=16384,total=63488,verify=63488),read(PLAN)["budget"])
    return compile_trial(godot,out,sources,PLAN,Path(__file__),Path(previous.__file__))


def compile_trial(godot,out,generate,plan,method,parent):
    out.mkdir(exist_ok=True)
    src = out/"src"
    if not src.exists(): generate(src)
    release = read(TESTED)
    with TemporaryDirectory(dir=out) as t:
        compare([generate(Path(t)/"check"),release["godot"],release["rules"]],
                [sha(native.files(src)),output(godot,"--version"),rules()])
    versions = {}
    for kind in ("checks","sanitized","worker"):
        path = out/kind
        if not path.exists():
            if kind=="worker": native.build(path,src,drivers=(),godot=godot)
            else: native.build(path,src,sanitize=kind=="sanitized")
        built = native.checked(path,src)
        if kind=="worker": compare(release["godot"],built["worker"]["godot"])
        versions[kind] = digest(path/"build.json")
    return dict(plan=digest(plan),inputs=sha(native.files(src)),compiled=versions,
                method=digest(method),parent=digest(parent),tested=digest(TESTED))


def stage(godot,out,dest):
    return stage_trial(godot,out,dest,build(godot,out),"com.crpg.dupre.grant-trial")


def stage_trial(godot,out,dest,version,identity):
    package = CACHE/read(TESTED)["release"]
    validate(package,godot,expected=read(TESTED)["version"])
    require(not dest.exists(),"Use a new scratch directory")
    dest.mkdir(parents=True)
    shutil.copytree(package/"ordered",dest/"ordered")
    shutil.copyfile(package/"worker.gdextension",dest/"worker.gdextension")
    shutil.copyfile(out/"worker"/native.LIB,dest/native.LIB)
    subprocess.run(["codesign","--force","--sign","-","-i",identity,
                    dest/native.LIB],check=True)
    controller(dest/"ordered")
    return dict(version,runtime={p.relative_to(dest).as_posix():digest(p)
                                 for p in sorted(dest.rglob("*")) if p.is_file()})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))

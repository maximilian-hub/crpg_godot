"""Stage a separate trial that can honor direct promotions and automatic placements."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import build_dupre_continuation as earlier
import build_dupre_engine as native
from check_dupre_native import compare
from dupre_advanced_package import CACHE,TESTED,validate,output,rules
from dupre_forcing import ROOT
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,require,sha

PLAN = ROOT/"executable.json"
HEADER = ROOT/"executable.hpp"


def sources(dest):
    earlier.sources(dest)
    shutil.copyfile(HEADER,dest/HEADER.name)
    search = dest/"strategy.hpp"
    src = substitute(search.read_text(),'#include "judgment.hpp"','#include "executable.hpp"')
    old = """} else {
            for (int i=0;i<n;++i) visits.push_back({i,0});"""
    src = substitute(src,old,"""} else if (pick && executable::placement(b.choice.kind)) {
            const auto square=policy(b).target;
            for (int i=0;i<n;++i)
                if (b.choice.targets[i]==square) visits.push_back({i,0});
            if (visits.size()!=1) throw Verdict::unsupported;
        """+old)
    search.write_text(src)
    checker = dest/"continuation.hpp"
    src = checker.read_text()
    for old,new in [
        ("bool saved{};","bool saved{};\n    executable::Root choices{};"),
        ("bool inside=false)","bool inside=false, const Action *previous=nullptr)"),
        ("if (choose && !turn) return false;\n        bool save = choose &&",
         "bool save = choose && turn &&"),
        ("} else cmd = forcing::detail::select(c,i);","""} else {
                cmd = forcing::detail::select(c,i);
                if (choose && !plan.choices.accept(b,previous,cmd,commands==1)) return false;
            }"""),
        ("commands+1,inside || save)","commands+1,inside || save,turn ? &cmd.action : nullptr)"),
        ('"line"),move(s,p.primary)','"line"),p.choices.play(s,p.primary)'),
        ('cJSON_AddNumberToObject(proof,"audit",cost.audit);','''cJSON_AddNumberToObject(proof,"audit",cost.audit);
    cJSON_AddNumberToObject(proof,"placed",p.choices.placed);
    cJSON_AddNumberToObject(proof,"promoted",p.choices.promoted);''')
    ]:
        src = substitute(src,old,new)
    checker.write_text(src)
    return sha(native.files(dest))


def build(godot,out):
    src = out/"src"
    if not src.exists(): sources(src)
    release = read(TESTED)
    with TemporaryDirectory(dir=out) as t:
        compare([sources(Path(t)/"test"),release["godot"],release["rules"]],
                [sha(native.files(src)),output(godot,"--version"),rules()])
    versions = {}
    for kind in ("checks","worker","sanitized"):
        path = out/kind
        if not path.exists():
            if kind=="worker": native.build(path,src,drivers=(),godot=godot)
            else: native.build(path,src,sanitize=kind=="sanitized")
        stamp = native.checked(path,src)
        if kind=="worker": compare(release["godot"],stamp["worker"]["godot"])
        versions[kind] = digest(path/"build.json")
    return dict(plan=digest(PLAN),inputs=sha(native.files(src)),compiled=versions,
                method=digest(Path(__file__)),base=digest(Path(earlier.__file__)),
                limits=digest(earlier.PLAN),tested=digest(TESTED))


def stage(godot,out,dest):
    version = build(godot,out)
    package = CACHE/read(TESTED)["release"]
    validate(package,godot,expected=read(TESTED)["version"])
    require(not dest.exists(),"Use a new runtime folder")
    dest.mkdir(parents=True)
    shutil.copytree(package/"ordered",dest/"ordered")
    shutil.copyfile(package/"worker.gdextension",dest/"worker.gdextension")
    shutil.copyfile(out/"worker"/native.LIB,dest/native.LIB)
    subprocess.run(["codesign","--force","--sign","-","-i","com.crpg.dupre.promotion-trial",
                    dest/native.LIB],check=True)
    earlier.controller(dest/"ordered")
    return dict(version,runtime={p.relative_to(dest).as_posix():digest(p)
                                 for p in sorted(dest.rglob("*")) if p.is_file()})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        parser.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    data = parser.parse_args()
    print(build(data.godot,data.out))

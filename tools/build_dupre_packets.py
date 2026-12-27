"""Group verified continuations in a separate preview build. No installed files change."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_continuation import controller
import build_dupre_engine as native
import build_dupre_guided as previous
from check_dupre_native import compare
from dupre_advanced_package import CACHE, TESTED, output, rules, validate
from dupre_forcing import ROOT
from dupre_raise_observer import substitute
from dupre_supplement import digest, read, require, sha

PLAN = ROOT/"packets.json"
HEADER = ROOT/"packets.hpp"

READ = """
    std::size_t seen=0;
    std::vector<Plan> candidates;
    const cJSON *v=nullptr;
    cJSON_ArrayForEach(v,hints) {
        cost.poll();
        if (!cJSON_IsObject(v) || cJSON_GetArraySize(v)!=3) return {};
        bool match=false;
        if (!packets::inspect(cJSON_GetObjectItemCaseSensitive(v,"board"),here,seen,match)) return {};
        auto route=cJSON_GetObjectItemCaseSensitive(v,"route");
        if (!cJSON_IsArray(route)) return {};
        int n=cJSON_GetArraySize(route);
        if (n<1 || n>budget-count) return {};
        count+=n;
        Plan p;
        p.bound=read_integer(cJSON_GetObjectItemCaseSensitive(v,"left"),1,depth-1);
        p.saved=true;
        if (match) p.route.reserve(n);
        const cJSON *a=nullptr;
        cJSON_ArrayForEach(a,route) {
            int token=read_integer(a,-budget,budget);
            if (!token) return {};
            if (match) p.route.push_back(token);
        }
        if (match) candidates.push_back(std::move(p));
    }
    for (auto &p:candidates)
        if (prove(cost,b,ids,p)) return std::move(p);
"""


def sources(out):
    previous.sources(out)
    (out/HEADER.name).write_bytes(HEADER.read_bytes())
    path = out/"continuation.hpp"
    src = path.read_text()
    old = src[src.index("    const cJSON *v=nullptr;",src.index("inline std::optional<Plan> resume")):]
    old = old[:old.index("\n    return {};\n}")]
    for a,b in [
        ('#include "strategy.hpp"','#include "strategy.hpp"\n#include "packets.hpp"'),
        ("std::vector<Part> replies{};","std::vector<Part> replies{};\n    std::vector<packets::Group> groups{};"),
        ("plan.replies.size()>=max_routes","plan.replies.size()>=packets::branches"),
        ("p.latest<=p.bound && legal(b,p.primary);",
         "p.latest<=p.bound && legal(b,p.primary) && packets::group(p,max_routes);"),
        (old,READ.strip("\n")),
        ("for (const auto &part:p.replies)","for (const auto &part:p.groups)"),
        ("text(part.diagram.c_str())","packets::diagrams(part)"),
        ("number(p.latest-part.ply)","number(part.left)"),
    ]: src = substitute(src,a,b)
    path.write_text(src)
    return sha(native.files(out))


def build(godot,out):
    compare(dict(branches=2048,groups=256,steps=63488,window_us=250000),read(PLAN)["bounds"])
    out.mkdir(exist_ok=True)
    src = out/"src"
    if not src.exists(): sources(src)
    release = read(TESTED)
    with TemporaryDirectory(dir=out) as t:
        compare([sources(Path(t)/"test"),release["godot"],release["rules"]],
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
    return dict(plan=digest(PLAN),inputs=sha(native.files(src)),compiled=versions,
                method=digest(Path(__file__)),parent=digest(Path(previous.__file__)),tested=digest(TESTED))


def stage(godot,out,dest):
    version = build(godot,out)
    package = CACHE/read(TESTED)["release"]
    validate(package,godot,expected=read(TESTED)["version"])
    require(not dest.exists(),"Use an empty scratch workspace")
    dest.mkdir(parents=True)
    shutil.copytree(package/"ordered",dest/"ordered")
    shutil.copyfile(package/"worker.gdextension",dest/"worker.gdextension")
    shutil.copyfile(out/"worker"/native.LIB,dest/native.LIB)
    subprocess.run(["codesign","--force","--sign","-","-i","com.crpg.dupre.packet-trial",
                    dest/native.LIB],check=True)
    controller(dest/"ordered")
    return dict(version,runtime={p.relative_to(dest).as_posix():digest(p)
                                 for p in sorted(dest.rglob("*")) if p.is_file()})


if __name__=="__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        args.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    req = args.parse_args()
    print(build(req.godot,req.out))

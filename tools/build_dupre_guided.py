"""Build an offline comparison of three ways to test the player's own forecast."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_executable as earlier
import build_dupre_engine as native
from check_dupre_native import compare
from dupre_advanced_package import TESTED,output,rules
from dupre_forcing import ROOT
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,sha

PLAN = ROOT/"guided.json"
PROBE = ROOT/"guided.hpp"


def sources(dest):
    earlier.sources(dest)
    (dest/PROBE.name).write_bytes(PROBE.read_bytes())
    path = dest/"strategy.hpp"
    code = substitute(path.read_text(),"bool wide = false;","""bool wide = false;
    const Action *forecast{};
    bool follow{};
    int promote{};""")
    code = substitute(code,"int value = priority(b,sketch,legal[i],*enemy,screen,ply,pick);","""
                int value = priority(b,sketch,legal[i],*enemy,screen,ply,pick);
                if (limits.forecast && (!ply || limits.follow)) {
                    // Later pieces may act twice or promote. Only compare
                    // with an actual legal action by the current actor.
                    auto a=limits.forecast[ply];
                    a.side=b.actor;
                    if (legal[i]==a) value=150;
                    else if (!ply) value=-1;
                }""")
    token = "} else if (pick && executable::placement(b.choice.kind)) {"
    code = substitute(code,token,"""} else if (limits.forecast && pick && commands==1 && b.choice.kind==Prompt::promotion) {
            if (limits.promote) visits.push_back({limits.promote-1,0});
        """+token)
    path.write_text(code)
    driver = dest/"search_checks.cpp"
    token = 'if (mode=="extend"'
    code = substitute(driver.read_text(),token,"""if (mode=="first" || mode=="guided" || mode=="wide" ||
                    mode=="cancel" || mode=="deadline" || mode=="empty") {
            std::cout << print(predicted::ask(item,mode));
        } else """+token)
    driver.write_text('#include "guided.hpp"\n'+code)
    return sha(native.files(dest))


def build(godot,out):
    src = out/"src"
    out.mkdir(exist_ok=True)
    if not src.exists(): sources(src)
    release = read(TESTED)
    with TemporaryDirectory(dir=out) as t:
        compare([sources(Path(t)/"check"),release["godot"],release["rules"]],
                [sha(native.files(src)),output(godot,"--version"),rules()])
    versions = {}
    for kind in ("checks","sanitized"):
        path = out/kind
        if not path.exists(): native.build(path,src,sanitize=kind=="sanitized")
        native.checked(path,src)
        versions[kind] = digest(path/"build.json")
    return dict(plan=digest(PLAN),inputs=sha(native.files(src)),compiled=versions,
                method=digest(Path(__file__)),parent=digest(Path(earlier.__file__)),tested=digest(TESTED))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(build(args.godot,args.out))

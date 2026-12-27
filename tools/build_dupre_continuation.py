"""Experimental controller. Resume only a freshly verified winning continuation."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import build_dupre_engine as native
from check_dupre_native import compare
from dupre_advanced_package import CACHE, TESTED, validate, output, rules
from dupre_forcing import HEADER, ROOT, settings
from dupre_raise_observer import substitute
from dupre_supplement import digest, read, require, sha

PLAN = ROOT/"continuation.json"
ADAPTER = ROOT/"continuation.hpp"
DRIVER = """
        if (mode=="extend" || mode=="verify" || mode=="expired" || mode=="aborted") {
            auto s = decode(field(item,"position"),false);
            const auto ids = reserve_ids(s,80);
            const std::atomic<bool> cancel{mode=="aborted"};
            auto end = mode=="expired" ? Clock::now() : Clock::time_point::max();
            continuation::Cost cost{end,&cancel};
            std::optional<continuation::Plan> solution;
            try {
                if (mode=="verify") solution=continuation::resume(cost,s.board,ids,field(item,"carry"));
                else solution=continuation::discover(cost,s.board,ids);
            } catch (const continuation::Halt &) {}
              catch (const continuation::Rejected &) {}
            if (solution) std::cout << print(continuation::describe(s,*solution,cost,nullptr));
            else std::cout << print(Document(record({{"status",text("open")},{"work",number(cost.work)},
                                                     {"audit",number(cost.audit)}}),cJSON_Delete));
        } else """


def changed():
    plan = read(PLAN)
    compare([settings()[k] for k in ("steps","budget","usec")],[plan[k] for k in ("steps","budget","usec")])
    compare([read(TESTED)["version"]["source"],read(ROOT/"controls.json")["build"]["inputs"]["header"]],
            [sha(native.files(native.SRC)),digest(HEADER)])
    wire = (native.SRC/"search_wire.cpp").read_text()
    wire = substitute(wire,"const auto v = input.get();","""const auto v = input.get();
    Document memory(cJSON_DetachItemFromObjectCaseSensitive(v,"carry"),cJSON_Delete);""")
    wire = substitute(wire,"const auto r = search(s.board,ids,limits);","""if (!exact && memory) {
        if (auto reply = continuation::attempt(s,ids,limits,nullptr,memory.get())) return *reply;
    }
    const auto r = search(s.board,ids,limits);""")
    wire = substitute(wire,"return print(Writer{s}.write(r,tables));","""if (!exact && !memory) {
        if (auto reply = continuation::attempt(s,ids,limits,&r,nullptr)) return *reply;
    }
    return print(Writer{s}.write(r,tables));""")
    key = 'if (mode == "judgment")'
    probe = substitute((native.SRC/"search_checks.cpp").read_text(),key,DRIVER.strip("\n")+key)
    return {"strategy.hpp":HEADER.read_text(),"continuation.hpp":ADAPTER.read_text(),
            "search_wire.cpp":'#include "continuation.hpp"\n'+wire,
            "search_checks.cpp":'#include "continuation.hpp"\n'+probe}


def sources(out):
    out.mkdir(parents=True)
    files = changed()
    for k in native.files(native.SRC):
        if k not in files: shutil.copyfile(native.SRC/k,out/k)
    for k,v in files.items(): (out/k).write_text(v)
    return sha(native.files(out))


def build(godot,out):
    src = out/"src"
    if not src.exists(): sources(src)
    release = read(TESTED)
    with TemporaryDirectory(dir=out) as t:
        compare([sources(Path(t)/"check"),release["godot"],release["rules"]],
                [sha(native.files(src)),output(godot,"--version"),rules()])
    builds = {}
    for kind in ("checks","worker","sanitized"):
        path = out/kind
        if not path.exists():
            if kind=="worker": native.build(path,src,drivers=(),godot=godot)
            else: native.build(path,src,sanitize=kind=="sanitized")
        built = native.checked(path,src)
        if kind=="worker": compare(release["godot"],built["worker"]["godot"])
        builds[kind] = digest(path/"build.json")
    return dict(plan=digest(PLAN),inputs=sha(native.files(src)),compiled=builds,method=digest(Path(__file__)),
                original=release["version"]["source"],tested=digest(TESTED))


def controller(player):
    base = player/"base.gd"
    src = substitute(base.read_text(),"var recent: Array[Dictionary] = []","""var recent: Array[Dictionary] = []
	var next_attack := []""")
    src = substitute(src,"recent.clear()","recent.clear()\n\t\tnext_attack.clear()")
    src = substitute(src,"remember(request)","""remember(request)
		next_attack = request.forecast.get("extension_win",{}).get("continuations",[]).duplicate(true)""")
    src = substitute(src,"func _invalidate() -> void:","""func _invalidate() -> void:
	if brain is Preview: brain.next_attack.clear()""")
    base.write_text(src)
    page = player/"ticket.gd"
    text = substitute(page.read_text(),"var remaining := floori","""var preview = brain
	if opening.candidate.is_empty() and not preview.next_attack.is_empty():
		preference += ',"carry":' + JSON.stringify(preview.next_attack)
	var remaining := floori""")
    page.write_text(text)


def stage(godot,out,dest):
    version = build(godot,out)
    package = CACHE/read(TESTED)["release"]
    validate(package,godot,expected=read(TESTED)["version"])
    require(not dest.exists(),"Use a new runtime folder")
    dest.mkdir(parents=True)
    shutil.copytree(package/"ordered",dest/"ordered")
    shutil.copyfile(package/"worker.gdextension",dest/"worker.gdextension")
    shutil.copyfile(out/"worker"/native.LIB,dest/native.LIB)
    subprocess.run(["codesign","--force","--sign","-","-i","com.crpg.dupre.attack-trial",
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

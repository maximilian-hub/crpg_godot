"""Stage an isolated response-planning worker. Never install a candidate."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import build_dupre_engine as native
from check_dupre_native import compare
from dupre_advanced_package import CACHE, TESTED, validate
from dupre_forcing import HEADER, ROOT
from dupre_raise_observer import substitute
from dupre_supplement import digest, read, require, sha

PLAN = ROOT/"conditional.json"
ADAPTER = ROOT/"conditional.hpp"
HANDOFF = ROOT/"handoff.gd.in"

DRIVER = """
        if (mode=="plan" || mode=="ordinary" || mode=="aborted" || mode=="expired" || mode=="empty") {
            auto s = decode(item,false);
            const auto ids = reserve_ids(s,80);
            const std::atomic<bool> cancel{mode=="aborted"};
            forcing::Limits limits{conditional::horizon,mode=="empty" ? 0 : conditional::budget};
            limits.ordinary = mode=="ordinary";
            limits.cancel = &cancel;
            if (mode=="expired") limits.deadline = Clock::now();
            auto proposal = conditional::try_plan(s.board,ids,limits);
            std::cout << print(conditional::encode(s,proposal));
        } else """

def strategy():
    """Keep only ordinary captures of eligible pieces at the initial node.
    Constrain friendly answers after the first turn even in the treatment arm.
    Neither filter can remove an opposing defense."""
    trial = substitute(HEADER.read_text(),"bool wide = false;", """bool wide = false;
    bool ordinary = false;""")
    trial = substitute(trial,"struct Result {","""inline bool can_raise(Type t) {
    return t==Type::knight || t==Type::bishop || t==Type::rook || t==Type::queen;
}

struct Result {""")
    trial = substitute(trial,"if (screen.target && candidate(b,a,screen))","""if (!ply && (!victim || victim->side==b.actor || !can_raise(victim->type) ||
                      a.kind!=Kind::move || a.via!=absent)) return -1;
        if (screen.target && candidate(b,a,screen))""")
    return substitute(trial,"for (int i=0;i<n;++i) visits.push_back({i,0});","""if (pick && (limits.ordinary || ply>1)) {
                if (b.choice.kind==Prompt::raise_dead) {
                    const auto selected = policy(b).target;
                    for (int i=0;i<n;++i)
                        if (b.choice.targets[i]==selected) visits.push_back({i,0});
                }
            } else {
                for (int i=0;i<n;++i) visits.push_back({i,0});
            }""")


def generated():
    release = read(TESTED)
    compare([release["version"]["source"],read(ROOT/"controls.json")["build"]["inputs"]["header"]],
            [sha(native.files(native.SRC)),digest(HEADER)])
    compare([3,4096,50000,200],[read(PLAN)[k] for k in ("depth","work","usec","minimum_ms")])
    before = "const auto r = search(s.board,ids,limits);"
    wire = substitute((native.SRC/"search_wire.cpp").read_text(),before,
                      """if (!exact) {
        if (auto plan = conditional::offer(s,ids,limits,ms)) return *plan;
    }
    """+before)
    key = 'if (mode == "judgment")'
    probe = substitute((native.SRC/"search_checks.cpp").read_text(),key,DRIVER.strip('\n')+key)
    return {"strategy.hpp":strategy(),"conditional.hpp":ADAPTER.read_text(),
            "search_wire.cpp":'#include "conditional.hpp"\n'+wire,
            "search_checks.cpp":'#include "conditional.hpp"\n'+probe}


def sources(out):
    require(not out.exists(),"Choose an empty build destination")
    out.mkdir(parents=True)
    changed = generated()
    for name in native.files(native.SRC):
        if name not in changed: shutil.copyfile(native.SRC/name,out/name)
    for k,v in changed.items(): (out/k).write_text(v)
    return sha(native.files(out))


def verify(out):
    source = out/"src"
    with TemporaryDirectory(dir=out) as temp:
        compare(sources(Path(temp)/"expected"),sha(native.files(source)))
    return dict(protocol=digest(PLAN),build=digest(Path(__file__)),release=digest(TESTED),
                base=sha(native.files(native.SRC)),source=sha(native.files(source)))


def binary(out,kind,godot):
    require(kind in ("checks","worker","sanitized"),"Unknown binary")
    folder = out/kind
    src = out/"src"
    if not src.exists(): sources(src)
    version = verify(out)
    if not folder.exists():
        if kind=="worker":
            native.build(folder,src,drivers=(),godot=godot)
        else: native.build(folder,src,sanitize=kind=="sanitized")
    built = native.checked(folder,src)
    compare(version["source"],built["source"])
    if kind=="worker": compare(read(TESTED)["godot"],built["worker"]["godot"])
    return version


def stage(out,godot,dest):
    version = binary(out,"worker",godot)
    prior = CACHE/read(TESTED)["release"]
    validate(prior,godot,expected=read(TESTED)["version"])
    dest.mkdir(parents=True)
    program = dest/"ordered"
    shutil.copytree(prior/"ordered",program)
    shutil.copyfile(prior/"worker.gdextension",dest/"worker.gdextension")
    shutil.copyfile(out/"worker"/native.LIB,dest/native.LIB)
    subprocess.run(["codesign","--force","--sign","-","-i","com.crpg.dupre.response-trial",
                    dest/native.LIB],check=True)
    base = program/"base.gd"
    source = substitute(base.read_text(),"var executing: Ticket","""var executing: Ticket
const ResponsePlan := preload("handoff.gd")
var response_plan""")
    source = substitute(source,"var answer = Response.reaction",'''var cpu = player
		if cpu.response_plan != null:
			var planned = cpu.response_plan.take(model,calling_piece,action_type,targets)
			if planned != null: return planned
		var answer = Response.reaction''')
    source = substitute(source,"func _invalidate() -> void:","func _invalidate() -> void:\n\tresponse_plan = null")
    source = substitute(source,"var request := Ticket.new(self)","response_plan = null\n\tvar request := Ticket.new(self)")
    source = substitute(source,"executing = request","""response_plan = null
	if request.forecast.has("attack"):
		response_plan = ResponsePlan.prepare(request,action)
		if response_plan == null: return false
	executing = request""")
    source = substitute(source,"if executing==request: executing = null","""if executing==request:
		executing = null
		if not ok or not model.has_pending_reaction(): response_plan = null""")
    base.write_text(source)
    shutil.copyfile(HANDOFF,program/"handoff.gd")
    return dict(version,controller={p.relative_to(dest).as_posix():digest(p)
                                    for p in sorted(dest.rglob("*")) if p.is_file()},handoff=digest(HANDOFF))


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=("checks","worker","sanitized"))
    for k in ("out","godot"):
        p.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = p.parse_args()
    print(binary(args.out,args.kind,args.godot))

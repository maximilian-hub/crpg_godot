"""Check both reaction owners through the same live CPUs, pure core and native simulator."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_engine import checked,compile_driver,files
from build_dupre_loops import MEMORY
from check_dupre_flight import move
from check_dupre_native import compare
from check_dupre_raise import CHOICES
from dupre_advanced import ROOT
import dupre_advanced_package as preview
from dupre_advanced_replay import POLICY,CONTROLLER,advance,group,resource,integers
from dupre_deeper import apply
from dupre_native_controls import unit,position
from dupre_opening_package import stage
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,require,save,sha
from run_dupre_native_settlement import native
from time_dupre_root_order import stamp

SEQUENCE = ROOT/"sequence.cpp"
ARCHIVE = ROOT/"responses.json"


def examples():
    for split in (True,False):
        for mask in (0,7,56,63):
            for hp in (2,5):
                # Hit a wounded slime, then take the attacker to trigger
                # the opposite side's response. Reverse the order using
                # a distant trade and a second attacker on the next turn.
                def square(r,c): return (r^(mask//8),c^(mask%8))
                def color(white): return "white" if white!=(mask>=56) else "black"
                pieces = []
                def add(label,white,r,c,**kwargs):
                    pieces.append(unit(label,color(white),*square(r,c),has_moved=True,**kwargs))
                add("necromancer_king",True,7,7,max_hp=2,current_hp=2)
                add("slime_king",False,3,0,max_hp=5,current_hp=hp,
                    custom=dict(engulfed_piece={},engulf_turns_remaining=0))
                if split:
                    add("rook",True,3,1)
                    add("bishop",False,6,4)
                    moves = [((3,1),(3,0)),((6,4),(3,1))]
                else:
                    add("bishop",False,4,6)
                    add("rook",True,3,7)
                    add("knight",True,5,1)
                    moves = [((4,6),(3,7)),((5,1),(3,0))]
                p = position(color(split),sorted(pieces,key=lambda t:t["coordinate"]))
                line = []
                for i,(a,b) in enumerate(moves):
                    q = dict(p,current_turn=color(split if not i else not split))
                    line.append(move(q,"test",square(*a),square(*b))["move"])
                order = "hit" if split else "trade"
                yield dict(id=order+"."+str(mask)+"."+str(hp),position=p,moves=line)


def script(controller):
    text = substitute(CHOICES.read_text(),"var player := ChessCpuPlayer.new()","var player := Guard.new()")
    text = substitute(text,'s.pending_choice.kind==&"raise_dead"',
                      's.pending_choice.kind in [&"raise_dead", &"split"]')
    point = "var target := cpu._choose_reaction_target(caller,options)"
    text = substitute(text,point,point+"""
		if not _require(Response.forecast(s, s.pending_choice)==target, "player and pure policy differ"): return {}""")
    code = """var result := {"id":item.id,"turns":[]}
	for m in item.moves:
		var v := await _submit({"id":item.id,"move":m,"force":[]},model,players)
		if v.is_empty(): break
		result.turns.append(v)"""
    text = substitute(text,"var result := await _submit(item,model,players)",code)
    return text+'\nconst Guard := preload("'+str(controller/"guard.gd")+'")\nconst Response := preload("'+resource(POLICY)+'")\n'


def actions(jobs):
    return [dict(id=q["id"],position=q["position"],cost=50,
                 moves=[{k:v for k,v in m.items() if k not in ("color","piece_type")} for m in q["moves"]])
            for q in jobs]


def confirm(jobs,players,turns,forecasts):
    counts = Counter()
    compare(len(jobs),len(turns))
    compare([q["id"] for q in jobs],[v["id"] for v in players])
    compare([q["id"] for q in jobs],[v["id"] for v in forecasts])
    for q,game,rows,line in zip(jobs,players,turns,forecasts):
        k = q["id"]
        compare([2]*3,[len(game["turns"]),len(rows),len(line["turns"])],k)
        compare(line["position"],rows[-1]["position"],k)
        for i,(t,r,v) in enumerate(zip(game["turns"],rows,line["turns"])):
            compare(t["position"],r["position"],k)
            expected = ["split","split"] if (i==0)==k.startswith("hit.") else ["raise_dead"]
            compare(expected,[x["kind"] for x in v["answers"]],k)
            compare(r["picks"],[x["option"] for x in v["answers"]],k)
            compare(r["picks"],[x["live"] for x in t["steps"]],k)
            compare([x["owner"] for x in v["answers"]],[x["owner"] for x in t["steps"]],k)
            require(all(x["owner"]!=v["actor"] for x in t["steps"]),"Wrong prompt owner")
            counts.update(expected)
    return dict(n=len(jobs),prompts=counts,inputs=sha(jobs),simulation=sha(turns),pure=sha(forecasts),
                controller=sha(players))


def check(godot,build,out):
    out.mkdir(exist_ok=True,parents=True)
    src = build/"src"
    info = read(build/"expected.json")
    compare(info["files"],files(src))
    opts = info["components"]
    require("split" in opts and "rescue" in opts,"Need both response policies")
    jobs = list(examples())
    with TemporaryDirectory(dir=out) as tmp:
        root = Path(tmp)
        controller = root/"player/ordered"
        if "paced" in opts:
            worker = checked(build/"engine",src)["worker"]["library"]
            caps = {k:v["depth"] for k,v in preview.settings().items()}
            preview.stage(root/"player",preview.configure(info,worker,caps))
        else:
            stage(root/"player")
            if "memory" in opts: apply(controller,MEMORY)
            apply(controller,CONTROLLER)
        program = root/"both.gd"
        program.write_text(script(controller))
        forecasts = advance(godot,root/"forecast",actions(jobs))
        players = integers(group(godot,root/"live",jobs,str(program),"play"))
        calls = [dict(position=q["position"],commands=[dict(action={k:v for k,v in m.items() if k!="piece_type"})
                 for m in q["moves"]]) for q in jobs]
        command = ["-I",src,SEQUENCE,*(src/k for k in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp"))]
        builds = {}
        rows = []
        for label in ("normal","guard"):
            exe,builds[label] = compile_driver(root,label=="guard",sources=command,name=label)
            rows.append(native(exe,"play",calls))
        compare(*rows)
        results = confirm(jobs,players,rows[0],forecasts)
        print(results,flush=True)
        save(out/ARCHIVE.name,dict(version=info["source"],script=digest(Path(__file__)),policy=digest(POLICY),
              controller=stamp(controller),oracle=digest(CHOICES),native=digest(SEQUENCE),builds=builds,results=results))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","build","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(args.godot.resolve(),args.build.resolve(),args.out.resolve())

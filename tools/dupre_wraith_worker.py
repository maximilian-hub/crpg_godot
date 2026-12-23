"""Rebuild the two frozen Wraith searches as temporary Godot workers."""
import os
from pathlib import Path
import shlex
import subprocess

from check_dupre_native import compare
from dupre_native_depth import compile_checks
from dupre_supplement import digest, read, require
from dupre_wraith_limits import ROOT as LIMITS, stage
from dupre_wraith_targets import CORE, W, fingerprint, ordered_player, output, prior
from probe_dupre_wraith_pair import ARCHIVE as PAIR, candidate

ROOT = LIMITS.parent/"worker"
CONTROL = LIMITS/"checks.json"
ARMS = {"control":(stage,CONTROL),"pair":(candidate,PAIR)}


def build(godot,folder,arm):
    create,lock = ARMS[arm]
    expected = read(lock)["build"]
    src = create(folder)
    compare(expected["source"], fingerprint(src))
    _,compiler = compile_checks(folder,src)
    compare(expected["compiler"],compiler)
    # The shipping worker defaults to rejecting Wraith. Change just this
    # call in the disposable translation unit, never the shared default.
    worker = folder/"worker.cpp"
    prior.substitute(W/"worker.cpp",worker,[("&job->searched);","&job->searched, true);")])
    abi = folder/"abi"
    abi.mkdir()
    subprocess.run([godot,"--headless","--log-file",folder/"abi.log","--dump-gdextension-interface"],
                   cwd=abi, check=True, capture_output=True, timeout=90)
    info = read(prior.OPENING/"worker.json")["worker"]
    compare(info["godot"],output(godot,"--version"))
    compare(info["abi"],digest(abi/"gdextension_interface.h"))
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    compare(info["archive"],digest(archive))
    lib = folder/prior.LIB
    flags = shlex.split(output("pkg-config","--cflags","libcjson"))
    subprocess.run([os.environ.get("CXX","clang++"),*info["flags"],"-I",abi,"-I",src,"-I",W,
                    *flags,src/"bridge.cpp",worker,*(src/f.name for f in CORE),archive,"-o",lib],
                   check=True,timeout=180)
    compare(info["deps"],[s.strip() for s in output("otool","-L",lib).splitlines()[2:]])
    config = folder/prior.CONFIG
    config.write_text('[configuration]\nentry_symbol="dupre_init"\ncompatibility_minimum="4.5"\n'
                      '[libraries]\nmacos="libdupre_worker.dylib"\n')
    compare(info["config"],digest(config))
    ordered_player(folder)
    return dict(search=compiler["binary"],worker=digest(worker),library=digest(lib),
                ticket=digest(folder/"ordered/ticket.gd"))


def chased_knight(boards,side):
    """A forced pass gives a pursued pawn time to win as a knight."""
    from copy import deepcopy
    p = deepcopy(boards["knight_"+side]["position"])
    source, = [u for u in p["pieces"] if u["color"]!=side]
    pawn, = [u for u in p["pieces"] if u["type"]=="pawn"]
    source["type"] = "wraith_king"
    p["autonomous_entities"] = [dict(type="wraith",id="entity_9",source_piece_id=source["id"],
        owner_color=source["color"],target_piece_id=pawn["id"],coordinate=[4,4],
        custom=dict(next_move_turn=p["global_turn_number"]+1))]
    return p


def harness(folder):
    ordered = folder/"ordered"
    prior.substitute(ROOT/"player.gd",folder/"player.gd",
                     [("res://tools/dupre_native/handoff/cpu.gd",str(ordered/"guard.gd"))])
    prior.substitute(W/"lifecycle.gd",folder/"lifecycle.gd",
                     [("res://"+str(W/"cpu.gd"),str(ordered/"guard.gd"))])
    prior.substitute(ROOT/"interrupt.gd",folder/"interrupt.gd",
                     [("res://"+str(W/"lifecycle.gd"),str(folder/"lifecycle.gd"))])


def boards_for_play(inventory):
    from dupre_wraith_limits import boundaries, positions
    from probe_dupre_wraith_order import variations
    panel = positions(inventory)
    panel.update(variations(panel))
    from dupre_supplement import sha
    compare(read(PAIR)["inputs"],sha(panel))
    extra = boundaries()
    for k in ("charge48","win44"):
        extra[k] = inventory[k]["position"]
    for side in ("white","black"):
        extra["chase."+side] = chased_knight(inventory,side)
    return panel, extra


def tasks(panel,extra):
    from dupre_native_coverage import request
    from dupre_native_depth import play_request
    boards = {**panel,**extra}
    def task(name,work=840,expired=False,follow=False):
        label = name+("/reserve" if expired else "/"+str(work))
        t = request(label,boards[name],work=work,ms=0 if expired else 7000)
        return dict(play_request(t),follow=follow)

    # Every limit in the earlier paired sweep, including reflected boards.
    counts = read(PAIR)["risk"]
    sweep = [task(k,w) for k,v in counts.items() for w in range(v["limits"])]
    retained = ("pass_", "held1_", "raise_pass.", "release.", "chase.")
    fixed = [task(k,follow=k.startswith(retained)) for k in boards]
    fixed += [task(k,0) for k in boards if k not in counts]
    for side in ("white","black"):
        for key,limits in (("boundary",(1,2,3)), ("promotion",(1,4,5)), ("contact",(19,20))):
            fixed.extend(task(key+"."+side,w) for w in limits)
    return dict(fixed=fixed,reserve=[task(k,expired=True) for k in boards],sweep=sweep)


def interruptions(panel,extra):
    cases = []
    def add(fault,name,bounded=True):
        p = (panel if name in panel else extra)[name]
        cases.append(dict(id=fault+"."+name,position=p,fault=fault,ms=7000,bounded=bounded))

    for side in ("white","black"):
        for fault in "restart revision disable side brain seed exit cancel replace auto_cancel".split():
            add(fault,"pass_raise."+side,False)
        for fault in "route thought actor piece promotion stale drop clear cancel_prompt disable_prompt".split():
            add(fault,"chase."+side)
        for fault in ("ready_cancel","ready_expire","auto"):
            add(fault,"delay."+side)
        for fault in ("split_first","split_second"):
            add(fault,"pass_split."+side)
        add("raise","pass_raise."+side)
    add("unload","pass_raise.white",False)
    return cases


def stress(folder,panel):
    """Exercise cancellation on a real pursuit under ASan and UBSan."""
    import json
    from dupre_native_coverage import request
    src = folder/"src"/W.parent
    test = folder/"stress.cpp"
    prior.substitute(W/"stress.cpp",test,[("&cancel,&searched);","&cancel,&searched,true);")])
    lib = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    flags = ["-std=c++17","-O1","-Wall","-Wextra","-Werror","-fno-omit-frame-pointer",
             "-fsanitize=address,undefined","-fno-sanitize-recover=all"]
    cflags = shlex.split(output("pkg-config","--cflags","libcjson"))
    exe = folder/"stress"
    subprocess.run([os.environ.get("CXX","clang++"),*flags,"-I",src,"-I",W,*cflags,test,folder/"worker.cpp",
                    *(src/f.name for f in CORE),lib,"-o",exe],check=True,timeout=240)
    results = {}
    for side in ("white","black"):
        payload = []
        for name in ("pass_raise."+side,"contact."+side):
            t = request(name,panel[name],ms=7000)
            del t["id"]
            payload.append(json.dumps(t))
        run = subprocess.run([exe],text=True,input="\n".join(payload)+"\n",capture_output=True,timeout=60)
        require(not run.returncode and not run.stderr and run.stdout.startswith("100 replacements"),
                str((run.returncode,run.stdout,run.stderr[-1700:])))
        results[side] = run.stdout.strip()
    return dict(test=digest(test),flags=flags,results=results)

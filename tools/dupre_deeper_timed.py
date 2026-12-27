"""Clocked depth trials with the preview worker, both live CPUs and pure-core replay."""
from pathlib import Path
import shutil
import subprocess
import time

from check_dupre_native import compare
from dupre_deeper import (BOUNDARY, REFERENCE, ROOT as PREVIOUS, UNSUPPORTED, expensive_bait, load)
from dupre_native_coverage import request
from dupre_native_depth import play_request
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_cost import W, WORKER, fingerprint, library, ordered_player, prior
from run_dupre_deeper import ARCHIVE as PROOF, report
from run_dupre_native_coverage import CHECKS
from run_dupre_native_worker import run
from run_dupre_wraith_timed import MAIN, PREVIOUS as COST, ROOT as TIMING, STRESS, SUPPLEMENT, turns

ROOT = PREVIOUS/"timed"
ARCHIVE = ROOT/"trials.json"
CAPS = (5,6,7)
BATCHES = ("forward","reverse","alternating")
PACKED = tuple(k for k in read(CHECKS)["inventory"] if k not in UNSUPPORTED)
TRAPS = (*MAIN,*expensive_bait())
REPLY = ("cannon158","cannon34","promotion","quarterly100","wraith42")


def prepare(godot,out):
    """Verify the exact release glue, ABI, configuration and archive before timing."""
    out.mkdir()
    abi = out/"abi"
    abi.mkdir()
    subprocess.run([godot,"--headless","--log-file",out/"abi.log","--dump-gdextension-interface"],
                   cwd=abi,check=True,capture_output=True,timeout=90)
    prior.substitute(W/"worker.cpp",out/"worker.cpp",[("&job->searched);","&job->searched, true, true);")])
    compare(read(REFERENCE)["candidate"]["worker"],digest(out/"worker.cpp"))
    config = out/prior.CONFIG
    config.write_text('[configuration]\nentry_symbol="dupre_init"\ncompatibility_minimum="4.5"\n'
                      '[libraries]\nmacos="libdupre_worker.dylib"\n')
    compare(read(prior.OPENING/"worker.json")["worker"]["config"],digest(config))


def harness(out,folder,cap):
    """Only the request depth changes inside the ordered controller. Keep the
    old observer external to it, including the actual primary commit stamp."""
    shutil.copyfile(out/prior.CONFIG,folder/prior.CONFIG)
    ordered_player(folder)
    ticket = folder/"ordered/ticket.gd"
    if cap!=5:
        prior.substitute(ticket,ticket,[('"depth":5,','"depth":'+str(cap)+',')])
    prior.substitute(SUPPLEMENT,folder/"base.gd",[
        ('"elapsed_us":elapsed, "score"', '"begin_us":began, "elapsed_us":elapsed, "score"')])
    prior.substitute(WORKER/"player.gd",folder/"player.gd",[
        ("res://"+str(SUPPLEMENT),str(folder/"base.gd")),
        ("res://tools/dupre_native/handoff/cpu.gd",str(folder/"ordered/guard.gd")),
        ('"public":job.position,','"begin_us":row.begin_us, "think_us":row.elapsed_us, "public":job.position,'),
        ('board.primary_action_committed.connect(primary)',
         'var grant := func(king, _target, _options): prompts.append(king.color)\n'
         '\tboard.movement_type_selection_requested.connect(grant)\n'
         '\tboard.primary_action_committed.connect(primary)'),
        ('board.primary_action_committed.disconnect(primary)',
         'board.movement_type_selection_requested.disconnect(grant)\n'
         '\tboard.primary_action_committed.disconnect(primary)')])
    prior.substitute(TIMING/"observer.gd",folder/"observer.gd",[
        ("res://"+str(WORKER/"player.gd"),str(folder/"player.gd"))])
    prior.substitute(COST/"rounds.gd",folder/"rounds.gd",[
        ("res://"+str(WORKER/"player.gd"),str(folder/"observer.gd"))])
    return digest(ticket)


def build(godot,proof,out):
    compare(read(PROOF),report(proof))
    prepare(godot,out)
    builds = {}
    for d in CAPS:
        folder = out/str(d)
        folder.mkdir()
        base = proof/("five" if d==5 else "seven")
        src = base/"src"/PREVIOUS.parent
        if d==7:
            lib = folder/prior.LIB
            shutil.copyfile(out/"6"/prior.LIB,lib)
        else:
            lib = library(godot,out,folder,src,[])
        if d==5: compare(read(REFERENCE)["candidate"]["library"],digest(lib))
        ticket = harness(out,folder,d)
        builds[str(d)] = dict(source=fingerprint(src),search=digest(base/"checks"),
                              worker=digest(out/"worker.cpp"),library=digest(lib),ticket=ticket)
        print("Compiled",d,digest(lib)[:12],flush=True)
    save(out/"builds.json",builds)
    return builds


def order(items,batch):
    compare(True,batch in BATCHES)
    if batch=="reverse": return items[::-1]
    if batch=="alternating": return items[1::2]+items[::2]
    return items


def jobs(boards,d,batch):
    def job(k,**extra):
        return dict(play_request(request(k,boards[k],d,ms=7000)),**extra)
    return ([job(k,respond=k in REPLY) for k in order(PACKED,batch)]
            +[job(k,rounds=int(k[0])//2) for k in order(TRAPS,batch)]
            +[job(k) for k in order((*STRESS,*BOUNDARY),batch)])


def schedule():
    for i,batch in enumerate(BATCHES):
        for d in CAPS[i:]+CAPS[:i]:
            yield batch,d


def run_batch(godot,folder,batch,tasks):
    start = time.monotonic_ns()
    records,rss = run(godot,folder,folder,batch,str(folder/"rounds.gd"),tasks)
    elapsed = (time.monotonic_ns()-start)//1000
    save(folder/batch/"runtime.json",dict(rss=rss,elapsed_us=elapsed))
    rows = [r for record in records for r in turns(record)]
    print(batch,folder.name,len(rows),"primaries in",round(elapsed/1e6,1),"s,",
          sum(r["actual"]=="emergency" for r in rows),"emergencies,",
          sum(r["commit_us"]>7000000 for r in rows),"overruns",flush=True)


def collect(godot,proof,out):
    builds = read(out/"builds.json")
    boards = load(proof)
    for batch,d in schedule():
        folder = out/str(d)
        compare(builds[str(d)]["library"],digest(folder/prior.LIB))
        compare(builds[str(d)]["ticket"],digest(folder/"ordered/ticket.gd"))
        run_batch(godot,folder,batch,jobs(boards,d,batch))

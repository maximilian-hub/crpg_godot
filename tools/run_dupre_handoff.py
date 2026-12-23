"""Offline Slime controller gate. Reuse verified inputs and never touch the installed preview."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import subprocess

from check_dupre_native import compare
from dupre_handoff import ROOT, SLIME, automatic, chains, delayed, lifecycle, own_pawns
from dupre_native_coverage import complete, request
from dupre_native_depth import play_request, run_search
from dupre_native_quarterly import Q, reference_inputs
from dupre_native_slime import check_execution, handovers, worker_tasks
from dupre_native_worker import W, stress
from dupre_supplement import digest, read, require, save, sha
from run_dupre_cargo import (ARCHIVE as MATERIAL, LIB, OPENING, fingerprint, sources as cargo_sources,
                             verify as verify_material)
from run_dupre_challenger import stable
from run_dupre_native_generator import compile_driver, output
from run_dupre_native_promotion import verify_rules
from run_dupre_native_search import group
from run_dupre_native_slime import STEPS, descendants, native, sources as slime_sources
from run_dupre_native_worker import batch, run, verify

ARCHIVE = ROOT/"checks.json"
PREVIEW = Path("tools/dupre_preview")
CONFIG = "worker.gdextension"
PLAYER = "res://"+str(ROOT/"player.gd")


def substitute(source,dest,changes):
    text = source.read_text()
    for old,new in changes:
        require(text.count(old)==1,"Changed preview source "+old)
        text = text.replace(old,new)
    dest.write_text(text)


def preview(godot,out):
    # Redirect only the cache and the preview's own resources in temporary
    # files. Use the actual selector, game, CPU nodes and board sandbox.
    stage = out/"preview"
    stage.mkdir()
    cache = stage/"cache"
    cache.mkdir()
    def redirect(name):
        return ("res://"+str(PREVIEW/name),str(stage/name))
    substitute(PREVIEW/"runtime.gd",stage/"runtime.gd",[("res://.cache/dupre_preview/",str(cache)+"/")])
    substitute(PREVIEW/"preview.gd",stage/"preview.gd",[redirect("runtime.gd"),
        ("class TestCpu extends PreviewCpu:",'const Guarded := preload("res://'+str(ROOT/'cpu.gd')+'")\nclass TestCpu extends Guarded:'),
        ('&"quarterly_initiative_king"]','&"quarterly_initiative_king",&"slime_king"]')])
    substitute(PREVIEW/"preview.tscn",stage/"preview.tscn",[redirect("preview.gd")])
    substitute(ROOT/"loader.gd",stage/"loader.gd",[redirect("preview.gd"),redirect("preview.tscn")])
    results = {}
    def check(name,message):
        result = stage/(name+".json")
        proc = subprocess.run([godot,"--headless","--path",".","--log-file",stage/(name+".log"),
                              "--script",stage/"loader.gd","--",result],capture_output=True,text=True,timeout=45)
        log = proc.stdout+proc.stderr
        require(not proc.returncode and "SCRIPT ERROR" not in log and result.exists(),log[-2000:])
        ok = not message
        results[name] = read(result)
        compare(dict(message=message,selected=ok,loaded=ok,disabled=not ok,regular=not ok,worker=ok),results[name])
    check("missing","Preview library missing.")
    for f in (LIB,CONFIG):
        shutil.copyfile(out/f,cache/f)
    src = str(ROOT/"cpu.gd")
    manifest = dict(build=digest(cache/LIB),config=digest(cache/CONFIG),godot=output(godot,"--version"),
                    rules="test",inputs={src:digest(Path(src))})
    for key in ("build","config","godot"):
        save(cache/"build.json",dict(manifest,**{key:"mismatch"}))
        check("wrong_"+key,"Preview build mismatch.")
    save(cache/"build.json",dict(manifest,inputs={src:"changed"}))
    check("changed","Preview rules changed.")
    save(cache/"build.json",manifest)
    check("valid","")
    return results


def sources():
    paths = [ROOT/f for f in ("chains.gd","cpu.gd","lifecycle.gd","loader.gd","player.gd","reactions.gd")]
    paths += [Path("tools")/n for n in ("dupre_handoff.py","run_dupre_handoff.py","dupre_settlement_controls.py")]
    paths += [PREVIEW/n for n in ("preview.gd","preview.tscn","runtime.gd")]
    paths += [MATERIAL,SLIME/"planning.json",W/"lifecycle.gd",W/"stress.cpp",W/"worker.hpp",
              Q.parent/"desktop/host.gd",Path("scripts/ai/chess_cpu_player.gd"),
              Path("scripts/core/chess_model.gd"),Path("scripts/core/classic_core_live_bridge.gd")]
    return {str(p):digest(p) for p in paths}


def stage(godot,verified,cargo,out):
    # Reuse only the control, with the earlier rules and command protocol.
    report = read(cargo/"checks.json")
    compare(report["sources"],cargo_sources())
    verify_material(report,read(MATERIAL))
    previous = read(SLIME/"checks.json")
    compare(previous["sources"],slime_sources())
    folder = cargo/"control"
    info = report["build"]["control"]
    ref = read(OPENING/"worker.json")["worker"]
    compare(ref["godot"],output(godot,"--version"))
    compare(ref["abi"],digest(verified/"ext/abi/gdextension_interface.h"))
    for f,h in ((LIB,info["library"]),(CONFIG,ref["config"]),("checks",info["compiler"]["binary"])):
        shutil.copy(folder/f,out/f)
        compare(h,digest(out/f))
    src = out/"src"/Q.parent
    shutil.copytree(folder/"src",src)
    compare(previous["build"]["staged"],fingerprint(src))
    compile_driver(out,True,sources=[src/f.name for f in STEPS],name="replay")


def guards(godot,out,verified):
    repaired = verify_rules(godot,out,verified)
    compare(read(OPENING/"worker.json")["repair"]["rules"],repaired)
    return repaired


def proof(godot,out):
    # Start at a settled position and compare the entire resolution including
    # choices. Use the sanitized native replay driver for all transitions.
    items = chains()
    rows = group(godot,out/"walk",items,"res://"+str(ROOT/"chains.gd"))
    compare([r["id"] for r in items],[r["id"] for r in rows])
    def probe(state,steps):
        return dict(state={k:v for k,v in state.items() if k!="legal"},commands=[s["command"] for s in steps])
    tasks = [probe(r["state"],[r["step"]]) for r in rows]
    answers = native(out/"replay","samples",tasks)
    steps,resumed,expected,refused = [],[],[],[]
    for r,answer in zip(rows,answers):
        root = r["step"]
        if r["id"].startswith("mixed"):
            compare([dict(status="unsupported",unchanged=True,events=[],command=root["command"])],answer)
            refused.append(r["id"])
            continue
        compare([root],answer,r["id"])
        for step in descendants(root):
            steps.append(step)
            # Serialized-state import is narrower than uninterrupted resolution.
            if r["id"].startswith(("hostile","ally")) and step["status"]=="pending":
                resumed.append(probe(step["state"],step["answers"]))
                expected.append(step["answers"])
    compare(expected,native(out/"replay","samples",resumed),"resumed Slime chains")
    late = delayed()
    results = run_search(out/"checks",[request(k,p,d) for k,p in late.items() for d in (1,2,5)])
    for first,second,last in zip(results[::3],results[1::3],results[2::3]):
        require(complete(first,1),"Unsupported first ply")
        compare([dict(status="unsupported")]*2,[second,last],"partial result escaped")
    return dict(boards=len(items),inputs=sha(items),rules=sha(rows),results=sha(answers),steps=len(steps),
                prompts=dict(Counter(t["state"]["choice"]["kind"] for t in steps if t["status"]=="pending")),
                resumed=len(resumed),unsupported=refused,delayed=len(late),descendants=sha(results))


def prepare(godot,coverage,verified,cargo,out):
    require(out!=Path.cwd() and Path.cwd() not in out.parents,"Use a new temporary directory")
    out.mkdir(parents=True)
    inventory,_ = reference_inputs(coverage)
    boards = read(verified/"boards.json")
    original = read(OPENING/"worker.json")
    compare(original["protocol"]["batch"],sha(batch(boards)))
    stage(godot,verified,cargo,out)
    print("Verified control and compiled sanitized replay",flush=True)
    # The original stress driver calls its slow slot mortar119. Start an
    # actual Slime search before replacing it with the immediate race win.
    slow, = [r["position"] for r in inventory if r["id"]=="slime27"]
    stress_inputs = dict(mortar119=slow,race=boards["race"])
    runs = [stress(out,stress_inputs,k) for k in ("address,undefined","thread")]
    print("Both sanitizer builds passed",flush=True)
    cases = dict(stress=runs,repair=guards(godot,out,verified),proof=proof(godot,out))
    save(out/"checks_core.json",cases)
    return cases,inventory,boards


def reactions(godot,out):
    cases = automatic()
    result = {}
    for arm in ("before","after"):
        tasks = [dict(t,old=arm=="before") for t in cases]
        rows = group(godot,out/arm,tasks,"res://"+str(ROOT/"reactions.gd"))
        stale = [r["id"] for t,r in zip(tasks,rows) if t["fault"]!="normal" and r["answered"]>=t["when"]]
        result[arm] = dict(stale=stale,answers=sha(rows))
    require(result["before"]["stale"] and not result["after"]["stale"],"Lost interruption control")
    return dict(tests=len(cases),normal=sum(t["fault"]=="normal" for t in cases),inputs=sha(cases),**result)


def handover(godot,out,verified,slime):
    rows = read(slime/"rules/grade.out")
    reference = read(SLIME/"checks.json")
    compare(reference["rules"]["transcript"],sha(rows))
    fixture = out/"promotion.gd"
    substitute(SLIME/"handover.gd",fixture,[("res://"+str(SLIME/"cpu.gd"),"res://"+str(ROOT/"cpu.gd"))])
    observed,_ = run(godot,verified,out,"prompts",str(fixture),handovers(rows))
    compare(reference["cpu"]["handovers"],observed)
    return dict(count=len(observed),transcript=sha(observed))


def interrupts(godot,out,verified,inventory,boards):
    tasks,missing = lifecycle(boards,inventory,out/"checks")
    script = "res://"+str(ROOT/"lifecycle.gd")
    rows,_ = run(godot,verified,out,"interrupt",script,tasks)
    absent,_ = run(godot,verified,out,"missing",script,missing,"missing")
    return review_interrupts(rows+absent)


def review_interrupts(rows):
    manual = [r for r in rows if "stale" in r]
    stale = [r["id"] for r in manual if r["stale"]]
    require(stale and all(".before." in k for k in stale),"Lost manual regression")
    mixed = [r for r in rows if r["id"].startswith("mixed")]
    for r in mixed:
        compare(["split","split","raise_dead"],r["prompts"])
    emergency = {r["id"]:r["fallback"] for r in rows if r.get("player")=="emergency"}
    require(all(r["actions"]==1 for r in rows if r["id"] in emergency),"Reserve did not execute")
    clean = stable(rows)
    for r in clean:
        # The short wall clock can stop at a different completed iteration.
        # The engine harness independently requires a depth between 1 and 4.
        if r["id"].startswith("short."):
            require(r["stop"]=="clock" and 0<r.pop("depth")<5,"Missing partial search")
    return dict(count=len(rows),manual=len(manual),stale=stale,fallbacks=emergency,mixed=mixed,transcript=sha(clean))


def play(godot,out,verified,name,tasks):
    rows,_ = run(godot,verified,out,name,PLAYER,list(map(play_request,tasks)))
    return rows


def prior(out,boards,rows):
    tasks = batch(boards)
    reference = read(OPENING/"worker.json")
    answers = run_search(out/"checks",[dict(t,ms=-1) for t in tasks])
    compare(reference["reference"],sha(answers))
    stats = verify(tasks,rows,answers,"worker")
    decisions = sha(stable(rows))
    compare(reference["trials"][1]["decisions"],decisions)
    return dict(decisions=decisions,positions=len(boards),attempts=len(rows),
                retained=sum(s["retained"] for s in stats.values()))


def positions(slime):
    rows = read(slime/"rules/grade.out")
    compare(read(SLIME/"checks.json")["rules"]["transcript"],sha(rows))
    return ([request(t["id"],t["position"],ms=7000) for t in chains() if not t["id"].startswith("mixed")]
            + own_pawns() + worker_tasks(rows))


def decisions(out,tasks,rows):
    checks = read(SLIME/"checks.json")["cpu"]["batches"][0]
    compare([t["id"] for t in tasks],[r["id"] for r in rows])
    actual = run_search(out/"checks",[request(t["id"],r["public"]) for t,r in zip(tasks,rows)])
    played = {}
    for t,r,s in zip(tasks,rows,actual):
        check_execution(t,r,s)
        k = t["id"]
        a = r["played"]
        if k in checks:
            compare(checks[k]["decision"],sha(s))
            compare(checks[k]["choices"],a["choices"])
        else:
            kind,side = k.split(".")
            other = "black" if side=="white" else "white"
            split = [("split",side)]*2
            release = [("engulf_release",side)]
            promotion = [("promotion",side)]
            wanted = dict(hostile=split+release+[("promotion",other)],ally=split+release,
                          impact=split,single=promotion+[("raise_dead",side)],
                          dual=promotion+[("raise_dead",other),("raise_dead",side)],
                          allied_forced=release+promotion,allied_spit=promotion)
            compare(wanted[kind],[(c["kind"],c["owner"]) for c in a["choices"]],k)
        played[k] = dict(choices=a["choices"],start=a["from"],target=a["target"],kind=a["kind"])
    return dict(count=len(played),moves=played,outputs=sha(stable(rows)))


def measure(godot,coverage,verified,cargo,slime,out):
    files = sources()
    data,inventory,boards = prepare(godot,coverage,verified,cargo,out)
    data["auto"] = reactions(godot,out)
    data["release"] = handover(godot,out,verified,slime)
    data["load"] = preview(godot,out)
    print("Checked release, reactions and preview loading",flush=True)
    data["interrupt"] = interrupts(godot,out,verified,inventory,boards)
    data["prior"] = prior(out,boards,play(godot,out,verified,"prior",batch(boards)))
    tasks = positions(slime)
    data["play"] = decisions(out,tasks,play(godot,out,verified,"combined",tasks))
    compare(files,sources(),"inputs changed")
    result = dict(sources=files,checks=data)
    save(out/"checks.json",result)
    compare(read(ARCHIVE),result)
    print("Slime handoffs verified. Headless only. Installed preview untouched.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    for field in ("coverage","verified","cargo","slime","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),args.cargo.resolve(),
            args.slime.resolve(),args.out.resolve())

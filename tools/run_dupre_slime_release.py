"""Test the signed preview in an independently imported project, then repeat with --render."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from dupre_native_quarterly import reference_inputs
from dupre_supplement import sha
from install_dupre_slime import (ACTIVE, CACHE, CONFIG, DESKTOP, HANDOFF, LAUNCH, LIB, PREVIEW, PREVIOUS,
                                 ROOT, TRIAL, compare, digest, inputs, pointer, prepare, read, require,
                                 save, switch, validate, verify_desktop)
from run_dupre_slime_desktop import fixtures, substitute

H = HANDOFF.parent
MISSING = "Preview library missing."
MISMATCH = "Preview build mismatch."
CHANGED = "Preview rules changed."
FAULTS = {"missing":MISSING,"library":MISMATCH,"config":MISMATCH,"manifest":MISMATCH,
          "controller":CHANGED,"rules":CHANGED,"valid":""}


def sources():
    files = [LAUNCH,ROOT/"controls.gd",PREVIEW/"check.gd",H/"loader.gd",TRIAL/"check.gd",DESKTOP,
             Path("tools/install_dupre_slime.py"),Path("tools/run_dupre_slime_release.py")]
    return {str(f):digest(f) for f in files}


def process(godot,root,folder,arguments,render=False):
    screen = ["--max-fps","60","--audio-driver","Dummy"] if render else ["--headless"]
    proc = subprocess.run([godot,"--path",root,*screen,"--log-file",folder/"game.log",*arguments],
                          capture_output=True,text=True,timeout=240)
    log = proc.stdout+proc.stderr
    (folder/"console.txt").write_text(log)
    errors = [s for s in log.splitlines() if any(w in s for w in ("ERROR","leaked","INVALID "))
              and 'Condition "ret != noErr"' not in s]
    require(not proc.returncode and not errors,str(errors[:5])+log[-500:])


def copy_project(out,godot):
    root = out/"project"
    root.mkdir()
    for f in ("project.godot","default_bus_layout.tres",LAUNCH):
        shutil.copy2(f,root/f)
    for name in ("assets","content","effects","lore","resources","scenes","scripts","ui","tools"):
        shutil.copytree(name,root/name,ignore=shutil.ignore_patterns("*.crpggame","__pycache__",".DS_Store"))
    shutil.copytree(PREVIOUS,root/PREVIOUS)
    # Use a disposable editor data directory, including its preferences.
    editor = out/"editor"
    editor.mkdir()
    shutil.copy(godot,editor/"Godot")
    (editor/"_sc_").touch()
    process(editor/"Godot",root,editor,["--import"])
    print("Fresh project import complete",flush=True)
    return root


def loader(root,out,godot,release):
    probe = out/"loader.gd"
    substitute(H/"loader.gd",probe,redirects())
    bundle = root/CACHE/release
    tests = {"missing":bundle/LIB,"library":bundle/LIB,"config":bundle/CONFIG,
             "manifest":bundle/"build.json","controller":root/H/"cpu.gd",
             "rules":root/"scripts/core/pure/slime_core_rules.gd","valid":None}
    observations = {}
    for name,path in tests.items():
        folder = out/name
        folder.mkdir()
        dst = folder/"result.json"
        if path:
            original = path.read_bytes()
            if name=="missing": path.rename(folder/"held")
            else: path.write_bytes(original+b"\n")
        try:
            process(godot,root,folder,["--script",probe,"--",dst])
        finally:
            if name=="missing": (folder/"held").rename(path)
            elif path: path.write_bytes(original)
        observations[name] = read(dst)
        verify_load(name,observations[name])
        print("Loader",name,"passed",flush=True)
    return observations


def verify_load(name,row):
    valid = name=="valid"
    compare(dict(message=FAULTS[name],selected=valid,loaded=valid,disabled=not valid,
                 regular=not valid,worker=valid),row,name)


def rollback(root,godot,release):
    # Exercise both the failed-launch and deliberate return paths in this copy.
    switch(root,godot,"")
    original = (root/LAUNCH).read_bytes()
    try:
        (root/LAUNCH).write_text("#!/bin/zsh\nexit 9\n")
        try:
            switch(root,godot,release)
        except ValueError:
            require((root/ACTIVE).read_bytes()==b"","Failed switch left the new marker")
        else: raise ValueError("Failed launch accepted")
    finally:
        (root/LAUNCH).write_bytes(original)
    switch(root,godot,release)
    return ["legacy","failed_launch_reverted","activated"]


def redirects():
    return [("res://"+str(PREVIEW/k),"res://"+str(ROOT/k)) for k in ("preview.gd","preview.tscn")]


def exercise(godot,root,out,cases,controls,render):
    # Substitute paths in the test scripts only. The scene, loader and CPUs
    # are exactly the files the launcher runs, including the signed worker.
    out.mkdir()
    substitute(PREVIEW/"check.gd",out/"base.gd",redirects())
    script = out/"check.gd"
    substitute(TRIAL/"check.gd",out/"trial.gd" if controls else script,
               [("res://"+str(PREVIEW/"check.gd"),str(out/"base.gd"))])
    if controls:
        substitute(ROOT/"controls.gd",script,[("res://"+str(TRIAL/"check.gd"),str(out/"trial.gd"))])
    save(out/"cases.json",cases)
    process(godot,root,out,["--script",script,"--",out],render)
    game = read(out/"results.json")
    require(game["rendered"]==render and not game["errors"],"Wrong display or failed test")
    print(out.name,len(game["results"]),"observations",flush=True)
    return game


def cases(coverage):
    tasks = fixtures(coverage)
    compare(read(DESKTOP)["inputs"],sha(tasks))
    tasks.update({r["id"]:r["position"] for r in reference_inputs(coverage)[0]
                  if r["id"] in ("knight_white","knight_black","grant_white")})
    return tasks


def trial_rows(rows):
    # Ignore timing and the new signed binary ID. Keep decisions, work,
    # prompt owners, human continuations and both fallback labels.
    result = []
    for row in rows:
        point = {k:v for k,v in row.items() if k not in ("decision","outer_us","think_us","idle_us","handler_us")}
        if "decision" in row:
            point["decision"] = {k:v for k,v in row["decision"].items() if k not in ("elapsed_us","build","release")}
        # This row only checks routing to the time-limited regular brain.
        if row["id"]=="step.wraith42": point.pop("action")
        result.append(point)
    return result


def check_controls(rows):
    require(len(rows)==17,"Missing play checks")
    compare([(side,brain,mover) for side in ("hostile.white","hostile.black")
             for brain,mover in (("Dupre",False),("LeMay",False),("Ryck",False),("Dupre",True))],
            [(r["mixed"],r["regular"],r["mover"]) for r in rows[1:9]])
    for r in rows[1:9]:
        side = r["mixed"].split(".")[1]
        picks = r["selections"]
        require(len(picks) in (3,4),"Mixed mode stalled")
        compare(["split","split","engulf_release"],[s["kind"] for s in picks[:3]])
        responder = "dupre_experimental" if r["mover"] else r["regular"]
        require(all(s["owner"]==side and s["controller"]==responder for s in picks[:3]),"Wrong responder")
        if len(picks)==4:
            p = picks[3]
            require(p["kind"]=="promotion" and p["owner"]!=side and p["controller"]==
                    (r["regular"] if r["mover"] else "dupre_experimental"),"Wrong promoting side")
    compare(["second.hostile.white","manual_after_human"],[r["id"] for r in rows[9:11]])
    compare(["dupre_experimental","human","human","human"],[s["controller"] for s in rows[9]["selections"]])
    compare(["black","white"],[rows[12]["winner"],rows[14]["winner"]])
    compare([("promotion","knight","dupre_experimental"),("movement_type_grant","knight","dupre_experimental"),
             ("promotion","rook","human"),("movement_type_grant","bishop","human")],
            [(s["kind"],s["option"],s["controller"]) for i in (11,13,15,16) for s in rows[i]["selections"]])
    for i in [0,*range(9,17)]:
        info = rows[i]["decision"]
        require(info["player"]=="worker" and info["depth"]==(1 if i in (12,14) else 5),"Unexpected control depth")


def verify(data,final=True):
    verify_desktop(read(DESKTOP))
    compare(sources(),data["sources"])
    compare(sha(inputs()),data["inputs"])
    compare(["legacy","failed_launch_reverted","activated"],data["transitions"])
    compare(sorted(FAULTS),sorted(data["checks"]))
    for name,row in data["checks"].items(): verify_load(name,row)
    for phase in (["headless","rendered"] if final else ["headless"]):
        batch = data[phase]
        require(batch["rendered"]==(phase=="rendered"),"Wrong display")
        compare(trial_rows(read(DESKTOP)["results"]),trial_rows(batch["trial"]),phase+" play")
        check_controls(batch["controls"])
        for row in batch["trial"]+batch["controls"]:
            if "decision" not in row: continue
            d = row["decision"]
            require(d["build"]==data["signed"] and d["release"]==data["release"] and
                    d["rules"]==read(DESKTOP)["rules"] and d["study"]=="development","Wrong installed controller")
            if d["player"]!="regular":
                require(0<d["elapsed_us"]<=7000000 and 0<row.get("outer_us",1)<=7000000 and
                        0<row.get("think_us",1)<=7000000,"Late worker decision")
        for name in ("slime27","grant27","mortar119"):
            require(batch["intervals"][name]["samples"]>0,"Missing frame data")


def play(godot,out,root,boards,render):
    out.mkdir()
    trial = exercise(godot,root,out/"trial",boards,False,render)
    controls = exercise(godot,root,out/"controls",boards,True,render)
    gaps = {k:dict(samples=len(v),max_us=max(v),over_50ms=sum(n>50000 for n in v))
            for k,v in trial["frames"].items()}
    return dict(rendered=trial["rendered"],resolution=trial["resolution"],trial=trial["results"],
                controls=controls["results"],intervals=gaps,raw=sha([trial,controls]))


def main(args):
    out = args.out.resolve()
    root = out/"project"
    require(Path.cwd() not in out.parents and out!=Path.cwd(),"Use a fresh temporary folder")
    if args.render:
        report = read(out/"headless.json")
        verify(report,False)
        validate(root,report["release"],args.godot)
        compare(report["release"],(root/ACTIVE).read_text())
        report["rendered"] = play(args.godot,out/"rendered",root,read(out/"cases.json"),True)
        verify(report)
        (out/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
    else:
        require(args.coverage and args.handoff,"Supply --coverage and --handoff")
        out.mkdir(parents=True)
        boards = cases(args.coverage)
        save(out/"cases.json",boards)
        copy_project(out,args.godot)
        release = prepare(root,args.godot,args.handoff)
        transitions = rollback(root,args.godot,release)
        checks = loader(root,out,args.godot,release)
        data = validate(root,release,args.godot)
        report = dict(sources=sources(),inputs=sha(inputs()),release=release,signed=data["build"],
                      transitions=transitions,checks=checks,headless=play(args.godot,out/"headless",root,boards,False))
        verify(report,False)
        save(out/"headless.json",report)
    print("Slime package passed",report["release"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--coverage",type=Path)
    parser.add_argument("--handoff",type=Path)
    parser.add_argument("--render",action="store_true",help="Repeat the passed headless run in windows")
    main(parser.parse_args())

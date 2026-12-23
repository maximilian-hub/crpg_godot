"""Exercise the Slime candidate in a temporary desktop sandbox with public inputs."""
import argparse
from pathlib import Path
import shutil
import subprocess

from check_dupre_native import compare
from dupre_handoff import chains
from dupre_native_quarterly import reference_inputs
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_native_desktop import rules
from run_dupre_handoff import (ARCHIVE as HANDOFF, CONFIG, LIB, MATERIAL, OPENING, PREVIEW,
                               ROOT as H, output, sources as handoff_sources, substitute)

ROOT = H.parent/"slime_desktop"
ARCHIVE = ROOT/"checks.json"


def fixtures(coverage):
    wanted = {"slime27","grant27","mortar119","wraith42"}
    rows = {r["id"]:r["position"] for r in reference_inputs(coverage)[0] if r["id"] in wanted}
    compare(wanted,set(rows))
    rows.update({r["id"]:r["position"] for r in chains() if r["id"] in STEPS|{"mixed_first.white"}})
    return rows


def stage(godot,handoff,out,baseline):
    old = read(HANDOFF)
    compare(old,read(handoff/"checks.json"))
    compare(old["sources"],handoff_sources())
    ref = read(OPENING/"worker.json")["worker"]
    compare(ref["godot"],output(godot,"--version"))
    cache = out/"cache"
    cache.mkdir(parents=True)
    for name,h in ((LIB,read(MATERIAL)["build"]["control"]["library"]),(CONFIG,ref["config"])):
        shutil.copy(handoff/name,cache/name)
        compare(h,digest(cache/name))
    save(cache/"build.json",dict(build=digest(cache/LIB),config=digest(cache/CONFIG),godot=ref["godot"],
         rules=rules(),inputs={**old["sources"],**sources()}))
    def redirect(name,target=None):
        return ("res://"+str(PREVIEW/name),str(out/(target or name)))
    substitute(PREVIEW/"runtime.gd",out/"runtime.gd",[("res://.cache/dupre_preview/",str(cache)+"/")])
    substitute(PREVIEW/"preview.gd",out/("preview.gd" if baseline else "parent.gd"),[redirect("runtime.gd"),
        ("class TestCpu extends PreviewCpu:",'const Guarded := preload("res://'+str(H/'cpu.gd')+'")\nclass TestCpu extends Guarded:'),
        ('&"quarterly_initiative_king"]','&"quarterly_initiative_king",&"slime_king"]')])
    if not baseline:
        substitute(ROOT/"preview.gd",out/"preview.gd",[redirect("preview.gd","parent.gd")])
    substitute(PREVIEW/"preview.tscn",out/"preview.tscn",[redirect("preview.gd")])
    substitute(PREVIEW/"check.gd",out/"base.gd",[redirect("preview.gd"),redirect("preview.tscn")])
    substitute(ROOT/"check.gd",out/"check.gd",[redirect("check.gd","base.gd")])


def run(godot,out,render,baseline):
    display = ["--max-fps","60","--audio-driver","Dummy"] if render else ["--headless"]
    cmd = [godot,"--path",".",*display,"--log-file",out/"check.log","--script",out/"check.gd","--",out]
    if baseline: cmd.append("baseline")
    proc = subprocess.run(cmd,capture_output=True,text=True,timeout=180)
    log = proc.stdout+proc.stderr
    errors = [s for s in log.splitlines() if ("ERROR" in s or "leaked" in s or "INVALID " in s)
              and 'Condition "ret != noErr"' not in s]
    require(not proc.returncode and not errors,str(errors[:6])+log[-850:])
    game = read(out/"results.json")
    require(game["rendered"]==render and not game["errors"],"Wrong display or failed scene")
    return game


def sources():
    paths = [ROOT/"check.gd",ROOT/"preview.gd",Path(__file__).resolve().relative_to(Path.cwd()),
             PREVIEW/"check.gd",HANDOFF,Path("scenes/sandbox/board_sandbox.tscn")]
    paths += [Path("scripts")/f for f in ("sandbox/board_sandbox.gd","core/chess_controller.gd",
              "core/chess_game.gd","core/chess_board.gd","view/chess_presentation_adapter.gd",
              "state/chess_game_record_codec.gd","state/chess_game_record.gd")]
    return {str(p):digest(p) for p in paths}


# Each character is the controller at the moment of commitment. Targets,
# primary actions and owners come from the independent headless replay.
HANDOVERS = {"one.hostile.white":"hhhd","raise.dual.white":"dhh","turn.impact.white":"hh",
             "second.hostile.white":"dhhh","promotion.hostile.black":"dddh","reply.hostile.white":"dddh"}
STEPS = {"hostile.black","hostile.white","dual.black","dual.white","impact.white","impact.black"}
TIMED = {"slime27","grant27","mortar119"}


def verify(data):
    compare(data["sources"],sources())
    compare(read(HANDOFF)["sources"],handoff_sources())
    compare(data["rules"],rules())
    compare(data["build"],read(MATERIAL)["build"]["control"]["library"])
    rows = {r["id"]:r for r in data["results"]}
    keys = set(HANDOVERS)|{"step."+k for k in STEPS}|{"timed."+k for k in TIMED}
    keys |= {"step.mixed_first.white","step.wraith42","side.slime27","reset.mortar119"}
    require(len(rows)==len(data["results"]) and set(rows)==keys,"Incomplete desktop run")
    before = data["before"]
    require(before["locked"] and before["stalled"]=="hostile.black","Missing stuck control")
    compare(before["action"],rows["step.hostile.black"]["action"])
    moves = read(HANDOFF)["checks"]["play"]["moves"]
    for name,row in rows.items():
        test,key = name.split(".",1)
        if test in ("reset","side"):
            require(0<row["handler_us"]<=row["idle_us"] and "action" not in row,name+" cancellation")
            continue
        if test!="reply":
            info = row["decision"]
            require(info["rules"]==data["rules"] and info["study"]=="development" and
                    info["build"]==data["build"],name+" provenance")
            if key!="wraith42":
                require(0<row["outer_us"]<=7000000 and 0<info["elapsed_us"]<=7000000,name+" time")
            if key=="wraith42":
                require(info["player"]=="regular" and info["fallback"]=="unsupported king",name+" route")
                continue
            if key=="mixed_first.white":
                require(info["player"]=="emergency" and info["fallback"]=="unsupported" and
                        info["depth"]==0 and info["work"]==0,name+" fallback")
                compare(["split","split","raise_dead"],[s["kind"] for s in row["selections"]])
                compare(["white","white","black"],[s["owner"] for s in row["selections"]])
                require(all(s["controller"]=="dupre_experimental" for s in row["selections"]),name+" controller")
                continue
            require(info["player"]=="worker" and info["depth"]==5 and not info["fallback"] and
                    info["work"]>0 and info["nodes"]>0,name+" incomplete")
        else:
            require("decision" not in row,name+" human move misattributed")
        if test=="timed":
            require(0<row["think_us"]<=7000000,name+" Think")
            if key=="mortar119": continue
            key += ".0"
        expected = moves[key]
        action = row["action"]
        compare([expected["start"],expected["target"],expected["kind"]],
                [action["from"],action["target"],action["kind"]],name+" primary")
        pattern = HANDOVERS.get(name,"d"*len(expected["choices"]))
        choices = [dict(s,controller="human" if c=="h" else "dupre_experimental")
                   for s,c in zip(expected["choices"],pattern)]
        if test in ("second","promotion","reply"): choices[-1]["option"] = "rook"
        compare(choices,row["selections"],name+" choices")
        if name in HANDOVERS: require(row["continued"]["kind"]==0,name+" continuation")
    compare(sorted(TIMED|{"idle","handoff"}|{n for n in keys if n.startswith(("step.","timed."))}),
            sorted(data["intervals"]))
    for part in data["intervals"].values():
        require(part["samples"]>0 and 0<part["median_us"]<=part["max_us"] and
                0<=part["over_50ms"]<=part["samples"],"Invalid frame sample")


def summarize(before,game,cases,files):
    from statistics import median
    require(len(before["results"])==1 and before["resolution"]==game["resolution"],"Control mismatch")
    spans = {key:dict(samples=len(v),median_us=median(v),max_us=max(v),over_50ms=sum(n>50000 for n in v))
             for key,v in game["frames"].items()}
    data = dict(sources=files,inputs=sha(cases),rules=rules(),rendered=game["rendered"],
                resolution=game["resolution"],before=before["results"][0],intervals=spans,
                build=read(MATERIAL)["build"]["control"]["library"],results=game["results"],raw=sha([before,game]))
    verify(data)
    return data


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",required=True)
    for k in ("coverage","handoff","out"): p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--render",action="store_true")
    args = p.parse_args()
    out = args.out.resolve()
    require(Path.cwd() not in out.parents and out!=Path.cwd(),"Use a fresh temporary directory")
    out.mkdir(parents=True)
    cases = fixtures(args.coverage)
    files = sources()
    games = []
    for name in ["before","after"]:
        d = out/name
        stage(args.godot,args.handoff,d,name=="before")
        save(d/"cases.json",cases)
        game = run(args.godot,d,args.render,name=="before")
        games.append(game)
        print(name,len(game["results"]),"observations",flush=True)
    data = summarize(*games,cases,files)
    import json
    (out/"checks.json").write_text(json.dumps(data,indent=2)+"\n")
    print("Slime desktop passed",data["intervals"])

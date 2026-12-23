"""Check archived desktop evidence, or exercise the local development scene."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
import subprocess

from check_dupre_native import compare
from dupre_native_quarterly import reference_inputs
from dupre_supplement import digest, read, require, save, sha
from install_dupre_preview import CACHE, LIB
from probe_dupre_native_desktop import rules
from run_dupre_native_worker import ARCHIVE

ROOT = Path("tools/dupre_preview")


def files():
    inputs = [Path("Play Experimental Dupre.command"), Path("tools/install_dupre_preview.py"),
              Path("tools/test_dupre_preview.py"),ARCHIVE,ROOT/"preview.tscn"]
    # This gate describes the original five-king run. The Slime installer
    # checks the current launcher separately against its own release report.
    historical = {inputs[0]:ROOT/"legacy/launcher.txt", inputs[2]:ROOT/"legacy/test_dupre_preview.py.txt"}
    return {str(f):digest(historical.get(f, f)) for f in inputs+sorted(ROOT.glob("*.gd"))}


def fixtures(previous):
    names = {"knight_white","knight_black","grant_white","mortar119","slime27","italian"}
    boards = {r["id"]:r["position"] for r in reference_inputs(previous)[0] if r["id"] in names}
    require(set(boards)==names,"Missing public inputs")
    boards["edge"] = dict(boards.pop("italian"),global_turn_number=2147483647)
    return boards


def summarize(game):
    frames = game["frames"]
    require(not game["errors"] and len(game["results"])==15 and
            set(frames)=={"grant_white","knight_black","human and automatic","idle","mirror","mortar","white"},
            "Missing scenario")
    rows = []
    for result in game["results"]:
        if "mortar" in result:
            # Think followed by Off. It has a search profile and no committed frame.
            t = result["mortar"]
            require(t["player"]=="worker" and t["depth"]==5 and 0<t["elapsed_us"]<=7000000
                    and not t["fallback"],"Mortar did not finish")
            continue
        info = result["decision"]
        require(info["study"]=="development" and info["rules"]==rules(),"Missing provenance")
        rows.append(info)
    require(len({r["build"] for r in rows})==1,"Mixed libraries")
    compare(Counter(r["player"] for r in rows),Counter(worker=12,regular=1,emergency=1))
    worker = [r for r in rows if r["player"]=="worker"]
    require(all(0<r["elapsed_us"]<=7000000 and r["work"]>0 and not r["fallback"] for r in worker),
            "Incomplete worker turn")
    require(Counter(r["depth"] for r in worker)==Counter({5:10,1:2}),"Changed depths")
    compare([r["winner"] for r in game["results"] if "winner" in r],["black","white"])
    compare([r["selections"][0]["option"] for r in game["results"]
             if r.get("decision",{}).get("choice_owner")=="human"],["rook","bishop"])
    spans = {k:dict(samples=len(v),max_us=max(v),median_us=median(v),over_50ms=sum(s>50000 for s in v))
             for k,v in frames.items()}
    return dict(build=rows[0]["build"],rendered=game["rendered"],resolution=game["resolution"],
                decisions=game["results"],intervals=spans,raw=sha(game))


def verify(archive):
    compare(archive["files"],files())
    require(archive["rendered"] and len(archive["resets"])==12,"Missing rendered or reset trial")
    require(len({r["nodes"] for r in archive["resets"]})==1,"Scene growth")
    require(all(r["decision"]["build"]==archive["build"] for r in archive["decisions"] if "decision" in r),
            "Changed build")
    require(len(archive["decisions"])==15 and len(archive["intervals"])==7,"Truncated result")


def run(godot,previous,out,render):
    require(Path.cwd() not in out.parents and out!=Path.cwd(),"Use a fresh temporary directory")
    out.mkdir(parents=True)
    cases = fixtures(previous)
    save(out/"cases.json",cases)
    for script in ("check","reset_check"):
        display = ["--max-fps","60","--audio-driver","Dummy"] if render and script=="check" else ["--headless"]
        cmd = [godot,"--path",".",*display,"--log-file",out/(script+".log"),
               "--script","res://"+str(ROOT/(script+".gd")),"--",out]
        proc = subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        output = proc.stdout+proc.stderr
        failures = [s for s in output.splitlines() if ("ERROR" in s or "leaked" in s or "INVALID " in s)
                    and 'Condition "ret != noErr"' not in s]
        require(not proc.returncode and not failures,str(failures[:4])+output[-700:])
    data = summarize(read(out/"results.json"))
    require(data["rendered"]==render and data["build"]==digest(CACHE/LIB),"Wrong worker or display")
    report = dict(files=files(),inputs=sha(cases),resets=read(out/"resets.json"),**data)
    if render: verify(report)
    (out/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Desktop rehearsal passed",out)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot")
    p.add_argument("--coverage",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--render",action="store_true")
    args = p.parse_args()
    if args.godot and args.coverage and args.out:
        run(args.godot,args.coverage.resolve(),args.out.resolve(),args.render)
    elif args.render or args.godot or args.out or args.coverage:
        p.error("Specify --godot, --coverage and --out to rerun")
    else:
        verify(read(ROOT/"checks.json"))
        print("Preview evidence passed")

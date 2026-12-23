"""From game root: python3 -B tools/run_dupre_m4.py --godot PATH --out NEW_DIR"""
import argparse
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
from run_dupre_depth_exam import run, freeze, read, save, sha, notation


def scoring_arm(out):
    arm=read(out/"scoring.json") if (out/"scoring.json").exists() else "flat"
    if arm not in ("flat","distance"): raise ValueError("unknown scoring arm")
    return arm


def search(out,godot,name,depth,ms=7000,mode="trial"):
    arm=scoring_arm(out)
    sib=sibling_arm(out)
    r=run(out,godot,name,mode,"cheap","tactical",depth,ms,-1,*(["--distance"] if arm=="distance" else []),*(["--sibling-first"] if sib else []))
    assert r["terminal_scoring"]==arm
    assert r["sibling_first"]==sib
    return r


def sibling_arm(out):
    value=read(out/"sibling.json") if (out/"sibling.json").exists() else False
    if type(value) is not bool: raise ValueError("unknown ordering arm")
    return value


def recorded_protocol(out):
    """Use v1 only when reproducing an already frozen v1 run."""
    spec = read(out/"protocol.json")
    path = "tools/dupre_m4_protocol_v1.json" if spec.get("version")==1 else "tools/dupre_m4_protocol.json"
    if spec != read(path):
        raise ValueError("Unknown or changed M4 protocol")
    return spec


def initialize(out,godot):
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("use a fresh output directory")
    spec=read("tools/dupre_m4_protocol.json")
    save(out/"protocol.json",spec)
    _,inputs=freeze(out,godot,archive_dir=None)
    for name,f in inputs.items():
        save(out/(name+".json"),f)
    f=deepcopy(inputs["race"])
    edit=read("tools/dupre_planning_race_control.json")
    for p in f["position"]["pieces"]:
        p.update(coordinate=edit["coordinates_by_id"][p["id"]],has_moved=True)
    assert sha(f["position"])==read("tools/dupre_depth_m3_results.json")["position_sha256"]["promotion"]
    f["source"]=dict(record="synthetic:corrected-race",frame=0)
    save(out/"promotion.json",f)


def decisions(out,godot):
    spec=read(out/"protocol.json")
    for depth in (3,4):
        r=search(out,godot,"cannon158",depth,-1)
        assert r["status"]=="completed" and r["depth"]==depth
        save(out/f"cannon158.uncapped{depth}.json",r)
        print("uncapped",depth,[notation(m) for m in r["line"]],flush=True)
    boards=spec["panel"]
    for i in range(spec["repeats"]):
        for name in boards[i:]+boards[:i]:
            r=search(out,godot,name,spec["cap"],spec["ms"])
            assert r["stop"] in ("","clock") and r["line"]
            save(out/f"{name}.{i}.trial.json",r)
            print(name,i,r["depth"],[notation(m) for m in r["line"]],flush=True)


def verify_inputs(out):
    frozen=read(out/"frozen.json")
    assert frozen==read("tools/dupre_planning_exam.json")
    pins={c["id"]:c["position_sha256"] for c in frozen["cases"]}
    pins["promotion"]=read("tools/dupre_depth_m3_results.json")["position_sha256"]["promotion"]
    assert all(sha(read(out/(n+".json"))["position"])==pin for n,pin in pins.items())
    recorded_protocol(out)


def check_distance_control(r):
    # These exact results are for this frozen diagnostic, not move-order hints.
    assert r["terminal_scoring"]=="distance" and r["depth"]==4 and r["status"]=="completed"
    assert notation(r["line"][0])=="a6-c8" and len(r["line"])==4 and r["value"]==-999996
    roots={notation(row["action"]):row for row in r["root_rows"]}
    for action,value in (("@e8-d6",-999998),("a6-c8",-999996)):
        assert roots[action]["bound"]=="exact" and roots[action]["value"]==value


def distance_control(out,godot):
    """Offer the historical Qb8 position for an isolated diagnostic; never as a root hint."""
    from grade_dupre_m4 import helper
    baseline=read("tools/dupre_m4_results.json")
    req=out/"qb8.request.json"; root=baseline["uncapped"][-1]["selected"]
    save(req,dict(prefix=[root],challenge="Qb8"))
    reply=helper(godot,out,"dupre_m4_branch.gd","BRANCH ",out/"cannon158.json",req)
    assert notation(reply["challenge"])=="b6-b8"
    save(out/"qb8.json",{"position":reply["position"]})
    r=search(out,godot,"qb8",4,-1)
    check_distance_control(r)
    save(out/"qb8.control.json",r)
    print("Qb8 depth four:",r["value"],[notation(m) for m in r["line"]],flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--distance",action="store_true",help="M6 arm: prefer shorter wins / longer losses")
    ap.add_argument("--sibling-first",action="store_true",help="M5 sibling-first ordering, applied to follow-ups too")
    ap.add_argument("--stage",choices=["all","decisions","checks","grade"],default="all")
    a=ap.parse_args(); out=a.out.resolve()
    if a.stage in ("checks","grade") and a.distance and (out/"protocol.json").exists() and scoring_arm(out)!="distance":
        ap.error("output directory contains a flat-arm run")
    if a.stage in ("checks","grade") and a.sibling_first and (out/"protocol.json").exists() and not sibling_arm(out):
        ap.error("output directory contains a non-sibling run")
    if a.stage in ("all","decisions"):
        initialize(out,a.godot)
        save(out/"scoring.json","distance" if a.distance else "flat")
        save(out/"sibling.json",a.sibling_first)
        verify_inputs(out)
        if a.distance: distance_control(out,a.godot)
        decisions(out,a.godot)
    if a.stage in ("all","checks"):
        distance=scoring_arm(out)=="distance" if (out/"protocol.json").exists() else a.distance
        sibling=sibling_arm(out) if (out/"protocol.json").exists() else a.sibling_first
        subprocess.run([sys.executable,"-B","tools/run_dupre_depth_exam.py","--godot",a.godot,
                       "--out",str(out/"checks"),"--stage","checks",*(["--distance"] if distance else []),
                       *(["--sibling-first"] if sibling else [])],check=True)
    if a.stage in ("all","grade"):
        verify_inputs(out)
        from grade_dupre_m4 import grade
        grade(out,a.godot)


if __name__=="__main__":
    main()

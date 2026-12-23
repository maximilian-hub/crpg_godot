"""From project root: python3 -B tools/run_dupre_depth_exam.py --godot PATH --out NEW_DIR"""
import argparse
import json
from pathlib import Path
import subprocess
from copy import deepcopy
from run_dupre_planning_exam import freeze, source, read, save, engine, notation, sha


def fixture(base, pieces, test=""):
    p = deepcopy(base)
    king = p["pieces"][0]
    p["pieces"] = []
    for i, (side, kind, square, stun) in enumerate(pieces):
        coord = [8-int(square[1]), ord(square[0])-97]
        q = dict(king, id=f"unit{i}", type=kind, color=side, coordinate=coord,
                 has_moved=True, stunned=bool(stun), stun_timer=stun,
                 initial_cooldown_turn_pending=False, current_cooldown=9 if kind=="necromancer_king" else 0)
        p["pieces"].append(q)
    return {"position":p, "test":test}


def prepare(out,godot):
    _, inputs=freeze(out,godot,archive_dir=None)
    for name in ("cannon158","wraith42","race"):
        save(out/(name+".json"),inputs[name])
    base=inputs["race"]["position"]
    race=read("tools/dupre_planning_race_control.json")
    corrected=deepcopy(base)
    for p in corrected["pieces"]:
        p.update(coordinate=race["coordinates_by_id"][p["id"]],has_moved=True)
    save(out/"promotion.json",{"position":corrected})
    # The d4 rook can take d5, but the bishop on e6 protects d5.
    wk=("white","classic_king","a1",0)
    bk=("black","classic_king","h8",0)
    bait=[wk,bk,("white","rook","d4",0),("black","pawn","d5",0),("black","bishop","e6",0)]
    nec=[wk,("black","necromancer_king","h8",0),("white","pawn","c4",0),("black","knight","d5",0)]
    for name,p in [("poison",bait),("reaction",nec),("retain",[wk,(*bk[:3],3),("white","pawn","b6",0)]),
                   ("pass",[(*wk[:3],3),bk]),("veto",[("white","classic_king","h1",0),bk,
                   ("white","pawn","c7",0),("black","rook","a1",0)])]:
        save(out/(name+".json"),fixture(base,p,name))


def run(out,godot,name,mode,*args):
    cmd=[godot,"--headless","--path",".","--log-file",str(out/"godot.log"),"--script",
         "res://tools/dupre_depth_exam.gd","--",str(out/(name+".json")),mode,*map(str,args)]
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    lines=[l[6:] for l in proc.stdout.splitlines() if l.startswith("DEPTH ")]
    if proc.returncode or len(lines)!=1 or "SCRIPT ERROR" in proc.stdout:
        raise RuntimeError(name+" "+proc.stdout.replace(lines[0],"[result]")[-3000:] if lines else proc.stdout[-3000:])
    return json.loads(lines[0])


def scorecard(out):
    """Compact durable measurements; raw files retain each native line and score."""
    rows=[]
    for f in sorted(out.glob("*.trial.json")):
        name,ev,order,rep,*_=f.name.split(".")
        r=read(f)
        rows.append(dict(case=name,eval=ev,order=order,rep=int(rep),pv=[notation(m) for m in r["line"]],
            completed=[dict(depth=i["depth"],time_us=i["elapsed_us"],value=i["score"],pv=[notation(m) for m in i["line"]])
                       for i in r["iterations"]],
            considered_ba6=any(notation(row["action"])=="d3-a6" for row in r["root_rows"]),
            **{k:r[k] for k in ("depth","attempted","status","stop","value","nodes","leaves","resolutions",
                                "cutoffs","eval_us","ordering_us","elapsed_us","overrun_us")}))
    small={f.name.split(".")[0]:read(f) for f in out.glob("*.oracle.json")}
    for r in small.values():
        for arm in r["matched_depth"].values():
            arm["line"]=[notation(m) for m in arm["line"]]
    graded={}
    for name in ("cannon158","wraith42"):
        graded[name]=[dict({k:a[k] for k in ("floor","reply_count","unsettled","win","loss")},
                      move=notation(a),material_reply=notation(a.get("material_reply")),
                      queen_reply=notation(a["floor_witnesses"][1])) for a in read(out/(name+".grade.json"))["audit"]]
    proofs=[dict(move=notation(p["roots"][0]["action"]),status=p["status"],tested=p["tested"],total=p["total"],
                 setup=notation(p.get("setup"))) for p in read(out/"cannon.proofs.json")]
    build=read(out/"build.json")
    inputs={p:sha(read(out/(p+".json"))["position"]) for p in ("race","promotion","poison","reaction","retain","pass","veto","cannon158","wraith42")}
    data=dict(build={k:build[k] for k in ("godot","host","head","inputs_sha256")},position_sha256=inputs,
              small=small,trials=rows,immediate=graded,survival=proofs)
    lines=[]
    for k,v in data.items():
        if isinstance(v,list):
            body="[\n"+",\n".join(json.dumps(x,separators=(",",":")) for x in v)+"\n]"
        else: body=json.dumps(v,separators=(",",":"))
        lines.append(json.dumps(k)+":"+body)
    (out/"scorecard.json").write_text("{\n"+",\n".join(lines)+"\n}\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--stage",choices=["all","checks","trials","grade"],default="all")
    parser.add_argument("--distance",action="store_true",help="test the offline terminal-distance arm (checks only)")
    parser.add_argument("--pv-first",action="store_true",help="use the previous completed line as an ordering hint (checks only)")
    parser.add_argument("--sibling-first",action="store_true",help="test the isolated sibling-cutoff ordering arm")
    parser.add_argument("--royal-first",action="store_true",help="prioritize quiet royal threats after sibling hints")
    a=parser.parse_args(); out=a.out.resolve()
    if (a.distance or a.pv_first or a.sibling_first) and a.stage!="checks": parser.error("experimental arms require --stage checks")
    if a.pv_first and a.sibling_first: parser.error("select one ordering experiment")
    if a.royal_first and not a.sibling_first: parser.error("royal ordering requires --sibling-first")
    arm=["--distance"] if a.distance else []
    if a.pv_first: arm.append("--pv-first")
    if a.sibling_first: arm.append("--sibling-first")
    if a.royal_first: arm.append("--royal-first")
    if a.stage in ("all","checks"):
        out.mkdir(exist_ok=True,parents=True)
        if any(out.iterdir()): parser.error("use a fresh output directory")
        prepare(out,a.godot)
        for name in ("race","promotion","reaction","poison"):
            r=run(out,a.godot,name,"oracle",*arm)
            assert r["terminal_scoring"]==("distance" if a.distance else "flat")
            assert r["previous_line_first"]==a.pv_first
            assert r["sibling_first"]==a.sibling_first
            assert r["royal_first"]==a.royal_first
            if a.pv_first:
                for i in r["matched_depth"].values():
                    d=i["depth"]
                    # Only ONE previously completed prefix can supply hints
                    # per iteration; siblings never get the same ply hint.
                    assert d-1<=i["hint_hits"]<=d*(d-1)//2
            lines={d:[notation(m) for m in r["matched_depth"][f"cheap/native/{d}"]["line"]] for d in (1,2,3)}
            if name=="race": assert lines[3]==["c6-b7"]
            if name=="promotion": assert lines[3][::2]==["c6-c7","c7-c8"]
            if name=="poison": assert lines[1][0]=="d4-d5" and lines[2][0]!="d4-d5"
            if name=="reaction": assert lines[3][0]=="c4-d5"
            save(out/(name+".oracle.json"),r)
            print("Oracle PASS",name,flush=True)
        for name in ("reaction","retain","pass","veto"):
            save(out/(name+".boundary.json"),run(out,a.godot,name,"boundary",*arm))
            print("Boundary PASS",name,flush=True)
        if a.distance:
            base=read(out/"race.json")["position"]
            save(out/"fast_win.json",fixture(base,[("white","classic_king","a1",0),
                 ("white","rook","h5",0),("black","classic_king","h8",5)],"fast_win"))
            save(out/"fast_win.boundary.json",run(out,a.godot,"fast_win","boundary",*arm))
            print("Terminal ordering PASS",flush=True)
    if a.stage in ("all","trials"):
        assert (out/"veto.boundary.json").exists()
        for rep in range(3):
            arms=[("static","native"),("cheap","tactical"),("cheap","native"),("static","tactical")]
            for ev,order in arms[rep:]+arms[:rep]:
                for name in (("wraith42","cannon158") if rep==1 else ("cannon158","wraith42")):
                    r=run(out,a.godot,name,"trial",ev,order,3,7000,-1)
                    assert r["stop"] in ("","clock") and r["status"] in ("completed","last_completed","unverified_fallback","all_refuted")
                    save(out/f"{name}.{ev}.{order}.{rep}.trial.json",r)
                    print(name,ev,order,rep,r["depth"],[notation(m) for m in r["line"]],flush=True)
    if a.stage in ("all","grade"):
        files=sorted(out.glob("*.trial.json")); assert len(files)==24
        for name in ("wraith42","cannon158"):
            path=out/(name+".json")
            choices={json.dumps(m,sort_keys=True):m for f in files if f.name.startswith(name)
                     for m in read(f)["line"][:1]}
            dst=out/(name+".choices.json");save(dst,list(choices.values()))
            grade=engine(a.godot,out,path,"audit","--reply-facts=on","--audit-choices="+str(dst))
            save(out/(name+".grade.json"),grade)
            if name=="cannon158":
                f=read(path)
                c=next(c for c in read(out/"frozen.json")["cases"] if c["id"]==name)
                f["study"]=source(c)["grader"]
                path=out/"cannon.grader.json";save(path,f)
                save(out/"cannon.proofs.json",[engine(a.godot,out,path,"previous-defense",
                    "--challenge="+json.dumps(m),"--all-answers=on") for m in choices.values()])
        scorecard(out)


if __name__=="__main__":
    main()

"""Unassisted 3-ply selective terminal horizon. From root: --godot PATH --out NEW_DIR."""
import argparse
from pathlib import Path

from grade_dupre_m4 import helper
from run_dupre_depth_exam import notation, read, run, save, sha
from run_dupre_m4 import initialize, verify_inputs


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", required=True, type=Path)
    args=ap.parse_args(); g=args.godot; out=args.out.resolve()
    initialize(out,g); verify_inputs(out)
    prior=read("tools/dupre_sibling_m4_results.json")
    refs=read("tools/dupre_sibling_order_results.json")
    req=out/"challenge.json"
    save(req,dict(prefix=[refs["matched"]["cannon158"]["sibling"]["root"]],challenge="Qb8"))
    child=helper(g,out,"dupre_m4_branch.gd","BRANCH ",out/"cannon158.json",req)
    save(out/"qb8.json",dict(position=child["position"]))
    names=("cannon158","wraith42","qb8","race","win44","quarterly100","promotion","cannon34")
    pins={}
    for n in names:
        position=read(out/(n+".json"))["position"]
        pins[n]=sha(position)
        assert pins[n]==(refs["positions"]["qb8"] if n=="qb8" else prior["positions"][n])
        # Never send historical decisions, grader context or targets to the search.
        save(out/(n+".json"),dict(position=position))
    build=read(out/"build.json")
    report=dict(positions=pins,build={k:build[k] for k in ("head","host","godot","inputs_sha256")},runs=[])
    def take(name,arm,ms,rep):
        dep=4 if arm=="full4" else 3
        r=run(out,g,name,"terminal-leaf" if arm=="leaf" else "trial","cheap","tactical",dep,ms,-1,"--distance","--sibling-first")
        assert r["line"] and r["stop"] in ("","clock") and (ms>=0 or r["depth"]==dep and r["status"]=="completed")
        row={k:r[k] for k in ("status","depth","value","stop","elapsed_us","resolutions","line")}
        row.update(name=name,arm=arm,limit_ms=ms,rep=rep,pv=[notation(m) for m in r["line"]],
                   iterations=[dict(depth=i["depth"],score=i["score"],root=notation(i["line"][0]),us=i["elapsed_us"]) for i in r["iterations"]])
        if arm=="leaf":
            row["leaf"]=h=r["terminal_leaf"]
            assert h["wins"]+h["nonwins"]<=h["resolutions"]<=r["resolutions"]
        save(out/f"{name}.{arm}.{ms}.{rep}.json",r)
        report["runs"].append(row)
        save(out/"scorecard.json",report)
        print(name,arm,ms,rep,r["depth"],row["pv"],round(r["elapsed_us"]/1e6,2),r["resolutions"],flush=True)
        return r
    # Alternate arms and board order. No competing Godot processes.
    for rep in range(3):
        for name in (("cannon158","wraith42") if rep%2==0 else ("wraith42","cannon158")):
            arms=("base3","leaf") if (rep+(name=="wraith42"))%2==0 else ("leaf","base3")
            for arm in arms: take(name,arm,7000,rep)
    for name in ("cannon158","wraith42","qb8"):
        for arm in ("base3","leaf","full4"):
            take(name,arm,-1,0)
        if name=="qb8": take(name,"leaf",7000,0)
    for name in ("race","win44","quarterly100","promotion","cannon34"):
        take(name,"base3",7000,0)
        take(name,"leaf",7000,0)
    # Attach independent historical grades by full native identity, not by score,
    # notation, or the assumption that only one permissible move is safe.
    for r in report["runs"]:
        name=r["name"]; move=r["line"][0]; grade=None
        for rec in prior["cases"].get(name,[])+(prior["uncapped"] if name=="cannon158" else []):
            if rec["selected"]==move:
                grade={k:rec[k] for k in ("safe","survival","immediate_win","immediate_loss") if k in rec}
                break
        if name=="qb8" and move==refs["matched"]["qb8"]["sibling"]["root"]:
            grade={"resists_immediate_kill":True}
        r["independent_grade"]=grade
    save(out/"scorecard.json",report)
    diagnose(out,g)


def diagnose(out,g):
    report=read(out/"scorecard.json")
    moves=[]
    for arm in ("base3","leaf","full4"):
        choice=read(out/f"wraith42.{arm}.-1.0.json")["line"][0]
        if choice not in moves: moves.append(choice)
    save(out/"wraith_compare.json",dict(read(out/"wraith42.json"),compare=moves))
    rows=run(out,g,"wraith_compare","leaf-diagnose","--distance","--sibling-first")["rows"]
    assert len(rows)==3*len(moves)
    report["post_hoc_wraith_exact_roots"]=rows
    save(out/"scorecard.json",report)


if __name__=="__main__":
    main()

"""M5 isolated paired exam. From the game root: --godot PATH --out NEW_DIR."""
import argparse
from pathlib import Path

from run_dupre_m4 import initialize, verify_inputs
from run_dupre_depth_exam import read, save, sha, run, notation
from grade_dupre_m4 import helper


def trial(out,g,name,arm,depth,ms,label):
    flag={"pv":["--pv-first"],"sibling":["--sibling-first"],"base":[]}[arm]
    r=run(out,g,name,"trial","cheap","tactical",depth,ms,-1,"--distance",*flag)
    assert r["terminal_scoring"]=="distance" and r["previous_line_first"]==(arm=="pv")
    assert r["sibling_first"]==(arm=="sibling")
    assert r["stop"] in ("","clock") and r["line"]
    if ms<0: assert r["status"]=="completed" and r["depth"]==depth
    save(out/f"{name}.{arm}.{label}.json",r)
    fields=("depth","status","value","elapsed_us","resolutions","cutoffs","eval_us","ordering_us")
    row={k:r[k] for k in fields}
    if arm=="sibling":
        row["sibling"]=h=r["sibling"]
        assert h["early_cuts"]<=h["matches"]<=h["probes"]
        if r["status"]=="completed": assert h["generated"]-h["ranked"]==h["matches"]+h["unranked_remainder"]
    row.update(pv=[notation(a) for a in r["line"]],root=r["line"][0],
               last_iteration_started=[notation(a) for a in r["last_iteration_started"]],
               iterations=[{k:i[k] for k in ("depth","score","resolutions","elapsed_us","hint_hits","hint_promotions")} for i in r["iterations"]])
    print(label,name,arm,row["depth"],row["pv"][0],row["resolutions"],round(row["elapsed_us"]/1e6,2),flush=True)
    return row


def summarize(report):
    # Grade exact native actions (path included) against the independently
    # adjudicated roots on the identical frozen positions. Fail closed on a
    # novel choice: do not guess its safety or award credit by square name.
    ref=read("tools/dupre_terminal_distance_results.json")
    targets={"cannon158":"survival","wraith42":"safe"}
    grades={}
    for name,field in targets.items():
        assert report["positions"][name]==ref["positions"][name]
        known=ref["cases"][name]+(ref["uncapped"] if name=="cannon158" else [])
        grades[name]={sha(r["selected"]):(r[field]=="holds all setups" if name=="cannon158" else r[field]) for r in known}
    report["timed_outcomes"]={}
    for name in targets:
        counts={arm:dict(success=0,failed=0,ungraded=0) for arm in ("base",report.get("experiment","pv"))}
        for pair in report["timed"]:
            if pair["position"]!=name: continue
            for arm,r in pair["results"].items():
                valid=grades[name].get(sha(r["root"]))
                counts[arm]["ungraded" if valid is None else "success" if valid else "failed"]+=1
        report["timed_outcomes"][name]=counts
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--sibling-first",action="store_true",help="measure sibling cutoff hints instead of PV hints")
    a=ap.parse_args(); out=a.out.resolve()
    initialize(out,a.godot); verify_inputs(out)
    ref=read("tools/dupre_terminal_distance_results.json")
    req=out/"qb8.request.json"
    save(req,dict(prefix=[ref["uncapped"][-1]["selected"]],challenge="Qb8"))
    branch=helper(a.godot,out,"dupre_m4_branch.gd","BRANCH ",out/"cannon158.json",req)
    assert notation(branch["challenge"])=="b6-b8"
    save(out/"qb8.json",dict(position=branch["position"]))
    build=read(out/"build.json")
    exp="sibling" if a.sibling_first else "pv"
    report=dict(experiment=exp, build={k:build[k] for k in ("godot","host","head","inputs_sha256")},
                positions={n:sha(read(out/(n+".json"))["position"]) for n in ("cannon158","wraith42","qb8")},
                matched={},timed=[])
    # Same score, depth and legal set; different stable order can legitimately
    # return a different equally good move. Preserve actual native choices.
    for idx,(name,depth) in enumerate((("cannon158",4),("wraith42",3),("qb8",4))):
        pair={arm:trial(out,a.godot,name,arm,depth,-1,"full") for arm in ((exp,"base") if idx%2 else ("base",exp))}
        assert [i["score"] for i in pair[exp]["iterations"]]==[i["score"] for i in pair["base"]["iterations"]]
        if a.sibling_first: assert pair[exp]["sibling"]["early_cuts"]>0
        else: assert pair[exp]["iterations"][-1]["hint_hits"]>0
        assert pair["base"]["iterations"][-1]["hint_hits"]==0
        if name=="qb8": assert all(r["pv"][0]=="a6-c8" and r["value"]==-999996 for r in pair.values())
        report["matched"][name]=pair
    for rep in range(3):
        for name in (("wraith42","cannon158") if rep%2 else ("cannon158","wraith42")):
            pair={arm:trial(out,a.godot,name,arm,4,7000,str(rep)) for arm in ((exp,"base") if (rep+(name=="wraith42"))%2 else ("base",exp))}
            report["timed"].append(dict(position=name,rep=rep,sequence=list(pair),results=pair))
    save(out/"paired.json",summarize(report))


if __name__=="__main__":
    main()

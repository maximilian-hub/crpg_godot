"""Seven-second decision-time trade probe. Run serially from the game root."""
import argparse
from pathlib import Path

from run_dupre_depth_exam import read, save, sha, run, notation
from run_dupre_planning_exam import source
from review_dupre_matches import fixture


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True); ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): ap.error("use a fresh output directory")
    cases=read("tools/dupre_planning_exam.json")["cases"]
    pos={}
    for case in cases:
        if case["id"] not in ("wraith42","cannon158"): continue
        s=source(case)["fixture"]["position"]
        assert sha(s)==case["position_sha256"]
        pos[case["id"]]=s
    _,stem,i,pin=next(r for r in read("tools/dupre_fallback_cases.json") if r[0]=="slime85")
    game=read(Path("saved_matches")/(stem+".crpggame"))
    pos["slime85"]=fixture(game,stem,i)["position"]
    f,n=game["frames"][i:i+2]
    assert sha([pos["slime85"],f["action"],n["action"]])==pin
    for c in read("tools/dupre_trade_results.json")["controls"]:
        pos["hp"+str(c["hp"])]=c["position"]
    for name,p in pos.items(): save(out/(name+".json"),dict(position=p))
    report=dict(positions={k:sha(v) for k,v in pos.items()},runs=[])
    def trial(name,arm,ms,rep):
        r=run(out,args.godot,name,arm,"cheap","tactical",3,ms,-1,"--distance","--sibling-first")
        assert r["line"] and r["sibling_first"] and r["stop"] in ("","clock")
        if ms<0: assert r["depth"]==3 and r["status"]=="completed"
        save(out/f"{name}.{arm}.{ms}.{rep}.json",r)
        row=dict(name=name,arm=arm,ms=ms,rep=rep,pv=[notation(a) for a in r["line"]],
                 **{k:r[k] for k in ("line","status","stop","value","resolutions","elapsed_us","depth")})
        if arm=="trade-leaf": row["probe"]=r["trade_probe"]
        report["runs"].append(row); save(out/"scorecard.json",report)
        print(name,arm,ms,rep,row["pv"][0],r["depth"],round(r["elapsed_us"]/1e6,2),row.get("probe",{}).get("outcomes"),flush=True)
        return r
    names=["cannon158","wraith42","slime85","hp2","hp3"]
    for rep in range(2):
        for name in (names if rep==0 else reversed(names)):
            arms=["terminal-leaf","trade-leaf"]
            if (rep+names.index(name))%2: arms.reverse()
            pair=[trial(name,arm,7000,rep) for arm in arms]
            common=min(2,*(r["depth"] for r in pair))
            scores=[[(i["score"],i["line"]) for i in r["iterations"][:common]] for r in pair]
            assert scores[0]==scores[1]
    for arm in ("terminal-leaf","trade-leaf"): trial("wraith42",arm,-1,0)


if __name__=="__main__": main()

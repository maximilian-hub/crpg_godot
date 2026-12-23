"""Single-search comparison of two timeout policies, with both decisions executed."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, read, require, save, sha
from grade_dupre_challenger import native
from run_dupre_challenger import TRIALS, build, prepare, requests, stable

PAIR = "res://tools/dupre_pair_probe.gd"


def protocol(godot,panel):
    return dict(build=build(godot), panel=sha(panel), staged=False,
                trials=[list(t) for t in TRIALS], probe=digest(Path(PAIR[6:])),runner=digest(Path(__file__)))


def validate_pair(r,request):
    s = r["search"]
    require(s["stop"] in ("","work","clock") and s["execution_matches"],"Invalid execution")
    require(s["depth"]==len(s["iterations"]) and (s["stop"] or s["depth"]==request["depth"]),"Partial depth")
    require(request["work"]<0 or s["resolutions"]<=request["work"],"Over work limit")
    for i,it in enumerate(s["iterations"],1):
        require(it["depth"]==i and (request["ms"]<0 or it["ready_us"]<=request["ms"]*1000),"Late result")
    if "ordinary" not in r:
        require("pair" not in s and s["status"]!="partial_comparison","Missing comparison")
        if s["status"] in ("completed","last_completed"):
            require(s["line"]==s["iterations"][-1]["line"] and s["value"]==s["iterations"][-1]["score"],
                    "Incomplete line played")
        return
    pair = s["pair"]
    require(s["status"]=="partial_comparison" and s["value"] is None and
            s["stop"] in ("clock","work") and not s["assumptions"]["samples"],"Improper score or sample")
    require(3<=pair["depth"]==s["attempted"]==s["depth"]+1 and
            2<=pair["completed_roots"]<s["legal"],"Not a pair in an interrupted iteration")
    require(pair["prior"]["bound"]==pair["alternative"]["bound"]=="exact" and
            pair["prior"]["value"]<pair["alternative"]["value"],"Unproven preference")
    require(native(r["played"])==pair["alternative"]["action"] and
            native(r["ordinary"])==pair["prior"]["action"]==native(s["iterations"][-1]["line"][0]),
            "Live replay disagrees")
    require(all(v["root"]!=native(r["played"]) for v in s["vetoes"]),"Ignored veto")


def measure(godot,out):
    out.mkdir(exist_ok=True,parents=True)
    require(not any(out.iterdir()),"Use a fresh output directory")
    panel = prepare(godot,out)
    spec = protocol(godot,panel)
    save(out/"protocol.json",spec)
    save(out/"panel.json",panel)
    for label,ms,work in TRIALS:
        folder = out/label
        folder.mkdir()
        batch = requests(panel,ms,work,False)
        rows = invoke(godot,folder,"play",batch,script=PAIR)
        for r,p in zip(rows,batch): validate_pair(r,p)
        if label=="fixed2":
            require(stable(rows)==stable(read(out/"fixed1/play.out")),"Fixed work divergence")
        require(protocol(godot,panel)==spec,"Changed build")
        save(folder/"commit.json",dict(inputs=sha(batch),outputs=sha(rows),stable=sha(stable(rows))))
        print(label,len(rows),"locked,",sum("ordinary" in r for r in rows),"changes",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.out.resolve())

"""Matched repetition of the royal horizon with one optional recapture sequence."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, require, read, save, sha
from grade_dupre_challenger import native
from run_dupre_challenger import stable
from run_dupre_horizon import CASES, LIMITS, boards, protocol, schedule
from run_dupre_pair_probe import validate_pair

PROBE = "res://tools/dupre_exchange_probe.gd"
ARMS = ("kill", "exchange")


def plan(godot,panel):
    base = protocol(godot,panel)
    base.update(arms=list(ARMS),exchange=digest(Path(PROBE[6:])),driver=digest(Path(__file__)))
    return base


def requests(panel,label,ms,work):
    result = []
    for row in schedule(panel,label,ms,work):
        name = row["id"].split(".")[0]
        enabled = row["arm"]=="kill"
        result.append(dict(row,id=name+"."+ARMS[int(enabled)],arm="kill",exchange=enabled))
    return result


def validate(rows,batch):
    require([r["id"] for r in rows]==[q["id"] for q in batch],"Missing executions")
    early = {}
    for row,q in zip(rows,batch):
        validate_pair(row,q)
        name,arm = row["id"].split(".")
        s = row["search"]
        x = s["extension"]
        require(("exchange" in x)==(arm=="exchange"),"Wrong arm")
        extra = x.get("exchange",{}).get("resolutions",0)
        require(x["wins"]+x["nonwins"]<=x["resolutions"]<=s["resolutions"]-extra,"Transition count")
        require(s["depth"]==3 or s["stop"] in ("clock","work"),"Abandoned search")
        if q["work"]==q["ms"]==-1: require(not s["stop"],"Uncapped search interrupted")
        for visit in s["root_visits"]:
            if visit.get("bound")!="exact":
                require("line" not in visit,"Forecast from a bound")
                continue
            line,d = visit["line"],visit["depth"]
            require(native(line[0])==visit["action"] and (len(line)>=d or line[-1]["winner"]),"Forecast")
            if len(line)>d:
                require(d==3,"Extended a shallow iteration")
                tail = line[d:]
                if tail[-1]["winner"]:
                    require(abs(visit["value"]) in (0,1000000-len(line)),"Terminal distance")
                    if tail[-1]["winner"]==tail[-1]["color"]: tail = tail[:-1]
                require(len(tail)<=(2 if arm=="exchange" else 0) and
                        all(a["kind"]==0 and a["target"]==line[2]["target"] for a in tail),"Unbounded exchange")
        for it in s["iterations"]:
            d = it["depth"]
            if d<3: require(early.setdefault((name,d),stable(it))==stable(it),"Shallow drift")
            stage = [v for v in s["root_visits"] if v["depth"]==d]
            require(len(stage)==s["legal"] and stage[-1]["through"]==it["resolutions"],"Partial depth")
            require(any(v.get("line")==it["line"] and v["value"]==it["score"] for v in stage),"No exact line")


def run(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"Use a fresh output directory")
    panel = boards(godot,out)
    spec = plan(godot,panel)
    save(out/"panel.json",panel)
    save(out/"protocol.json",spec)
    for label,ms,work in LIMITS:
        folder = out/label
        folder.mkdir()
        batch = requests(panel,label,ms,work)
        rows = invoke(godot,folder,"play",batch,script=PROBE)
        validate(rows,batch)
        if label=="fixed2": require(stable(rows)==stable(read(out/"fixed1/play.out")),"Work drift")
        require(plan(godot,panel)==spec,"Changed build")
        save(folder/"commit.json",dict(inputs=sha(batch),outputs=sha(rows),stable=sha(stable(rows))))
        print(label, len(rows), "locked",flush=True)


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    run(args.godot,args.out.resolve())

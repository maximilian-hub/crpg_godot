"""Public three-ply horizon pilot. Only frozen excerpts enter the search."""
import argparse
from pathlib import Path

from dupre_supplement import digest, invoke, move, read, require, save, sha
from grade_dupre_challenger import native
from run_dupre_challenger import build, prepare, stable
from run_dupre_depth_exam import fixture
from run_dupre_ordering import positions, REFERENCE
from run_dupre_pair_probe import PAIR, validate_pair

PROBE = "res://tools/dupre_horizon_probe.gd"
CASES = ("cannon158", "qb8", "wraith42", "queen20", "poison", "fork14",
         "charge48", "win44", "race", "quarterly100")
ARMS = ("plain", "kill")
LIMITS = (("fixed1",-1,840), ("fixed2",-1,840), ("seven1",7000,-1),
          ("seven2",7000,-1), ("seven3",7000,-1), ("full",-1,-1))


def protocol(godot, panel):
    files = [Path(__file__), Path(PROBE[6:]), Path(PAIR[6:]), Path("tools/dupre_terminal_leaf.gd"),
             Path("tools/run_dupre_ordering.py"), Path("tools/run_dupre_depth_exam.py"),
             Path("tools/run_dupre_pair_probe.py"), Path("tools/dupre_challenger_lines.gd"), REFERENCE]
    return dict(build=build(godot), tools={p.name:digest(p) for p in files},
                panel=sha(panel), positions={n:sha(p["position"]) for n,p in panel.items()},
                cases=list(CASES), arms=list(ARMS), depth=3, limits=[list(x) for x in LIMITS])


def boards(godot, out):
    pool = {p["id"]:p for p in prepare(godot, out)}
    branch = positions(godot, out)
    for name in ("cannon158","wraith42"):
        require(pool[name]["position"]==branch[name]["position"],"Different branch origin")
    pool["qb8"] = branch["qb8"]
    bait = fixture(pool["race"]["position"], [
        ("white","classic_king","a1",0), ("black","classic_king","h8",0),
        ("white","rook","d4",0), ("black","pawn","d5",0), ("black","bishop","e6",0)])
    pool["poison"] = dict(bait, context=dict(seed=90210))
    return {n:{k:pool[n][k] for k in ("position","context")} for n in CASES}


def schedule(panel, label, ms, work):
    turn = int(label[-1])-1 if label.startswith("seven") else 0
    rows = []
    for i,n in enumerate(CASES[turn:]+CASES[:turn]):
        for arm in (ARMS if (CASES.index(n)+turn)%2==0 else ARMS[::-1]):
            rows.append(dict(panel[n],id=n+"."+arm,arm=arm,ms=ms,work=work,depth=3,staged=False))
    return rows


def check(rows, batch):
    require([r["id"] for r in rows]==[b["id"] for b in batch],"Partial batch")
    early = {}
    for row, request in zip(rows,batch):
        validate_pair(row,request)
        name,arm = row["id"].split(".")
        s = row["search"]
        x = s["extension"]
        require(0 <= x["wins"]+x["nonwins"] <= x["resolutions"] <= s["resolutions"],"Bad accounting")
        require(arm!="plain" or x["tested"]==0,"Extension leaked into plain")
        require(s["stop"] or s["depth"]==3,"Abandoned iteration")
        if request["ms"]==request["work"]==-1:
            require(not s["stop"] and x["wins"]+x["nonwins"]==x["resolutions"],"Incomplete full search")
        visits = s["root_visits"]
        for v in visits:
            if v.get("bound")!="exact":
                require("line" not in v,"Bound with forecast")
                continue
            line = v["line"]
            d = v["depth"]
            require(line and native(line[0])==v["action"],"Wrong forecast")
            if len(line)>d:
                require(arm=="kill" and d==3 and len(line)==4 and
                        line[-1]["winner"]==line[-1]["color"] and abs(v["value"])==999996,
                        "Unverified extension")
            elif len(line)<d:
                require(line[-1]["winner"],"Short nonterminal line")
        for it in s["iterations"]:
            d = it["depth"]
            if d<3:
                require(early.setdefault((name,d),stable(it))==stable(it),"Changed shallow search")
            stage = [v for v in visits if v["depth"]==d]
            require(len(stage)==s["legal"] and stage[-1]["through"]==it["resolutions"],"Missing root")
            require(any(v.get("line")==it["line"] and v["value"]==it["score"] for v in stage),
                    "Published estimate without matching exact root")


def measure(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    panel = boards(godot,out)
    spec = protocol(godot,panel)
    save(out/"panel.json",panel)
    save(out/"protocol.json",spec)
    for label,ms,work in LIMITS:
        folder = out/label
        folder.mkdir()
        batch = schedule(panel,label,ms,work)
        rows = invoke(godot,folder,"play",batch,script=PROBE)
        check(rows,batch)
        if label=="fixed2":
            require(stable(rows)==stable(read(out/"fixed1/play.out")),"Work drift")
        require(spec==protocol(godot,panel),"Build drift")
        save(folder/"commit.json",dict(inputs=sha(batch),outputs=sha(rows),stable=sha(stable(rows))))
        print(label, "locked", len(rows), "decisions", flush=True)


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    measure(args.godot,args.out.resolve())

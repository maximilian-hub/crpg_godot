"""Public, paired M5 pilot. Run measure, then grade, on the same build."""
import argparse
from pathlib import Path

from challenge_dupre_lines import BRANCH
from dupre_supplement import digest, invoke, move, read, require, save, sha
from run_dupre_challenger import build, play, stable
from run_dupre_planning_exam import freeze

REFERENCE = Path("tools/dupre_challenger_lines.json")
ARMS = ("tactical", "sibling", "royal")
HORIZONS = {"wraith42":3, "cannon158":4, "qb8":4}
LIMITS = (("fixed1",-1,256), ("fixed2",-1,256),
          ("seven1",7000,-1), ("seven2",7000,-1), ("seven3",7000,-1), ("full",-1,-1))


def protocol(godot, panel):
    return dict(build=build(godot), panel=sha(panel), runner=digest(Path(__file__)),
                branch=digest(Path(BRANCH[6:])), reference=digest(REFERENCE),
                arms=list(ARMS), horizons=HORIZONS, limits=[list(v) for v in LIMITS])


def positions(godot, out):
    folder = out/"fixtures"
    folder.mkdir()
    _, originals = freeze(folder,godot,archive_dir=None)
    panel = {k:dict(position=originals[k]["position"],context=originals[k]["review_context"])
             for k in ("wraith42","cannon158")}
    # The reply position is a separate test. Only the resulting board and
    # ordinary past history enter play, never the reference continuation.
    line, = [v["line"] for k,v in read(REFERENCE)["lines"].items() if k.startswith("uncapped.cannon158.")]
    root = panel["cannon158"]
    post, = invoke(godot,folder,"grade",[dict(id="qb8",position=root["position"],
                       actions=line[:1],replies=["b6b8"])],script=BRANCH)
    require(post["line"]==line[:2] and not post["winner"],"Changed Qb8 setup")
    ctx = root["context"]
    panel["qb8"] = dict(position=post["position"],context=dict(ctx,
        own_actions=ctx["own_actions"]+line[:1],settled_history=(ctx["settled_history"]+post["own_history"])[-12:]))
    return panel


def schedule(panel,label,ms,work):
    # Each timed arm gets first, middle and last place once on each board.
    turn = int(label[-1])-1 if label.startswith("seven") else 0
    names = list(HORIZONS)
    batch = []
    for name in names[turn:]+names[:turn]:
        offset = (turn+names.index(name))%len(ARMS)
        for arm in ARMS[offset:]+ARMS[:offset]:
            batch.append(dict(panel[name],id=name+"."+arm,ms=ms,work=work,trace_roots=True,
                              depth=HORIZONS[name] if label=="full" else 4,
                              staged=arm!="tactical",royal=arm=="royal"))
    return batch


def validate_batch(rows,requests):
    require([r["id"] for r in rows]==[r["id"] for r in requests],"Missing trial")
    values = {}
    for r,p in zip(rows,requests):
        name,arm = r["id"].split(".")
        s = r["search"]
        require(s["execution_matches"],"Predicted action did not execute")
        require(s["sibling"]["ranked"]<=s["sibling"]["generated"],"Impossible ranking count")
        require(arm=="royal" or s["royal_hints"]==0,"Arm leakage")
        require(arm!="tactical" or s["sibling"]["probes"]==0,"Probe leakage")
        require(s["stop"] or s["depth"]==p["depth"],"Incomplete result")
        if p["ms"]==p["work"]==-1:
            require(not s["stop"] and s["depth"]==p["depth"],"Uncapped run failed")
        visits = s["root_visits"]
        require(len(visits)==s["legal"]*max(0,s["attempted"]-1)+len(s["last_iteration_started"]),
                "Missing root trace")
        for it in s["iterations"]:
            key = name,it["depth"]
            require(values.setdefault(key,it["score"])==it["score"],"Value changed "+str(key))
            roots = [v for v in visits if v["depth"]==it["depth"]]
            require(len(roots)==s["legal"] and all("bound" in v for v in roots),"Partial depth")
            require(roots[-1]["through"]==it["resolutions"],"Wrong work accounting")
            require(it["ranked"]<=it["generated"],"Wrong generation count")


def measure(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    require(not any(out.iterdir()),"Use a fresh output directory")
    panel = positions(godot,out)
    spec = protocol(godot,panel)
    save(out/"panel.json",panel)
    save(out/"protocol.json",spec)
    for label,ms,work in LIMITS:
        batch = schedule(panel,label,ms,work)
        rows = play(godot,out/label,batch)
        validate_batch(rows,batch)
        if label=="fixed2":
            require(stable(rows)==stable(read(out/"fixed1/play.out")),"Fixed work divergence")
        require(protocol(godot,panel)==spec,"Changed build")
        print(label,len(rows),"locked",flush=True)


def committed(godot,out):
    panel = read(out/"panel.json")
    spec = read(out/"protocol.json")
    require(spec==protocol(godot,panel),"Changed inputs or build")
    batches = {}
    for label,ms,work in LIMITS:
        path = out/label
        rows = read(path/"play.out")
        inputs = schedule(panel,label,ms,work)
        require(read(path/"commit.json")==dict(inputs=sha(inputs),outputs=sha(rows),stable=sha(stable(rows))),
                "Changed batch "+label)
        validate_batch(rows,inputs)
        batches[label] = rows
    require(stable(batches["fixed1"])==stable(batches["fixed2"]),"Fixed work divergence")
    return spec,panel,batches


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.out.resolve())

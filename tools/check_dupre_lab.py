"""Verify each commitment in the signed development scene against Godot and the diagnostic engine."""
import argparse
from pathlib import Path

from build_dupre_engine import LIB, checked
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_engine_baseline import verified
from dupre_engine_cases import resource
from dupre_lab_package import ROOT, validate
from dupre_lab_play import inspect, replay
from dupre_lab_scene import CONTROLS, DESKTOP, DISPLAY, GROUPS, PREVIEW, READY, cases
from dupre_native_coverage import notation, request
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_wraith_display import game, state, stats
from run_dupre_wraith_readiness import actual_moves, describe
from run_dupre_wraith_worker import check_row

ARCHIVE = ROOT/"checks.json"


def sources():
    paths = [Path(__file__),Path("tools/dupre_lab_scene.py"),Path("tools/dupre_lab_play.py"),
             Path("tools/dupre_lab_package.py"),ROOT/"protocol.json",ROOT/"trials.gd",ROOT/"ownership.gd",
             PREVIEW/"check.gd",READY/"scene.gd",READY/"replay.gd",DESKTOP,
             DISPLAY/"controls.gd",DISPLAY/"clock.gd"]
    return {resource(p):digest(p) for p in paths}


def identity(info,package,manifest):
    compare([package.name,manifest["files"][LIB],"development",manifest["rules"]],
            [info[k] for k in ("release","build","study","rules")])


def validate_step(row,tag,options,package,manifest):
    info = row["info"]
    identity(info,package,manifest)
    k = row["id"]
    actor = row["action"]["color"]
    fault = options["faults"].get(k,"")
    reason = info["fallback"]
    require(row["commit_us"]>0 and row["fallback"]==bool(reason),"Timing or fallback "+tag)
    if k in ("giant22","queen20"):
        compare([False,"regular","dupre","unsupported king","regular",0],[row["native"],info["player"],
                row["brain"],reason,info["stop"],info["depth"]])
        compare(["Unsupported king","Using regular Dupré"],row["status"])
        require("forecast" not in row and "Regular Dupré" in row["text"],"False coverage")
        return
    pace = "balanced" if actor in options["balanced"].get(k,[]) else "maximum"
    compare([True,0 if fault=="expire" else 7000,0 if fault=="zero" else -1,pace,7,TARGETS[pace]],
            [row["native"],row["ms"],row["work"],info["pace"],info["depth_cap"],info["target"]],tag)
    require(0<row["ticket_us"]<=row["commit_us"]<=7_000_000,"Out of time "+tag)
    compare(row["text"],row["status"][1])
    compare({k:v for k,v in row["selected"].items() if k!="promotion"},row["action"])
    f = row["forecast"]
    compare([f.get(a,v) for a,v in (("depth",0),("resolutions",0),("nodes",0),("verification","none"),
                                    ("verified_replies",0),("replay_work",0))],
            [info[x] for x in ("depth","work","nodes","verification","verified_replies","replay_work")])
    compare(0 if fault=="expire" else 1,row["calls"])
    if fault in ("expire","late"):
        compare(["emergency","emergency","deadline",{}],[info["player"],row["brain"],reason,f])
        require("Emergency move" in row["text"],tag)
    else:
        compare(["worker","dupre_experimental","unverified_fallback" if fault=="zero" else ""],
                [info["player"],row["brain"],reason])
        compare(f["stop"] or f["status"],info["stop"])
        require(pace.capitalize() in row["text"] and str(info["depth"])+" ply" in row["text"],tag)
        if not fault: require(f["depth"]>0,"Unsearched "+tag)
    if k=="charge48":
        if row["index"]==0: compare("@h8b8",notation(row["action"]))
        else:
            compare(["f7d6",23,"reply_win"],[notation(row["action"]),info["verified_replies"],info["verification"]])
            require("23 replies" in row["text"],tag)
    if k=="win44": compare(["e8e1","black"],[notation(row["action"]),row["settled"]["battle"]["result"]])
    if k.startswith("lethal."): compare([actor,"won"],[row["settled"]["battle"]["result"],info["verification"]])
    if k.startswith("trap."): require(not notation(row["action"]).startswith("@"),"Unsafe Charge")
    if k.startswith("start/"): require(info["depth"]>=6,tag)
    for selection in row["choices"]:
        answer = "balanced" if selection["owner"] in options["balanced"].get(k,[]) else "maximum"
        compare(["dupre_experimental",answer],[selection["controller"],selection["pace"]])


def steps(data,fixtures,options,package,manifest,moves,checks):
    series = data["results"]
    expected = [(k,i) for k in options["order"] for i in range(options["turns"].get(k,1))]
    compare(expected,[(r["id"],r["index"]) for r in series])
    rows,samples,other = {},[],[]
    for i,r in enumerate(series):
        k,n = r["id"],r["index"]
        tag = k+"/"+str(n)
        source = series[i-1]["settled"] if n else fixtures[k]
        if source is None:
            source = r["position"]
            compare(32,len(source["pieces"]))
            compare(k.split("/")[1:],[next(u["type"][:-5] for u in source["pieces"]
               if u["type"].endswith("_king") and u["color"]==side) for side in ("white","black")])
        start = source if k!="impact.insertion" else dict(source,autonomous_entities=sorted(
                     source["autonomous_entities"],key=lambda x:x["id"]))
        compare(start,r["position"],tag)
        r["source"] = source
        validate_step(r,tag,options,package,manifest)
        moves.append(r)
        if r["native"]: checks.append(r)
        frames = data["frames"][tag]
        count = r["count"]
        require(0<count<=len(frames) and r["return_us"]>=0,tag)
        part = frames[:count]
        if k not in options["faults"] and r["native"]: samples.extend(part)
        other.extend(frames[count:])
        info = r["info"]
        rows[tag] = dict(describe(r),pace=info.get("pace","regular"),replies=info.get("verified_replies",0),
                         status_text=r["status"],frames=stats(part),injected=options["faults"].get(k,""),
                         return_us=r["return_us"])
    return dict(rows=rows,frames=stats(samples),settlement=stats(other) if other else None)


def answers(engine,items,proofs,lines):
    jobs = {}
    def query(r):
        if r["info"]["player"]=="emergency": return None
        f = r["forecast"]
        work = f["resolutions"] if f["stop"]=="clock" else r["work"]
        target = r["info"]["target"]
        key = sha([r["public"],target,work])
        return dict(request(key,r["public"],7,work),target=target)
    for r in items:
        q = query(r)
        if q: jobs[q["id"]] = q
    results = dict(zip(jobs,run(engine,list(jobs.values()))))
    for r in items:
        q = query(r)
        info = r["info"]
        view = stable(dict(r,actual=info["player"],reason=info["fallback"]))
        if r["work"]==0: check_row(view,r["source"],results[q["id"]])
        else: inspect(view,r["source"],info["target"],results[q["id"]] if q else None,proofs)
        for it in view["forecast"].get("iterations",[]):
            ident = sha([view["public"],it["line"],it["score"]])
            lines[ident] = (view["public"],it)
    return sha(results)


def inspect_series(label,observations,fixtures,package,manifest,moves):
    from dupre_deeper_timed import PROOF
    results,cancels = {},{}
    tests = ["side.wraith43","reset.fork14",*CONTROLS[2:]] if label=="controls" else [
             "search","held","8.white.queen","8.black.queen"]
    compare(tests,[c["id"] for c in observations])
    for obj in observations:
        key = obj["id"]
        if key in ("side.wraith43","reset.fork14"):
            require(0<obj["handler_us"]<=obj["idle_us"]<=2_000_000,key)
            cancels[key] = obj
            continue
        rows = obj["moves"]
        if key.startswith("human."):
            start = rows[0]["source"]["pieces"]
            compare(32,len(start))
            compare(["wraith_king"]*2,[u["type"] for u in start if u["type"].endswith("_king")])
        else:
            name = {"queued":"wraith43","held":"fork14" if label=="controls" else "wraith43","search":"wraith43",
                    "split":"impact.sorted","raise":"impact.sorted","blink":"ambush.white","fade":"ambush.white"}.get(
                    key,key.replace("promote.","chase."))
            compare(fixtures[name],rows[0]["source"],key)
        for a,b in zip(rows,rows[1:]): compare(a["settled"],b["source"],key)
        actions = []
        for r in rows:
            info = r["info"]
            if info:
                identity(info,package,manifest)
                compare(["worker","",7],[info["player"],info["fallback"],info["depth_cap"]])
                require(info["depth"]>0 and info["elapsed_us"]<=7_000_000,"Late or empty "+key)
                compare(TARGETS[info["pace"]],info["target"])
            moves.append(r)
            actions.append(dict(move=notation(r["action"]),actor=r["action"]["color"],choices=r["choices"],
                       player=info.get("player","human"),pace=info.get("pace"),depth=info.get("depth"),
                       owner=info.get("choice_owner"),source=state(r["source"]),settled=state(r["settled"]),
                       winner=r["settled"]["battle"]["result"]))
        results[key] = actions
    if label=="ownership":
        for key,pace in (("search","balanced"),("held","maximum")):
            lone, = results[key]
            compare(pace,lone["pace"])
        for side,pace in (("white","maximum"),("black","balanced")):
            key = "8."+side+".queen"
            line = results[key]
            compare(["worker","human"]*4,[v["player"] for v in line])
            compare([pace,None]*4,[v["pace"] for v in line])
            compare(read(PROOF)["long"]["follow"][key+"/7"]["moves"],[v["move"] for v in line])
            compare("",line[-1]["winner"])
        return dict(cases=results)
    compare(25,sum(map(len,results.values())))
    for label in ("queued","held","blink","fade"):
        row, = results[label]
        compare("worker",row["player"])
        if label in ("blink","fade"): compare(["e1e2","white"],[row["move"],row["winner"]])
    for human,pattern in (("white","hw"),("black","whw")):
        rows = results["human."+human]
        compare(pattern,"".join(r["player"][0] for r in rows))
        compare("e2e4" if human=="white" else "e7e5",rows[pattern.index("h")]["move"])
        for r in rows: compare(r["actor"]==human,r["player"]=="human")
        a,b = results["promote."+human]
        compare([human,human,"human"],[a["actor"],b["actor"],a["owner"]])
        compare([dict(owner=human,kind="promotion",controller="human",option="rook")],a["choices"])
        line = results["pass_raise."+human]
        compare(5,len(line))
        compare(line[0]["actor"],line[-1]["winner"])
    for label,n in (("split",1),("raise",2)):
        item, = results[label]
        compare("human",item["owner"])
        compare(["split","split","raise_dead","raise_dead"],[v["kind"] for v in item["choices"]])
        compare(["dupre_experimental"]*n+["human"]*(4-n),[v["controller"] for v in item["choices"]])
    return dict(cases=results,cancellation=cancels)


def check(godot,baseline,package,engine,root,out,render=False,names=GROUPS):
    verified(baseline)
    manifest = validate(package,godot)
    compare(manifest["tested"]["worker"],checked(engine)["worker"]["library"])
    boards = read(baseline/"boards.json")
    out.mkdir()
    results,checks,moves,proofs,lines = {},[],[],{},{}
    for label in names:
        folder = root/label
        data = game(folder,render)
        require("DUPRE LAB READY "+package.name in (folder/"console.txt").read_text(),"Other build")
        fixtures,opts = cases(boards,label)
        compare(fixtures,read(folder/"cases.json"))
        compare(opts,read(folder/"options.json"))
        if label in ("controls","ownership"):
            part = inspect_series(label,data["results"],fixtures,package,manifest,moves)
        else:
            part = steps(data,fixtures,opts,package,manifest,moves,checks)
        images = {p.name:digest(p) for p in folder.glob("*.png")}
        if render: require(images and "entry.png" in images or images and label in ("controls","ownership"),label)
        results[label] = dict(part,resolution=data["resolution"],images=images,raw=sha(data))
    actual_moves(godot,out/"moves",moves)
    recalculated = answers(engine,checks,proofs,lines)
    data = dict(sources=sources(),release=package.name,rendered=render,batches=results,decisions=len(moves),
                actual=sha([m["played"] for m in moves]),checked=len(checks),answers=recalculated,
                replay=replay(godot,out,proofs,lines))
    save(out/"checks.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","package","engine","root","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--groups",nargs="+",choices=GROUPS,default=GROUPS)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys),cli.render,cli.groups)
    print(result["decisions"],result["checked"],result["replay"])

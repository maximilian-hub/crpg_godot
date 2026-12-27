"""Verify the Advanced sandbox through the game, the public search and its proofs."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_engine import LIB
from check_dupre_lab import identity,validate_step
from check_dupre_native import compare
from dupre_advanced_live import audit,new_memory,profile,request
from dupre_advanced_budget import settings
from dupre_advanced_package import attest
from dupre_advanced_scene import GROUPS,group
from dupre_engine_baseline import verified
from dupre_lab_scene import CONTROLS
from dupre_native_coverage import notation
from dupre_opening_scene import MODES
from dupre_repertoire import BOOK
from dupre_supplement import digest,read,require,save,sha
import review_dupre_advanced_records as records
from run_dupre_wraith_display import game,state,stats
from run_dupre_wraith_readiness import actual_moves,describe
from run_dupre_wraith_targets import integers


def identity_and_pace(info,package,manifest):
    identity(info,package,manifest)
    compare(settings(),manifest["tested"]["profiles"])
    profile(info,manifest["tested"]["caps"])
    compare("memory" in manifest["tested"]["components"],"tried" in info)


def verify_book(r,info,active,hit):
    b = info["book"]
    start,end = r["before"],r["after"]
    compare([active,hit,r["forecast"]["depth"] if hit else 0],
            [info["book_enabled"],bool(b.get("hit")),info["checked_plies"]])
    if not active: compare([{},start,r["random_before"]],[b,end,r["random_after"]])
    if start["family"]: compare(start["family"],end["family"])
    compare(start["book_moves_played"]+int(b.get("matched",False)),end["book_moves_played"])
    require(end["book_moves_played"]<=7,"Book exceeded seven moves")
    compare(hit,"Book ·" in r["text"])
    if hit:
        family, = [v for v in read(BOOK)["families"] if v["id"]==b["family"]]
        require(active and b["matched"] and end["family"]==b["family"] and
                r["text"].split("\n")[-1]==family["name"],"Inconsistent book label")
        compare(b["proposed"],{k:v for k,v in r["selected"].items() if k!="piece_type"})
    return dict(enabled=active,hit=hit,family=end["family"],checked=info["checked_plies"],
                decision=b.get("reason",""),matched=b.get("matched",False),
                prepare_us=b.get("prepare_us",0),moves=end["book_moves_played"])


def tactical(k,r):
    info = r["info"]
    actor = r["action"]["color"]
    label = info["verification"]
    move = notation(r["action"])
    if k.startswith("opening."):
        from dupre_advanced_scene import DEVELOPMENT
        compare([DEVELOPMENT[k][1],True,"development"],
                [move,info["variation"]["changed"],info["variation"]["reason"]])
    if k=="charge48":
        if r["index"]==0: compare("@h8b8",move)
        else:
            compare(["f7d6",23,"reply_win"],[move,info["verified_replies"],label])
            require("23 replies" in r["text"],"Reply count missing")
    if k=="win44": compare(["e8e1","black"],[move,r["settled"]["battle"]["result"]])
    if k.startswith("lethal."): compare([actor,"won"],[r["settled"]["battle"]["result"],label])
    if k.startswith("trap."): require(not move.startswith("@"),"Unsafe Charge")
    if k=="cannon104": compare(["longest_defense",2],[label,info["defeat_in"]])
    if k.startswith("rook."): compare("tablebase",label)
    if k=="split102":
        compare("a6a5" if not r["index"] else "b6a5",move)
        if r["index"]:
            compare([("split","black",x) for x in ([2,0],[4,1])],
                    [(x["kind"],x["owner"],x["option"]) for x in r["choices"]])
    if k=="raise18":
        compare([("raise_dead","white"),("raise_dead","black")],[(x["kind"],x["owner"]) for x in r["choices"]])
    if k.startswith("start/") and not info["book"].get("hit"):
        require(info["depth"]>=5,"Opening search below the shallow comparison")


def status(label,r,tag,opts,package,manifest):
    k,info = r["id"],r["info"]
    if not r["native"]:
        require(k in ("giant22","queen20"),"Unexpected regular opponent")
        validate_step(r,tag,opts,package,manifest)
        return {}
    identity_and_pace(info,package,manifest)
    actor = r["action"]["color"]
    def pace(who): return "balanced" if who in opts["balanced"].get(k,[]) else "maximum"
    fault = opts["faults"].get(k)
    expire,zero = fault=="expire",fault=="zero"
    f = r["forecast"]
    hit = f.get("stop")=="book"
    exact = f.get("verification")=="tablebase"
    compare([pace(actor),0 if expire else 7000,0 if zero else -1,int(not expire),r["text"]],
            [info["pace"],r["ms"],r["work"],r["calls"],r["status"][1]],tag)
    require(0<r["ticket_us"]<=r["commit_us"],"Missing decision interval "+tag)
    reason = "deadline" if expire else "unverified_fallback" if zero else ""
    compare(["emergency" if expire else "worker","emergency" if expire else "dupre_experimental",reason,bool(reason)],
            [info["player"],r["brain"],info["fallback"],r["fallback"]],tag)
    compare({k:v for k,v in r["selected"].items() if k not in ("promotion","grant")},r["action"],tag)
    compare([0 if hit else f.get("depth",0),f.get("resolutions",0),f.get("nodes",0),
             f.get("verification","none"),f.get("verified_replies",0),f.get("replay_work",0)],
            [info[k] for k in ("depth","work","nodes","verification","verified_replies","replay_work")],tag)
    for fld in ("defense_work","defeat_in","strategy_work","tablebase"):
        compare(f.get(fld),info.get(fld),tag)
    if "variation" in f:
        why = "repetition" if info.get("tried") else "development"
        compare(dict(f["variation"],reason=why,original=f["iterations"][-1]["line"][0]),
                info["variation"],tag)
    else:
        require("variation" not in info,"Spurious tie in the move record")
    if expire:
        require(not f and "Emergency move" in r["text"],tag)
    else:
        compare(f["stop"] or f["status"],info["stop"])
        require(hit or exact or zero or info["depth"]>0,"Unverified normal action "+tag)
        compare(exact,"Solved ending ·" in r["text"])
        if not (hit or exact):
            require(pace(actor).capitalize() in r["text"] and str(info["depth"])+" ply" in r["text"],tag)
    if label=="proofs" and not (exact or k=="cannon104"):
        compare([2,"strategy_win",1],[info["depth"],info["verification"],len(r["choices"])])
    tactical(k,r)
    for choice in r["choices"]:
        compare(["dupre_experimental",pace(choice["owner"])],[choice["controller"],choice["pace"]])
    return verify_book(r,info,actor not in opts["skip"].get(k,[]),hit)


def recordings(folder,series):
    turns = [v for v in series if v["id"]=="start/classic/classic"]
    compare(6,len(turns))
    console = (folder/"console.txt").read_text().splitlines()
    games = [integers(read(folder/(name+".crpggame"))) for name in ("annotated","clean")]
    report,clean = games
    compare(report["record_id"],clean["record_id"])
    compare([(i,"Observation "+str(i),"Note "+str(i)) for i in (1,5)],
            [(v["flagged_frame"],v["observed"],v["note"]) for v in report["reports"]])
    compare(report["reports"][0],report["report"])
    compare([[],-1],[clean["reports"],clean["report"]["flagged_frame"]])
    require(not any(v for k,v in clean["report"].items() if k!="flagged_frame"),"Residual comment")
    for name,game in zip(("annotated","clean"),games):
        require("VALIDATED "+name+" 6 turns" in console,"Replay verification missing")
        compare(7,len(game["frames"]))
        compare(turns[0]["position"],game["frames"][0]["position"])
        for i,(r,saved) in enumerate(zip(turns,game["frames"][1:]),1):
            ai = saved["ai"]
            compare([i,r["action"],r["choices"],r["settled"],r["info"]],
                    [saved["index"],saved["action"],saved["selections"],saved["position"],ai["native_preview"]])
            detailed = name=="annotated" and i in (1,2,4,5,6)
            compare(detailed,"search_profile" in ai)
            if not detailed: require("candidates" not in ai,"Residual analysis")
    return dict(flags=[1,5],turns=6,replayed=12,attributed=12)


def steps(label,data,fixtures,opts,package,manifest,moves,queries):
    series = data["results"]
    expected = [(k,i) for k in opts["order"] for i in range(opts["turns"].get(k,1))]
    compare(expected,[(r["id"],r["index"]) for r in series])
    rows,samples,other,prior = {},[],[],{}
    for i,r in enumerate(series):
        k,n = r["id"],r["index"]
        tag = k+"/"+str(n)
        source = series[i-1]["settled"] if n else fixtures[k]
        if source is None:
            source = r["position"]
            compare(32,len(source["pieces"]))
            compare(k.split("/")[1:],[next(u["type"][:-5] for u in source["pieces"] if
                u["type"].endswith("_king") and u["color"]==side) for side in ("white","black")])
        start = source if k!="impact.insertion" else dict(source,autonomous_entities=sorted(
                source["autonomous_entities"],key=lambda x:x["id"]))
        compare(start,r["position"],tag)
        r["source"] = source
        advice = status(label,r,tag,opts,package,manifest)
        moves.append(r)
        if r["native"]:
            key = k,r["action"]["color"]
            if key in prior: compare(prior[key],[r["before"],r["random_before"]],tag)
            prior[key] = [r["after"],r["random_after"]]
            queries[label+"/"+tag] = r
        frames,count = data["frames"][tag],r["count"]
        require(0<count<=len(frames) and r["return_us"]>=0,tag)
        part = frames[:count]
        if k not in opts["faults"] and r["native"]: samples.extend(part)
        other.extend(frames[count:])
        info = r["info"]
        rows[tag] = dict(describe(r),pace=info.get("pace","regular"),replies=info.get("verified_replies",0),
            status_text=r["status"],frames=stats(part),injected=opts["faults"].get(k,""),
            return_us=r["return_us"],book=advice,solved=info.get("tablebase"),cap=info.get("depth_cap"),
            variation=info.get("variation"))
    return dict(rows=rows,idle=stats(data["frames"]["idle"]),frames=stats(samples),
                settlement=stats(other) if other else None)


def manual(label,observations,fixtures,package,manifest,moves):
    result,interrupt = {},{}
    expected = ["side.wraith43","reset.fork14",*CONTROLS[2:]] if label=="controls" else [
        "search","held","8.white.queen","8.black.queen"]
    compare(expected,[c["id"] for c in observations])
    for group in observations:
        case = group["id"]
        if case in ("side.wraith43","reset.fork14"):
            require(0<group["handler_us"]<=group["idle_us"]<=2_000_000,case)
            interrupt[case] = group
            continue
        rows = group["moves"]
        start = rows[0]["source"]
        if case.startswith("human."):
            compare(32,len(start["pieces"]))
            compare(["wraith_king"]*2,[u["type"] for u in start["pieces"] if u["type"].endswith("_king")])
        else:
            key = {"queued":"wraith43","held":"fork14" if label=="controls" else "wraith43",
                   "search":"wraith43","split":"impact.sorted","raise":"impact.sorted",
                   "blink":"ambush.white","fade":"ambush.white"}.get(case,case.replace("promote.","chase."))
            compare(fixtures[key],start,case)
        for a,b in zip(rows,rows[1:]): compare(a["settled"],b["source"])
        actions = []
        for r in rows:
            info = r["info"]
            if info:
                identity_and_pace(info,package,manifest)
                compare(["worker",""],[info["player"],info["fallback"]])
                require(info["elapsed_us"]<=7_000_000 and (info["depth"]>0 or
                    info.get("verification")=="tablebase" or info["book"].get("hit")),"Late or empty "+case)
            moves.append(r)
            actions.append(dict(move=notation(r["action"]),actor=r["action"]["color"],choices=r["choices"],
                player=info.get("player","human"),pace=info.get("pace"),depth=info.get("depth"),
                owner=info.get("choice_owner"),source=state(r["source"]),settled=state(r["settled"]),
                winner=r["settled"]["battle"]["result"]))
        result[case] = actions
    if label=="ownership":
        for case,pace in (("search","balanced"),("held","maximum")):
            row, = result[case]
            compare(["worker",pace],[row["player"],row["pace"]])
        for side,pace in (("white","maximum"),("black","balanced")):
            line = result["8."+side+".queen"]
            compare(["worker","human"]*4,[v["player"] for v in line])
            compare([pace,None]*4,[v["pace"] for v in line])
            compare("",line[-1]["winner"])
            for item in line: compare(item["actor"]==side,item["player"]=="worker")
    else:
        compare(25,sum(map(len,result.values())))
        for key in ("queued","held","blink","fade"):
            row, = result[key]
            compare("worker",row["player"])
            if key in ("blink","fade"): compare(["e1e2","white"],[row["move"],row["winner"]])
        for side,pattern in (("white","hw"),("black","whw")):
            rows = result["human."+side]
            compare(pattern,"".join(r["player"][0] for r in rows))
            compare("e2e4" if side=="white" else "e7e5",rows[pattern.index("h")]["move"])
            for r in rows: compare(r["actor"]==side,r["player"]=="human")
            a,b = result["promote."+side]
            compare([side,side,"human"],[a["actor"],b["actor"],a["owner"]])
            compare([dict(owner=side,kind="promotion",controller="human",option="rook")],a["choices"])
            line = result["pass_raise."+side]
            compare(5,len(line))
            compare(line[0]["actor"],line[-1]["winner"])
        for key,n in (("split",1),("raise",2)):
            r, = result[key]
            compare("human",r["owner"])
            compare(["split","split","raise_dead","raise_dead"],[v["kind"] for v in r["choices"]])
            compare(["dupre_experimental"]*n+["human"]*(4-n),[v["controller"] for v in r["choices"]])
    return dict(cases=result,cancellation=interrupt)


def review_exports(source,package,manifest):
    files = [source/"starts"/(key+".crpggame") for key in ("annotated","clean")]
    files.append(source/"tactics/variation.crpggame")
    spec = dict(release=package.name,version=manifest["tested"],worker=manifest["files"][LIB],rules=manifest["rules"])
    with TemporaryDirectory() as folder:
        dest = Path(folder)/"survey"
        batch = records.survey(files,spec,dest)
        blind = read(dest/"blind.json")
        report = records.survey(files[::-1],spec,dest,reveal=True)
        index = read(dest/"played.json")
    compare([2,7,7,0],[report[k] for k in ("games","decisions","positions","emergency")])
    compare([[],[1,5]],sorted(g["flags"] for g in index["recordings"].values()))
    compare([batch["blind"],batch["blind"]],[index["blind"],sha(blind)])
    turns = [t for game in index["recordings"].values() for t in game["turns"].values()]
    compare({t["case"] for t in turns},{q["id"] for q in blind})
    for q in blind:
        compare({"depth","id","ms","work","witness","position"},set(q))
        compare([7,-1,-1,True,records.PUBLIC,sha(q["position"])],
                [q["depth"],q["ms"],q["work"],q["witness"],q["position"]["random_states"],q["id"]])
    require(any(t["variation"].get("changed") for t in turns),"Missing development decision")
    return dict(report,questions=batch["blind"])


def check(godot,baseline,book,table,build,package,source,out,labels,rendered):
    verified(baseline)
    manifest = attest(godot,book,table,build,package)
    boards = read(baseline/"boards.json")
    out.mkdir(exist_ok=True)
    results,queries,moves = {},{},[]
    for label in labels:
        fixtures,opts,data,record = group(boards,package,source,label,rendered)
        folder = source/label
        compare(data,game(folder,rendered))
        require("DUPRE ADVANCED READY "+package.name in (folder/"console.txt").read_text(),"Wrong package")
        if label in MODES: part = manual(label,data["results"],fixtures,package,manifest,moves)
        else: part = steps(label,data,fixtures,opts,package,manifest,moves,queries)
        if label=="starts": part["recordings"] = recordings(folder,data["results"])
        if label=="tactics" and "development" in manifest["tested"]["components"]:
            require("VALIDATED development 1 turn" in (folder/"console.txt").read_text(),"Missing tie replay")
            row = data["results"][-1]
            before,after = integers(read(folder/"variation.crpggame"))["frames"]
            compare(["opening.knight",row["position"],row["settled"],row["action"],row["info"]],
                    [row["id"],before["position"],after["position"],after["action"],after["ai"]["native_preview"]])
            part["recordings"] = dict(variation=after["ai"]["native_preview"]["variation"])
        images = {p.name:digest(p) for p in folder.glob("*.png")}
        if rendered:
            require(images and ("entry.png" in images or label in MODES),label)
            for key in opts["images"]:
                name = key.replace("/","_")
                if label not in MODES:
                    require(name+".png" in images and name+"_first.png" in images,"Missing image "+key)
        results[label] = dict(part,resolution=data["resolution"],images=images,record=record)
    with TemporaryDirectory(dir=out) as tmp:
        actual_moves(godot,Path(tmp)/"moves",moves)
    inputs,stores = {},{}
    for k,r in queries.items():
        info = r["info"]
        t = dict(r,actual=info["player"],reason=info["fallback"],details=info)
        key = k.rsplit("/",1)[0]
        if not r["index"]: stores[key] = new_memory() if manifest["tested"]["memory"] else None
        q = request(t,manifest["tested"]["caps"],stores[key])
        inputs[k] = r["source"],t,q
    evidence,facts,_ = audit(godot,build,table,out,inputs)
    print("Verified",len(moves),len(queries),evidence["claims"]["lines"]["n"],evidence["proof"],flush=True)
    danger = {k:v for k,v in facts.items() if not v["safe"]}
    data = dict(script=digest(Path(__file__)),release=package.name,rendered=rendered,batches=results,
                decisions=len(moves),actual=sha([m["played"] for m in moves]),checked=len(queries),
                answers=evidence,safety=sha(facts),danger=danger)
    if {"tactics","starts"}<=set(labels) and "development" in manifest["tested"]["components"]:
        data["exports"] = review_exports(source,package,manifest)
    save(out/("window.json" if rendered else "headless.json"),data)
    return data


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","table","build","package","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--groups",nargs="+",choices=GROUPS,default=GROUPS)
    cli.add_argument("--render",action="store_true")
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys),args.groups,args.render)

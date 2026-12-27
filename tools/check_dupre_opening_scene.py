"""Validate the openings preview through the actual sandbox, worker and pure game."""
import argparse
from pathlib import Path
import tempfile

from build_dupre_book import players
from check_dupre_book_play import review
from check_dupre_lab import identity, inspect_series, sources as prior_sources, validate_step
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_engine_baseline import verified
from dupre_engine_cases import resource
from dupre_native_coverage import notation, request
from dupre_opening_package import ROOT, validate
from dupre_opening_scene import GROUPS, MODES, STEPS, cases, scripts
from dupre_pace import TARGETS
from dupre_repertoire import BOOK
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_wraith_display import game, stats
from run_dupre_wraith_readiness import actual_moves, describe
from run_dupre_wraith_worker import check_row

DRIVER = Path("tools/dupre_opening_scene.py")


def sources():
    paths = [Path(__file__),DRIVER,STEPS,Path("tools/dupre_opening_package.py"),Path("tools/check_dupre_lab.py"),
             Path("tools/check_dupre_book_play.py"),Path("tools/check_dupre_combined_clock.py"),
             Path("tools/check_dupre_grant_clock.py"),Path("tools/run_dupre_wraith_readiness.py")]
    return dict(prior_sources(),**{resource(p):digest(p) for p in paths})


def status(row,tag,opts,package,manifest):
    info = row["info"]
    k = row["id"]
    if not row["native"]:
        require(k in ("giant22","queen20"),"Unplanned regular opponent "+tag)
        validate_step(row,tag,opts,package,manifest)
        return {}
    actor = row["action"]["color"]
    enabled = actor not in opts["skip"].get(k,[])
    fault = opts["faults"].get(k)
    f = row["forecast"]
    hit = f.get("stop")=="book"
    advice = info["book"]
    compare([enabled,hit,f["depth"] if hit else 0],[info["book_enabled"],bool(advice.get("hit")),
                                                     info["checked_plies"]],tag)
    require(0<row["ticket_us"]<=row["commit_us"]<=7_000_000,"Late commitment "+tag)
    if not hit:
        # A completed answer must now survive a late frame. The grant
        # belongs to a second, recorded event, checked by review() below.
        selected = {a:b for a,b in row["selected"].items() if a!="grant"}
        options = dict(opts,faults={}) if fault=="late" else opts
        validate_step(dict(row,selected=selected),tag,options,package,manifest)
        require("Book ·" not in row["text"],"Unexpected shortcut label "+tag)
    else:
        identity(info,package,manifest)
        pace = "balanced" if actor in opts["balanced"].get(k,[]) else "maximum"
        compare([True,False,"","worker","dupre_experimental",1,7000,-1,pace,7,TARGETS[pace],0,"book"],
                [enabled,row["fallback"],info["fallback"],info["player"],row["brain"],row["calls"],row["ms"],
                 row["work"],info["pace"],info["depth_cap"],info["target"],info["depth"],info["stop"]],tag)
        compare([f["resolutions"],f["nodes"],"none",0,0],[info[x] for x in
                ("work","nodes","verification","verified_replies","replay_work")],tag)
        proposed = advice["proposed"]
        compare({a:b for a,b in row["selected"].items() if a!="piece_type"},proposed,tag)
        compare(row["text"],row["status"][1])
        family, = [entry for entry in read(BOOK)["families"] if entry["id"]==advice["family"]]
        require("Book ·" in row["text"] and row["text"].split("\n")[-1]==family["name"],
                "Wrong family label "+tag)
        require(advice["matched"] and advice["family"]==row["after"]["family"],"Wrong family "+tag)
    before,after = row["before"],row["after"]
    if not enabled:
        compare([{},before,row["random_before"]],[advice,after,row["random_after"]],tag)
    if before["family"]: compare(before["family"],after["family"],tag)
    compare(before["book_moves_played"]+int(advice.get("matched",False)),after["book_moves_played"],tag)
    require(after["book_moves_played"]<=7,"Opening limit "+tag)
    return dict(enabled=enabled,hit=hit,family=after["family"],checked=info["checked_plies"],
                decision=advice.get("reason",""),matched=advice.get("matched",False),
                proposed=notation(advice["proposed"]) if advice.get("proposed") else "",
                prepare_us=advice.get("prepare_us",0),moves=after["book_moves_played"])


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
            compare(k.split("/")[1:],[next(u["type"][:-5] for u in source["pieces"]
                    if u["type"].endswith("_king") and u["color"]==side) for side in ("white","black")])
        start = source if k!="impact.insertion" else dict(source,autonomous_entities=sorted(
                       source["autonomous_entities"],key=lambda x:x["id"]))
        compare(start,r["position"],tag)
        r["source"] = source
        advice = status(r,tag,opts,package,manifest)
        moves.append(r)
        if r["native"]:
            key = k,r["action"]["color"]
            if k.startswith("start/") and key in prior:
                compare(prior[key],[r["before"],r["random_before"]],tag)
            prior[key] = [r["after"],r["random_after"]]
            queries[label+"/"+tag] = r
        frames = data["frames"][tag]
        count = r["count"]
        require(0<count<=len(frames) and r["return_us"]>=0,tag)
        part = frames[:count]
        if k not in opts["faults"] and r["native"]: samples.extend(part)
        other.extend(frames[count:])
        info = r["info"]
        rows[tag] = dict(describe(r),pace=info.get("pace","regular"),replies=info.get("verified_replies",0),
                         status_text=r["status"],frames=stats(part),injected=opts["faults"].get(k,""),
                         return_us=r["return_us"],book=advice)
    return dict(rows=rows,idle=stats(data["frames"]["idle"]),frames=stats(samples),
                settlement=stats(other) if other else None)


def answers(godot,engine,out,queries):
    regular,exceptions = {},{}
    for tag,r in queries.items():
        info = r["info"]
        t = dict(r,actual=info["player"],reason=info["fallback"],details=info)
        if t["work"]==0 or t["ms"]==0:
            if t["ms"]==0:
                check_row(stable(t),r["source"],None,"deadline")
            else:
                q = dict(request(tag,r["public"],7,0),target=info["target"])
                answer, = run(engine,[q])
                check_row(stable(t),r["source"],answer)
            exceptions[tag] = info["fallback"]
        else:
            regular[tag] = r["source"],t,info["target"]
    return dict(review(godot,engine,out,regular),exceptions=exceptions) if regular else {}


def check(godot,baseline,package,book,root,out,render=False,names=GROUPS):
    verified(baseline)
    manifest = validate(package,godot)
    engine,_,build = players(book)
    compare(manifest["tested"]["worker"],build["library"])
    boards = read(baseline/"boards.json")
    out.mkdir()
    results,queries,moves = {},{},[]
    for label in names:
        folder = root/label
        data = game(folder,render)
        raw = sha(data)
        require("DUPRE OPENINGS READY "+package.name in (folder/"console.txt").read_text(),"Other build")
        fixtures,opts = cases(boards,label)
        compare(fixtures,read(folder/"cases.json"))
        compare(opts,read(folder/"options.json"))
        with tempfile.TemporaryDirectory(dir=out) as temp:
            generated = scripts(Path(temp),package,label)
        current = {p.name:sha(p.read_text().replace(str(folder),"<folder>").replace(str(package),"<package>"))
                   for p in sorted(folder.glob("*.gd"))}
        compare(generated,current)
        compare(dict(label=label,release=package.name,script=digest(DRIVER),controller=current,
                     inputs=sha(fixtures),options=sha(opts),results=raw),read(folder/"seal.json"))
        if label in MODES:
            part = inspect_series(label,data["results"],fixtures,package,manifest,moves)
        else:
            part = steps(label,data,fixtures,opts,package,manifest,moves,queries)
        images = {p.name:digest(p) for p in folder.glob("*.png")}
        if render:
            require(images and ("entry.png" in images or label in MODES),label)
            for key in opts["images"]:
                name = key.replace("/","_")
                if label not in MODES:
                    require(name+".png" in images and name+"_first.png" in images,"Missing board "+key)
        results[label] = dict(part,resolution=data["resolution"],images=images,raw=raw)
    actual_moves(godot,out/"moves",moves)
    verified_answers = answers(godot,engine,out,queries)
    data = dict(sources=sources(),release=package.name,rendered=render,batches=results,decisions=len(moves),
                actual=sha([m["played"] for m in moves]),checked=len(queries),answers=verified_answers)
    save(out/("window.json" if render else "headless.json"),data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","package","book","root","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--render",action="store_true")
    parser.add_argument("--groups",nargs="+",choices=GROUPS,default=GROUPS)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys),cli.render,cli.groups)
    print(result["decisions"],result["checked"],result["answers"].get("replay"))

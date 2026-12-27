"""Time the 48 crowded boards in the actual sandbox and independently check their submissions."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from build_dupre_horizon import replace
from check_dupre_advanced_scene import actual_moves,game,steps
from check_dupre_native import compare
from dupre_advanced_live import audit,new_memory,request
import dupre_advanced_middles as middle
from dupre_advanced_package import attest,validate
from dupre_advanced_scene import scripts
from dupre_advanced_scores import reliable,time_stats
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_display import stats
from time_dupre_advanced import MODES,SIDES,clock

PLAN = middle.ROOT/"display.json"
ARCHIVE = middle.ROOT/"display-checked.json"


def schedule(plan):
    rounds = plan["pace_order"]
    compare([3,60,6],[len(rounds),plan["fps"],plan["settle_frames"]])
    blocks = defaultdict(list)
    for key,batch in clock(middle.plan(),middle=True):
        turn,engine,pace,n = key.split("-")
        if engine=="advanced": blocks[turn,pace].extend(batch)
    for i,paces in enumerate(rounds,1):
        compare(sorted(MODES),sorted(paces))
        for pace in paces:
            turn = "round"+str(i)
            jobs = blocks[turn,pace]
            fixtures = {j["id"]:j["position"] for j in jobs}
            compare([48,48],[len(jobs),len(fixtures)])
            for t in jobs:
                compare([dict.fromkeys(SIDES,False),7000,-1,pace,1,dict.fromkeys(SIDES,"advanced")],
                        [t[k] for k in ("book","ms","work","pace","length","players")])
            skip = dict.fromkeys(fixtures,list(SIDES))
            opts = dict(order=list(fixtures),turns={},skip=skip,faults={},images=[],
                        balanced=skip if pace=="balanced" else {},
                        seeds={q["id"]:q["context"]["seed"] for q in jobs})
            yield turn+"-"+pace,fixtures,opts


def observer(folder,package,plan):
    scripts(folder,package,"crowded")
    path = folder/"launch.gd"
    marker = "\t\tbox.model.primary_action_committed.connect(committed)"
    path.write_text(replace(path.read_text(),marker,
        "\t\tfor tick in "+str(plan["settle_frames"])+": await process_frame\n"+marker))
    return {p.name:sha(p.read_text().replace(str(folder),"<folder>").replace(str(package),"<package>"))
            for p in sorted(folder.glob("*.gd"))}


def render(godot,package,plan,folder,boards,opts):
    folder.mkdir()
    code = observer(folder,package,plan)
    save(folder/"cases.json",boards)
    save(folder/"options.json",opts)
    before = monotonic()
    args = [godot,"--path",Path.cwd(),"--max-fps",str(plan["fps"]),"--audio-driver","Dummy",
            "--log-file",folder/"game.log","--script",folder/"launch.gd","--",folder]
    run = subprocess.run(args,capture_output=True,text=True,timeout=120+32*len(boards))
    elapsed = int((monotonic()-before)*1e6)
    (folder/"console.txt").write_text(run.stdout+run.stderr)
    require(run.returncode==0,(run.stdout+run.stderr)[-450:])
    data = game(folder,True)
    compare(len(boards),len(data["results"]))
    save(folder/"seal.json",dict(results=sha(data),elapsed=elapsed,code=code))


def batch(folder,package,plan,boards,opts):
    compare([boards,opts],[read(folder/"cases.json"),read(folder/"options.json")])
    record = read(folder/"seal.json")
    data = game(folder,True)
    require("DUPRE ADVANCED READY "+package.name in (folder/"console.txt").read_text(),"Wrong package")
    with TemporaryDirectory() as tmp:
        code = observer(Path(tmp),package,plan)
    for name,sig in code.items():
        actual = (folder/name).read_text().replace(str(folder),"<folder>").replace(str(package),"<package>")
        compare(sig,sha(actual))
    compare([code,sha(data),len(boards)],[record["code"],record["results"],len(data["results"])])
    require(record["elapsed"]>=sum(r["commit_us"] for r in data["results"]),"Invalid process time")
    return data,dict(record,entry=digest(folder/"entry_status.png"),positions=sha(boards),options=sha(opts))


def summarize(rows,reference):
    """Match decisions individually, preserving the actual worker score and every prompt choice."""
    compare([288,288],[len(rows),len(reference)])
    by_mode = {}
    for pace in MODES:
        samples = {k:r for k,r in rows.items() if r["pace"]==pace}
        compare(144,len(samples))
        paired = {k:r for k,r in reference.items() if r["pace"]==pace and r["player"]=="advanced"}
        compare(set(samples),set(paired))
        cases = defaultdict(list)
        for k,r in samples.items():
            ref = paired[k]
            compare(r["cycle"]+"-"+pace+"/"+r["case"]+"/0",k)
            compare([ref["case"],ref["side"],False,0],[r["case"],r["side"],ref["book"],ref["visits"]])
            compare(r["proof"]=="none",r["ordinary"])
            cases[r["case"]].append(r)
        compare(48,len(cases))
        for found in cases.values(): compare({"round1","round2","round3"},{r["cycle"] for r in found})
        values = list(samples.values())
        by_mode[pace] = dict(floors=reliable(cases),times=time_stats(t["us"] for t in values),
            returns=time_stats(t["return_us"] for t in values),
            prompts=dict(Counter(k for t in values for k in t["answers"])),
            proofs=dict(Counter(t["proof"] for t in values)),stops=dict(Counter(t["stop"] for t in values)),
            partial=sum(t["status"]=="partial_comparison" for t in values),
            late=sum(t["us"]>7000000 for t in values),unsafe=sum(not t["safe"] for t in values),
            missed=sum(t["missed"] for t in values),
            frames=sum(t["frames"]["frames"] for t in values),
            long_frames=sum(t["frames"]["over_50ms"] for t in values),
            stalls=sum(t["frames"]["over_100ms"] for t in values),
            maximum_gap=max(t["frames"]["max_us"] for t in values),
            changes=[k for k,r in samples.items() if r["action"]!=paired[k]["action"]],
            depths=dict(Counter(str(r["depth"]-paired[k]["depth"]) for k,r in samples.items()
                                if r["ordinary"] and paired[k]["ordinary"])))
    return by_mode


def verify(godot,book,table,build,package,folder,dest,prior):
    manifest = attest(godot,book,table,build,package)
    dest.mkdir(exist_ok=True)
    plan = read(PLAN)
    reference = read(prior)
    compare(["middles",package.name],[reference["series"],reference["arena"]["versions"]["advanced"]])
    series,all_moves,queries,frames = {},[],{},{}
    for label,boards,opts in schedule(plan):
        data,seal = batch(folder/label,package,plan,boards,opts)
        info = steps(label,data,boards,opts,package,manifest,all_moves,queries)
        frames.update({label+"/"+k:v["frames"] for k,v in info["rows"].items()})
        series[label] = dict(seal=seal,idle=info["idle"],resolution=data["resolution"],
                             frames=info["frames"],settlement=info["settlement"])
    compare(read(folder/"complete.json"),dict(release=package.name,plan=digest(PLAN),method=digest(Path(__file__)),
                                             groups={k:g["seal"] for k,g in series.items()}))
    compare([288,288],[len(all_moves),len(queries)])
    for i in range(0,len(all_moves),48):
        with TemporaryDirectory(dir=dest) as tmp:
            actual_moves(godot,Path(tmp)/"moves",all_moves[i:i+48])
    rows,items = {},{}
    for tag,r in queries.items():
        info = r["info"]
        turn,pace = tag.split("/")[0].split("-")
        compare([False,[],pace,False],[info["book_enabled"],info["tried"],info["pace"],r["fallback"]])
        t = dict(r,actual=info["player"],reason=info["fallback"],details=info)
        q = request(t,manifest["tested"]["caps"],new_memory())
        items[tag] = r["source"],t,q
        f = t["forecast"]
        immediate = f["iterations"] and f["iterations"][0]["score"]>=999999
        rows[tag] = dict(case=r["id"],side=r["action"]["color"],pace=pace,cycle=turn,frames=frames[tag],
                         answers=[a["kind"] for a in r["choices"]],
                         us=r["commit_us"],return_us=r["return_us"],work=info["work"],status=f["status"],
                         stop=f["stop"],depth=info["depth"],proof=f["verification"],action=sha(r["played"]),
                         missed=bool(immediate and r["settled"]["battle"]["result"]!=r["action"]["color"]),
                         ordinary=f["verification"]=="none")
    trace,facts,_ = audit(godot,build,table,dest,items)
    compare(set(rows),set(facts))
    for tag,row in rows.items(): row.update(safe=facts[tag]["safe"],hp=facts[tag]["hp"])
    controls = aliases(reference["rows"])
    summary = summarize(rows,controls)
    result = dict(release=package.name,method=digest(Path(__file__)),plan=digest(PLAN),
                  boards=digest(middle.ARCHIVE),reference=digest(prior),groups=series,
                  trace=trace,rows=rows,summary=summary,safety=sha(facts))
    save(dest/ARCHIVE.name,result)
    print(summary,flush=True)


def aliases(reference):
    links = {}
    for k,r in reference.items():
        if r["player"]!="advanced": continue
        tag = k.split("-",1)[0]+"-"+r["pace"]+"/"+r["case"]+"/0"
        require(tag not in links,"Duplicate headless sample")
        links[tag] = r
    compare(288,len(links))
    return links


def play(godot,package,out):
    validate(package,godot)
    out.mkdir(exist_ok=True)
    plan = read(PLAN)
    groups = {}
    for label,boards,opts in schedule(plan):
        path = out/label
        if not path.exists():
            print("Running",label,flush=True)
            render(godot,package,plan,path,boards,opts)
        data,groups[label] = batch(path,package,plan,boards,opts)
        print("Verified",label,len(data["results"]),data["resolution"],flush=True)
    validate(package,godot)
    save(out/"complete.json",dict(release=package.name,plan=digest(PLAN),
                                  method=digest(Path(__file__)),groups=groups))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("godot","book","table","build","package","out")
    for k in names: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--review",type=Path)
    parser.add_argument("--prior",type=Path)
    args = parser.parse_args()
    paths = [getattr(args,key).resolve() for key in names]
    require(bool(args.review)==bool(args.prior),"Provide a fresh review and the headless comparison together")
    if args.review:
        verify(*paths,args.review.resolve(),args.prior.resolve())
    else:
        attest(*paths[:-1])
        play(paths[0],paths[4],paths[-1])

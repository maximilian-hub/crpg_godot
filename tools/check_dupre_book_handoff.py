"""Replay long opening turns at the same ceiling with two handoff margins."""
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_play import note, review, safety, summary
from check_dupre_book_preparation import REPORT as PREP, SCRIPT, jobs, stage
from check_dupre_native import compare
from dupre_book_play import STEPS, args_of, arguments, launch, tasks
from dupre_deeper import apply
from dupre_repertoire import ROOT
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_worker import run
from run_dupre_wraith_targets import integers
from time_dupre_book_games import CLOCK, play
from time_dupre_root_order import stamp
from time_dupre_transfer import seal

PLAN = ROOT/"latency.json"
PATCH = ROOT/"handoff.patch"
STALL = ROOT/"stall.gd.in"
ARCHIVE = ROOT/"latency-results.json"
ARMS = ("control","buffered")


def engine_version(folder,meta):
    for pace in meta:
        path = folder/pace/"ordered"
        apply(path,PATCH)
        meta[pace]["controller"] = stamp(path)
        meta[pace]["ticket"] = digest(path/"ticket.gd")
    save(folder/"builds.json",meta)
    return meta


def driver(folder):
    # Same decisions and stamps as the opening matches, with the recovered
    # session and RNG of that player in the original match.
    script = STEPS.read_text().replace("<player>",str(folder/"observer.gd"))
    restore = SCRIPT.read_text().split("func restore_order(",1)[1].split("func _turn(",1)[0]
    line = "\t\tside.set_random_seed(int(item.context.seed))"
    compare(1,script.count(line))
    return script.replace(line,"\trestore(cpu.brain,item.before)\n\tif not restore_order(cpu,item): return {}")+"\n\nfunc restore_order("+restore


def sequences(pieces,study):
    for i,order in enumerate(study["trials"]):
        for j,n in enumerate(order):
            t = pieces[n]
            for name in ARMS[::1 if (i+j)%2==0 else -1]:
                yield name,dict(t,id=f"test{i}.{n}",depth=7),n


def gather(godot,base,package,book,direct,source,out):
    engine,_,version = players(book)
    header,series = play(book,direct,source)
    compare(sha(header),read(CLOCK)["seal"])
    compare(read(PREP)["games"],sha(header))
    study = read(PLAN)
    selected = series[study["source"]]
    candidates,_ = jobs([],{"match":selected})
    pieces = dict(enumerate(candidates,1))
    trials = {}
    info = {}
    if godot: out.mkdir()
    for name in ARMS:
        folder = out/name
        if godot:
            cfg = stage(godot,base,package,engine,folder,True)
            compare(read(PREP)["staged"]["new"],cfg)
            if name=="buffered": engine_version(folder,cfg)
            (folder/"recover.gd").write_text(driver(folder/"maximum"))
        cfg = read(folder/"builds.json")
        for pace in cfg:
            compare(cfg[pace]["controller"],stamp(folder/pace/"ordered"))
            compare(cfg[pace]["driver"],stamp(folder/pace))
        compare(driver(folder/"maximum"),(folder/"recover.gd").read_text())
        info[name] = cfg
    for name,job,n in sequences(pieces,study):
        folder = out/name/"maximum"
        code = out/name/"recover.gd"
        k = job["id"]
        if godot:
            print(name,k,flush=True)
            run(godot,folder,folder,k,str(code),[job])
        compare([job],read(folder/k/"in.json"))
        record, = integers(read(folder/k/"out.json"))
        t, = record["turns"]
        trials[name+"/"+k] = (n,t)
    probes = {}
    for name in ARMS:
        checks = [dict(t,kind=k,buffered=name=="buffered")
                  for k in ("ready","seed","cancel")
                  for t in tasks({k:series["balanced-classic-on"]["start"]},info[name]["maximum"])]
        folder = out/name
        if godot: launch(godot,folder,"maximum","slow",STALL,checks)
        compare(checks,read(folder/"maximum/slow/in.json"))
        probes[name] = integers(read(folder/"maximum/slow/out.json"))
        compare([True,False,False],[t["accepted"] for t in probes[name]])
        compare("worker" if name=="buffered" else "emergency",probes[name][0]["actual"])
    mark = dict(player=version,stage=info,source=sha(header),plan=digest(PLAN),patch=digest(PATCH),
                late=digest(STALL),tool=digest(Path(__file__)),samples=sha(trials),controls=sha(probes))
    seal(out,"clocks",mark,bool(godot))
    return mark,selected,trials,probes


def assess(godot,base,package,book,direct,source,out,reviewed):
    mark,selected,results,probes = gather(None,base,package,book,direct,source,out)
    observed = {}
    items = {}
    for k,(n,t) in results.items():
        earlier = selected["turns"][n-1]
        compare([earlier["before"],earlier["random_before"]],[t["before"],t["random_before"]])
        before,now = note(earlier),note(t)
        compare([before["proposed"],before["family"]],[now["proposed"],now["family"]])
        compare(earlier["public"],t["public"])
        old,new = earlier["forecast"],t["forecast"]
        for a,b in zip(old["iterations"],new.get("iterations",[])):
            compare([a["score"],a["line"]],[b["score"],b["line"]])
        now.update(prior=before["move"],prior_depth=before["depth"],prior_us=before["us"],
                   sent=t["submit_us"],think=t["think_us"],last=t["commit_us"]-t["think_us"])
        observed[k] = now
        items[k] = selected["turns"][n-2]["settled"],t,0
    reviewed.mkdir()
    facts,safe = safety(godot,reviewed,items)
    for k,v in facts.items(): observed[k]["risks"] = v
    verified = review(godot,players(book)[0],reviewed,items)
    comparison = {}
    for name in ARMS:
        rows = [r for k,r in observed.items() if k.startswith(name+"/")]
        comparison[name] = dict(summary(rows),changed=sum(r["move"]!=r["prior"] for r in rows),
                                depths=[r["depth"] for r in rows],less=sum(r["depth"]<r["prior_depth"] for r in rows))
    data = dict(mark=mark,cases=observed,late=probes,comparison=comparison,safety=safe,verified=verified)
    save(reviewed/ARCHIVE.name,data)
    print(comparison)


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--verify",type=Path)
    args = parser.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    parameters = (godot,base,package,book,direct,args.source.resolve(),out)
    if args.verify: assess(*parameters,args.verify.resolve())
    else: print("Sealed",sha(gather(*parameters)[0]))

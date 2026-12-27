"""Run the isolated defensive review on the same public boards and clocks as 7o."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
import check_dupre_deflection as checks
import check_dupre_last_point as panel
from check_dupre_native import compare
import dupre_advanced_arena as arena
import dupre_advanced_live as live
from dupre_forcing import ROOT
from dupre_grants import name
from dupre_supplement import digest,read,require,sha
from run_dupre_wraith_targets import integers
from dupre_report_stamp import stamp

trial = checks.trial
PROOF_CLOCK = ROOT/"proof-clock.json"


def more_time(args,tmp):
    compare([7000,20],[read(PROOF_CLOCK)[k] for k in ("limit_ms","margin_ms")])
    out = args.out/"extra"
    out.mkdir(exist_ok=True)
    src = out/"src"
    def write(path):
        trial.sources(path)
        token = "            runner_up(e,v,end);"
        trial.ref.order.previous.modify(path/trial.SOURCE.name,[(token,
            """            if (e.limits.deadline!=Clock::time_point::max())
                end=e.limits.deadline-milliseconds(20);
"""+token)])
    if not src.exists(): write(src)
    reference = tmp/"reference"
    write(reference)
    compare(trial.native.files(reference),trial.native.files(src))
    lib = out/"worker"
    if not lib.exists(): trial.native.build(lib,src,drivers=(),godot=args.godot)
    trial.native.checked(lib,src)
    return lib/arena.LIB,dict(plan=digest(PROOF_CLOCK),compiler=digest(lib/"build.json"),
                              test=args.after_proof)


def stage(args,tmp):
    installed = arena.prepare(args.godot,args.book,args.table,args.build,args.package,tmp/"base")
    build = trial.build(args.godot,args.out)
    proof = args.out/"deflect-checked.json"
    if args.mode!="smoke":
        compare([digest(ROOT/proof.name),build],[digest(proof),read(proof)["build"]])
    copy = tmp/"experiment"
    copy.mkdir()
    shutil.copytree(args.package/"ordered",copy/"ordered")
    shutil.copyfile(args.package/arena.EXT,copy/arena.EXT)
    worker = copy/arena.LIB
    shutil.copyfile(args.out/"worker"/arena.LIB,worker)
    subprocess.run(["codesign","--force","--sign","-","-i","com.crpg.dupre.deflection",worker],check=True)
    challenger,control = copy,args.package
    extra = {}
    if args.after_proof:
        candidate,extra = more_time(args,tmp)
        control,challenger = copy,tmp/"extra"
        shutil.copytree(copy,challenger)
        dest = challenger/arena.LIB
        shutil.copyfile(candidate,dest)
        subprocess.run(["codesign","--force","--sign","-","-i","com.crpg.dupre.deflection.extra",dest],check=True)
        extra["library"] = digest(dest)
    for role,package in (("trial",challenger),("current",control)):
        folder = tmp/role
        folder.mkdir()
        compare(installed["driver"]["advanced"],arena.driver(folder,"advanced",{"advanced":package}))
    return dict(installation=installed,build=build,worker=digest(worker),extra=extra,selection=digest(panel.PLAN),
                method=digest(Path(__file__)),sample=digest(Path(panel.__file__)),plan=digest(trial.PLAN),
                checks=digest(Path(checks.__file__)),game=digest(Path(live.__file__)))


def execute(args,tmp):
    smoke = args.mode=="smoke"
    require(not (smoke and args.reset),"Use original smoke")
    dest = tmp/"pilot" if smoke else args.out/("reset" if args.reset else "original")
    cases,refs,counts = panel.collect(args.root,args.reset)
    orders = list(panel.schedule(cases,args.reset,smoke))
    if args.after_proof:
        require(not args.reset and not smoke,"Separate clock exercise")
        dest = args.out/("clock-"+args.after_proof)
        orders = [entry for entry in orders if entry[2] in panel.QUARTERLY]
        compare(12,len(orders))
    print("Sample",counts,len(orders),"searches",flush=True)
    header = dict(stage(args,tmp),refs=refs,boards=sha(cases),counts=counts,order=sha(orders),reset=args.reset)
    for role in panel.ARMS:
        path = dest/role
        path.mkdir(parents=True,exist_ok=True)
        stamp(path/"arena.json",dict(header,role=role),args.mode!="grade")
        stamp(tmp/role/"arena.json",dict(header,role=role),True)
    results,ordinary,altered,extra = {},{},{},{}
    for role,cycle,key,q in orders:
        path = dest/role
        tag = q["id"]
        if args.mode!="grade" and not (path/tag).exists():
            arena.batch(tmp/role,tag,[q],godot=args.godot)
            (tmp/role/tag).rename(path/tag)
        receipt,(game,) = arena.batch(path,tag,[q])
        t, = game["turns"]
        idx = role+"/"+tag
        claim = panel.request(t,"current")
        row = panel.measure(t,receipt)
        entry = results.setdefault(tag,dict(key=key,cycle=cycle,part=cases[key]["part"]))
        entry[role] = row
        f = dict(t["forecast"])
        if "deflection" in f:
            require((role=="trial" or args.after_proof) and claim and t["actual"]=="worker","Unexpected review")
            info = row["review"] = checks.inspect(f)
            v = f.pop("deflection")
            info["us"] = v.pop("us")
            require(0<=info["us"]<=t["commit_us"],"Invalid review timer")
            require(name(t["selected"])==info["after"],"Selected action mismatch")
            if v["against"]["latest"]: extra[idx] = (v,claim,row)
            if v["changed"]:
                altered[idx] = q["position"],dict(t,forecast=f),claim,v
                print("Changed",idx,info,flush=True)
                continue
        ordinary[idx] = q["position"],dict(t,forecast=f),claim
    if args.mode=="play": return
    trace = {}
    for i,n in enumerate(range(0,len(ordinary),56)):
        path = tmp/f"audit{i}"
        path.mkdir()
        audit,_,_ = live.audit(args.godot,args.build,args.table,path,
                               {k:ordinary[k] for k in list(ordinary)[n:n+56]})
        trace[str(i)] = audit
    cache = tmp/"separate"
    cache.mkdir()
    exe = args.build/"engine/checks"
    for idx,(v,claim,row) in extra.items():
        b = claim["position"]
        row["proofs"] = checks.evidence(args.godot,tmp,b,v)
        if not v["changed"]: continue
        p,t,q,recorded = altered[idx]
        compare((q,recorded),(claim,v))
        r = integers(answer(exe,digest(exe),q,cache))
        compare(v["ordinary"],{k:r[k] for k in ("line","value")})
        live.delivered(p,t,q,dict(r,**v["candidate"]))
        simulated = integers(answer(args.out/"checks/checks",digest(args.out/"checks/checks"),q,cache))
        del simulated["deflection"]["us"]
        compare(v,simulated["deflection"])
        row["scores"] = checks.rank(exe,cache,b,r["depth"],v)
        changed = v["candidate"]
        job = dict(id="new",position=b,moves=changed["line"][:1],cost=50)
        with TemporaryDirectory(dir=tmp) as a:
            start, = checks.game.advance(args.godot,Path(a)/"first",[job])
            live.compare_start(p,t,start)
            _,row["line"] = checks.game.play_lines(args.godot,Path(a)/"line",
                    {"new":(b,dict(score=changed["value"],line=changed["line"]))},set())
        if idx.endswith(panel.QUARTERLY[0]):
            path = ROOT/"defenders-checked.json"
            if args.mode=="grade" or path.is_file():
                held = read(path)["outcomes"][row["move"]]
                compare([row["position"],"survives"],[held["position"],held["result"]])
                row["horizon"] = digest(path)
    totals = {}
    for pair in results.values():
        c = totals.setdefault("repeat" if pair["cycle"] else pair["part"],Counter())
        c["pairs"] += 1
        x,y = [pair[k] for k in panel.ARMS]
        if x["action"]==y["action"]: compare(x["position"],y["position"])
        c["different"] += int(x["action"]!=y["action"])
        v = y.get("review",{})
        for k in panel.ARMS:
            r = pair[k]
            c[k+"_us"] += r["us"]
            c[k+"_late"] += int(r["us"]>7000000)
            c[k+"_emergency"] += int(r["emergency"])
            if args.after_proof:
                detail = r.get("review",{})
                c[k+"_changed"] += int(detail.get("changed",False))
                c[k+"_caught"] += int(bool(detail.get("latest")))
                c[k+"_interrupted"] += int(detail.get("incomplete",False))
        c["eligible"] += int(bool(v))
        c["attempted"] += int(bool(v.get("attack")))
        c["caught"] += int(bool(v.get("latest")))
        c["extra_us"] += v.get("us",0)
        c["changed"] += int(v.get("changed",False))
        c["interrupted"] += int(v.get("incomplete",False))
        if pair["key"] in panel.QUARTERLY:
            print(pair["key"],[(r["move"],r["depth"],r["us"]) for r in (x,y)],v,flush=True)
    summary = {k:dict(c) for k,c in totals.items()}
    print(summary,flush=True)
    record = dict(header,results=results,summary=summary,search=trace)
    if args.mode=="grade": stamp(dest/"deflect-clock.json",dict(record,check=sha(record)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("play","grade","smoke"))
    cli.add_argument("--after-proof",choices=("shared","serial"))
    cli.add_argument("--reset",action="store_true")
    for k in ("godot","root","out","book","build","table","package"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.root) as tmp:
        execute(args,Path(tmp))

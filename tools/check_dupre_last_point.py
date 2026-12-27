"""Can an earlier forecast stop be costing a last defense on Maximum?"""
import argparse
from collections import Counter
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_resistance import layout
from check_dupre_native import compare
import dupre_advanced_arena as arena
import dupre_advanced_live as live
from dupre_forcing import ROOT,clean
from dupre_grants import name,primary
from dupre_proofs import goal
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,require,sha
import review_dupre_advanced_defenses as defense
from dupre_report_stamp import stamp

PLAN = ROOT/"last-point.json"
ARMS = ("current","trial")
QUARTERLY = ("quiet-quarterly_initiative-white.64","quiet-quarterly_initiative-black.75")


def danger(b):
    king, = [p for p in b["pieces"] if p["color"]==b["current_turn"] and p["type"].endswith("_king")]
    return king["current_hp"]==1 and king["max_hp"]>1


def additional(f,config):
    """Compute the test the worker would make under each work target."""
    if f.get("stop")!="target": return False
    steps = f["iterations"]
    # The tie check runs only after the worker chooses to stop. Keep
    # earlier work spent on win and defense verification in the estimate.
    used = f["resolutions"]-f.get("variation",{}).get("work",0)
    before,earlier = [it["resolutions"] for it in reversed(steps[-3:-1])]
    require(config["pace_from"]<=len(steps)<config["cap"] and
            0<earlier<=before<=steps[-1]["resolutions"]<=used,"Bad stop")
    estimate = (used*before+earlier-1)//earlier
    old,new = config["current"],config["trial"]
    compare(used if used>=old else estimate,f["estimated_work"])
    require(used>=old or estimate>old,"Previous stop was unnecessary")
    return used<new and estimate<=new


def collect(root,reset):
    spec = read(PLAN)
    compare([1500000,3000000,9,7,3,1000000],[spec[k] for k in ("current","trial","cap","pace_from","horizon","limit")])
    cases,refs,counts = {},{},{}
    base = root/"fresh" if reset else root
    for part in ("regular","games","mirrors")+(("quiet",) if not reset else ()):
        folder = base/("play-"+part)
        grade = arena.ROOT/(("reset-" if reset else "")+part+"-checked.json")
        log = read(folder/"complete.json")
        evidence = read(grade)
        compare([evidence["inputs"],digest(grade)],[sha(log),digest(base/("grade-"+part)/(part+"-checked.json"))])
        refs[part] = digest(grade)
        c = Counter()
        for tag,receipt in log["marks"].items():
            mark,(game,) = arena.batch(folder,tag,read(folder/tag/"in.json"))
            turns = game["turns"]
            compare([receipt,evidence["results"]["games"][tag]["signal"]],[mark,sha([t["played"] for t in turns])])
            for t in turns:
                if t["engine"]!="advanced" or t["details"]["pace"]!="maximum": continue
                c["all"] += 1
                b = clean(t["public"])
                if not danger(b): continue
                c["last"] += 1
                f = t["forecast"]
                c["stopped"] += int(f.get("stop")=="target")
                if not additional(f,spec): continue
                key = t["id"]
                require(key not in cases,"Duplicate source")
                compare([spec["current"],spec["pace_from"],spec["cap"]],
                        [t["details"][k] for k in ("target","pace_from","depth_cap")])
                c["eligible"] += 1
                cases[key] = dict(position=b,part=part,game=tag,board=sha(b),history=bool(t["details"]["tried"]),
                                  advice=bool(t["details"]["book"].get("proposed")),us=t["commit_us"],
                                  actual=name(t["selected"]),expected=f["estimated_work"],depth=f["depth"])
        counts[part] = dict(c)
    if not reset:
        compare([52,True],[len(cases),all(k in cases for k in QUARTERLY)])
    return cases,refs,counts


def schedule(cases,reset,smoke):
    spec = read(PLAN)
    main = sorted(cases)
    rounds = [main] if reset else [main,list(reversed(QUARTERLY)),list(QUARTERLY)]
    if smoke: rounds = [list(QUARTERLY)]
    for cycle,keys in enumerate(rounds):
        for key in keys:
            i = main.index(key)
            case = cases[key]
            b = case["position"]
            require(danger(b) and case["board"]==sha(b),"Invalid activation")
            q = arena.task(str(cycle)+"."+key,b,"advanced","maximum",spec["seed"])
            for arm in ARMS[::1 if (i+cycle)%2==0 else -1]: yield arm,cycle,key,q


def stage(args,scratch):
    meta = arena.prepare(args.godot,args.book,args.table,args.build,args.package,scratch/"base")
    copy = scratch/"experiment"
    copy.mkdir()
    shutil.copytree(args.package/"ordered",copy/"ordered")
    for k in (arena.LIB,arena.EXT):
        shutil.copyfile(args.package/k,copy/k)
        compare(digest(args.package/k),digest(copy/k))
    ticket = copy/"ordered/ticket.gd"
    spec = read(PLAN)
    text = "const TARGET_WORK := "
    ticket.write_text(substitute(ticket.read_text(),text+str(spec["current"]),text+str(spec["trial"])))
    changed = scratch/"trial"
    changed.mkdir()
    compare(meta["driver"]["advanced"],arena.driver(changed,"advanced",{"advanced":copy}))
    return dict(installation=meta,changed=digest(ticket),method=digest(Path(__file__)),
                plan=digest(PLAN),replay=digest(Path(live.__file__)),defenses=digest(Path(defense.__file__)))


def execute(args,scratch):
    smoke = args.mode=="smoke"
    require(not (args.reset and smoke),"Use the original sample for the pilot")
    dest = scratch/"pilot" if smoke else args.root/"last-point"/("reset" if args.reset else "original")
    cases,refs,counts = collect(args.root,args.reset)
    orders = list(schedule(cases,args.reset,smoke))
    print("Sample",counts,len(orders),"searches",flush=True)
    header = dict(stage(args,scratch),refs=refs,sample=sha(cases),counts=counts,order=sha(orders),reset=args.reset)
    for role,name in zip(ARMS,("base","trial")):
        folder = dest/role
        folder.mkdir(parents=True,exist_ok=True)
        stamp(folder/"arena.json",dict(header,role=role),args.mode!="grade")
        if args.mode!="grade":
            # arena.prepare owns the original scratch folder's metadata.
            # Keep each job bound to its own role and exact pairing.
            local = scratch/role
            if role=="current":
                local.mkdir()
                shutil.copyfile(scratch/name/"advanced.gd",local/"advanced.gd")
            stamp(local/"arena.json",dict(header,role=role),True)
    pending,results,records = {},{},{}
    for role,cycle,key,q in orders:
        path = dest/role
        tag = q["id"]
        if args.mode!="grade" and not (path/tag).exists():
            arena.batch(scratch/role,tag,[q],godot=args.godot)
            (scratch/role/tag).rename(path/tag)
        receipt,(game,) = arena.batch(path,tag,[q])
        t, = game["turns"]
        idx = role+"/"+tag
        pending[idx] = q["position"],t,request(t,role)
        results.setdefault(tag,dict(key=key,cycle=cycle))[role] = measure(t,receipt)
        records[idx] = t["settled"]
    if args.mode=="play": return
    grade(args,scratch,dest,cases,header,pending,results,records)


def request(t,role):
    spec = read(PLAN)
    who = t["details"]
    compare(["maximum",9,7,spec[role],False,[],1],
            [who["pace"],who["depth_cap"],who["pace_from"],who["target"],who["book_enabled"],who["tried"],t["calls"]])
    if t["actual"]=="emergency":
        compare(["deadline",{}],[t["reason"],t["forecast"]])
        return None
    compare("worker",t["actual"])
    q = dict(live.question(t,spec[role],9),pace_from=7,id="")
    require("opening" not in q,"Opening in a fresh no-book test")
    q["id"] = sha(q)
    return q


def measure(t,receipt):
    f = t["forecast"]
    return dict(move=name(t["selected"]),position=sha(clean(t["settled"])),action=sha(t["played"]),
                us=t["commit_us"],ended=max([t["commit_us"]]+t["answers_us"]),depth=f.get("depth",0),
                status=f.get("status",""),stop=f.get("stop",""),forecast=f.get("estimated_work",0),
                work=f.get("resolutions",0),score=f.get("value"),proof=f.get("verification",""),
                emergency=t["actual"]!="worker",batch=sha(receipt))


def verdicts(results,records,config):
    jobs = {}
    for tag,pair in results.items():
        before,after = [pair[k] for k in ARMS]
        pair["changed"] = before["action"]!=after["action"]
        if not pair["changed"]:
            compare(before["position"],after["position"])
            continue
        for role in ARMS:
            b = clean(records[role+"/"+tag])
            compare(pair[role]["position"],sha(b))
            # A capture can preserve the original player's turn.
            opponent = "black" if pair["side"]=="white" else "white"
            require(pair["side"] in arena.SIDES,"Invalid actor")
            if b["battle"]["over"]:
                pair[role]["threat"] = "won" if b["battle"]["result"]==opponent else "survives"
                continue
            job = goal(b,opponent,True,config["horizon"],limit=config["limit"])
            k = sha(job)
            compare(job,jobs.setdefault(k,job))
            pair[role]["challenge"] = k
    return jobs


def totals(results,verified):
    groups = {}
    for item in results.values():
        x,y = [item[k] for k in ARMS]
        c = groups.setdefault("repeat" if item["cycle"] else item["part"],Counter())
        c["pairs"] += 1
        c["changed"] += int(item["changed"])
        c["deeper"] += int(y["depth"]>x["depth"])
        c["shallower"] += int(y["depth"]<x["depth"])
        for role in ARMS:
            r = item[role]
            c[role+"_us"] += r["us"]
            c[role+"_late"] += int(r["us"]>7000000)
            c[role+"_fallback"] += int(r["emergency"])
            c[role+"_partial"] += int(r["status"]=="partial_comparison")
            c[role+"_clock"] += int(r["stop"]=="clock")
            if item["changed"] and "challenge" in r:
                r["threat"] = verified[r["challenge"]]["status"]
        if item["changed"]:
            c["risk_"+x["threat"]+"_"+y["threat"]] += 1
    return {k:dict(c) for k,c in groups.items()}


def grade(args,scratch,dest,cases,header,pending,results,records):
    spec = read(PLAN)
    trace = {}
    for i,tag in enumerate(range(0,len(pending),60)):
        folder = scratch/f"grade-{i}"
        folder.mkdir()
        tasks = {k:pending[k] for k in list(pending)[tag:tag+60]}
        checks,_,_ = live.audit(args.godot,args.build,args.table,folder,tasks)
        trace[str(i)] = dict(checks,order=sha(list(tasks)))
    for pair in results.values():
        case = cases[pair["key"]]
        pair.update(part=case["part"],side=case["position"]["current_turn"])
    jobs = verdicts(results,records,spec)
    verification = layout(args.finder,args.resist)["version"]
    replies,work = defense.resolve(args.godot,args.resist,scratch,jobs)
    summary = totals(results,replies)
    print(summary,flush=True)
    for v in results.values():
        if v["key"] in QUARTERLY:
            print(v["key"],[(v[k]["move"],v[k]["depth"],v[k]["us"]) for k in ARMS],flush=True)
    short = {k:{j:x for j,x in c.items() if j!="position"} for k,c in cases.items()}
    r = dict(header,locations=short,results=results,summary=summary,search=trace,verified=replies,
             solver=verification,proof_work=work,probes=sha(jobs))
    if args.mode=="grade": stamp(dest/"last-point-checked.json",dict(r,check=sha(r)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("smoke","play","grade"))
    cli.add_argument("--reset",action="store_true")
    for k in ("godot","root","book","table","build","package","finder","resist"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.root) as tmp:
        execute(args,Path(tmp))

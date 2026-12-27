"""Verify a single spare-time attack budget on real decisions without altering Advanced."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_tactical_trial as build
import check_dupre_guided_grants as grant
import check_dupre_ordered_forecast as ordered
from check_dupre_native import compare
import dupre_advanced_arena as arena
from dupre_forcing import ROOT,clean
from dupre_grants import name,primary,OPTIONS
from dupre_proofs import JUDGE,goal,verified
from dupre_supplement import digest,read,require,sha
from time_dupre_advanced_regular import stamp

EXTRA = {"games":{"balanced-cannon-cannon-black":[94,96],"balanced-necromancer-necromancer-white":[113]},
         "mirrors":{"mirror-60424-black":[77,83]}}
PARTS = ("quiet","regular","games","mirrors")


def sources(root,reset):
    """No forecast, recorded move, response or score goes to the live player."""
    cases,refs = {},{}
    for short in PARTS:
        if short=="quiet" and reset: continue
        part = ("reset-" if reset else "")+short
        review = ROOT/("guided-"+part+".json")
        entries = read(review)["events"]
        refs[part] = digest(review)
        chosen = {k:e for k,e in entries.items() if e["group"]=="forecast" or "excluded" in e}
        if short in EXTRA and not reset:
            proof = ROOT/(short+"-checked.json")
            refs[short+"-attacks"] = digest(proof)
            for key,e in read(proof)["events"].items():
                if e["index"] in EXTRA[short].get(e["tag"],[]):
                    require(key not in chosen,"Repeated control")
                    chosen[key] = dict(group="attack",board=e["board"],first=e["played"])
        path = root/"fresh" if reset else root
        play = path/("play-"+short)
        full = read(play/"complete.json")
        grade = arena.ROOT/(part+"-checked.json")
        compare([sha(full),digest(grade)],[read(grade)["inputs"],read(review)["study"]])
        archive = {}
        for key,e in chosen.items():
            game,ref = key.split("/")
            if game not in archive:
                mark,(data,) = arena.batch(play,game,read(play/game/"in.json"))
                compare(full["marks"][game],mark)
                archive[game] = {t["id"]:t for t in data["turns"]}
            row = archive[game][ref]
            b = clean(row["public"])
            compare([e["board"],e["first"]],[sha(b),name(row["selected"])])
            cases[part+"."+ref] = dict(position=b,first=e["first"],group=e["group"],player=row["engine"])
    if not reset:
        compare([41,30,5],[len(cases),sum(v["group"]=="forecast" for v in cases.values()),
                           sum(v["group"]=="attack" for v in cases.values())])
    return cases,refs


def schedule(cases):
    jobs = []
    names = sorted(cases)
    for cycle in (0,1):
        for i,key in enumerate(names):
            pace = ("balanced","maximum")[(i+cycle)%2]
            jobs.append(arena.task(key+"/"+pace,cases[key]["position"],"advanced",pace,71837))
    compare(2*len(cases),len({j["id"] for j in jobs}))
    return jobs


def startup(godot,out,folder):
    version = build.stage(godot,out,folder/"trial")
    return dict(version,arena=arena.driver(folder,"advanced",{"advanced":folder/"trial"}),
                runner=digest(Path(arena.__file__)),script=digest(Path(__file__)),judge=digest(JUDGE))


def validate(q,t):
    b = q["position"]
    compare([b,"advanced",1,False],[clean(t["public"]),t["engine"],t["calls"],t["details"]["book_enabled"]])
    f = t["forecast"]
    selected = t["selected"]
    row = dict(move=name(selected),us=t["commit_us"],settled=max([t["commit_us"]]+t["answers_us"]),
               pace=q["pace"],actor=t["actual"],reason=t["reason"],receipt=sha(t),board=sha(b),
               status=f.get("status",""),stop=f.get("stop",""),verified=f.get("verification",""),
               normal=f.get("depth",0),source="ordinary",winner=t["played"]["winner"])
    if "extension_win" not in f:
        require(row["stop"] not in ("extended_win","continue_win"),"Missing verification")
        return row,None
    info = f["extension_win"]
    p = info["ordinary"]
    cmd, = f["line"]
    compare(["worker","completed","extended_win","extended_win",0,[],primary(selected),name(selected)],
            [row["actor"],row["status"],row["stop"],row["verified"],row["normal"],f["iterations"],
             primary(cmd),name(cmd)])
    tokens = info["tokens"]
    cost = sum(max(1,-n) for n in tokens)
    require(0<cost<=info["audit"]<=63488 and 0<info["search"]<=63488,"Incorrect budget")
    require(0<info["latest"]<=info["depth"]<=11 and p["depth"]>=5,"Missing horizon or original comparison")
    compare([p["work"]+info["search"]+info["audit"],1000000-info["latest"]],[f["resolutions"],f["value"]])
    if p["confirmed"]:
        compare([len(p["line"]),p["value"],cmd],[info["depth"],1000000-info["depth"],p["line"][0]])
    if "grant" in cmd or "promotion" in cmd:
        k = "grant" if "grant" in cmd else "promotion"
        choices = OPTIONS if k=="grant" else grant.previous.OPTIONS
        prompt = "movement_type_grant" if k=="grant" else k
        compare([1+choices.index(cmd[k]),dict(kind=prompt,owner=b["current_turn"],option=cmd[k])],
                [tokens[1],t["played"]["choices"][0]])
    evidence = dict(board=b,depth=info["depth"],tokens=tokens)
    row.update(source="confirmed" if p["confirmed"] else "discovered",normal=p["depth"],
               ordinary=name(p["line"][0]),value=p["value"],base=sha(p),changed=p["line"][0]!=cmd,
               submitted=primary(cmd)==primary(selected),extra=info["search"],audit=info["audit"],
               proof=sha(evidence),latest=info["latest"],grants=info["granted"],promoted=info["promoted"],
               placed=info["placed"])
    return row,evidence


def evaluate(godot,path,questions,rows):
    checks = {}
    ids = list(questions)
    for i in range(0,len(ids),8):
        group = ids[i:i+8]
        tests = {}
        proposals = {}
        for key in group:
            item = questions[key]
            compare(key,sha(item))
            b = item["board"]
            tests[key] = goal(b,b["current_turn"],True,item["depth"],limit=63488)
            proposals[key] = dict(status="candidate",tokens=item["tokens"],
                                  work=sum(max(1,-j) for j in item["tokens"]))
        with TemporaryDirectory(dir=path) as tmp:
            solved = verified(godot,Path(tmp)/"proofs",tests,proposals)
        for key,x in solved.items():
            s = x["summary"]
            compare(s["actions"]+s["prompts"],proposals[key]["work"])
            checks[key] = dict(actions=s["actions"],prompts=s["prompts"],leaves=s["leaves"],
                               latest=s["latest"],first=sha(primary(s["roots"][0]["action"])),receipt=sha(x))
        print("Replayed",len(checks),"of",len(ids),flush=True)
    for r in rows.values():
        if "proof" in r:
            g = checks[r["proof"]]
            compare([r["latest"],r["command"]],[g["latest"],g["first"]])
    return checks


def totals(cases,rows):
    groups = {}
    for key,r in rows.items():
        case = cases[key.split("/")[0]]
        c = groups.setdefault(case["group"]+"/"+r["pace"],Counter())
        c["decisions"] += 1
        c["late"] += int(r["us"]>7000000)
        c["fallback"] += int(r["actor"]!="worker")
        c[r["source"]] += 1
        c["changed"] += int(r.get("changed",False))
        c["historical"] += int(r["move"]==case["first"])
    return {k:dict(c) for k,c in groups.items()}


def experiment(godot,root,out,mode,reset):
    cases,refs = sources(root,reset)
    if mode=="smoke":
        cases = {k:v for k,v in cases.items() if k.endswith(("necromancer.quiet.white.48",
                "balanced-cannon-cannon-black.93","quiet-quarterly_initiative-white.71"))}
        compare(3,len(cases))
    jobs = schedule(cases)
    series = "reset" if reset else "original"
    with TemporaryDirectory(dir=out) as tmp:
        t = Path(tmp)
        meta = dict(startup(godot,out,t),label=series,inputs=sha(jobs),studies=refs)
        stamp(t/"arena.json",meta,True)
        target = t if mode=="smoke" else out/("play-"+series)
        if mode=="play": target.mkdir(exist_ok=True)
        stamp(target/"arena.json",meta,mode=="play")
        results,proofs,marks = {},{},{}
        for i in range(0,len(jobs),4):
            tag = f"block-{i:03}"
            group = jobs[i:i+4]
            if mode!="grade" and not (target/tag).exists():
                arena.batch(t,tag,group,godot=godot)
                if target!=t: (t/tag).rename(target/tag)
            marks[tag],played = arena.batch(target,tag,group)
            for q,r in zip(group,played):
                turn, = r["turns"]
                row,x = validate(q,turn)
                if x:
                    compare(x,proofs.setdefault(row["proof"],x))
                    row["command"] = sha(primary(turn["selected"]))
                results[q["id"]] = row
        summary = totals(cases,results)
        print(summary,flush=True)
        if mode=="play": return
        verified_all = evaluate(godot,t,proofs,results)
        doc = dict(meta,marks=marks,summary=summary,results=results,proofs=verified_all)
        if mode=="grade": stamp(out/f"trial-{series}.json",dict(doc,check=sha(doc)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("verify","smoke","play","grade"))
    for k in ("godot","root","out"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--reset",action="store_true")
    cli.add_argument("--prior",type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    if args.mode=="verify":
        require(args.prior is not None,"Use the verified comparison")
        meta = build.build(args.godot,args.out)
        control = build.previous.previous.build(args.godot,args.prior)
        for name in PARTS:
            if args.reset and name=="quiet": continue
            part = ("reset-" if args.reset else "")+name
            ordered.review(args.godot,args.root,args.out,args.prior,part,meta,control,trial="tactical")
    else:
        experiment(args.godot,args.root,args.out,args.mode,args.reset)

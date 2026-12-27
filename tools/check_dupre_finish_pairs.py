"""Play one automatically selected missed opportunity or longer control per game and side."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import check_dupre_conversions as matches
from check_dupre_native import compare
from dupre_forcing import ROOT,clean
from dupre_grants import name
from dupre_report_stamp import stamp
from dupre_supplement import digest,read,require,sha
import time_dupre_early_attack as experiment

arena = matches.arena
PLAN = ROOT/"finish-pairs.json"


def select(events,control):
    """Prioritize the first miss even if the side had earlier, shorter wins."""
    choices = {}
    for key,e in events.items():
        if e["observed"]=="censored": continue
        require(e["observed"] in ("won","live","other"),"Unknown finish")
        group = "control" if e["observed"]=="won" else "missed"
        if group=="control" and e["steps"]<=control: continue
        order = (group=="control",e["index"],key,group)
        slot = e["series"],e["tag"],e["side"]
        if slot not in choices or order<choices[slot]: choices[slot] = order
    seen,selected,duplicates = {},{},{}
    for _,_,key,group in sorted(choices.values()):
        e = events[key]
        board = e["board"]
        if board in seen:
            duplicates[key] = seen[board]
            continue
        selected[key] = dict(e,group=group)
        seen[board] = key
    return selected,duplicates


def sources(root,reset,control):
    archive,refs,events = set(),{},{}
    panels = experiment.trial.PARTS
    for old in panels:
        path = ROOT/(old+"-checked.json")
        archive.update(read(path)["proofs"])
        refs[path.name] = digest(path)
    base = root/"fresh" if reset else root
    for part in panels:
        if part=="quiet" and reset: continue
        label = ("reset-" if reset else "")+part
        report = ROOT/(label+"-checked.json")
        refs[report.name] = digest(report)
        v = read(report)
        compare([part,reset,digest(report),digest(arena.ROOT/report.name)],
                [v["series"],v["reset"],digest(root/"forcing"/report.name),v["source"]])
        for k,e in v["events"].items():
            compare(e["steps"],v["proofs"][e["board"]]["latest"])
            events[part+"/"+k] = dict(e,series=part)
    selected,duplicates = select(events,control)
    cases,info = {},{}
    for token,e in selected.items():
        part,tag = e["series"],e["tag"]
        source = base/("play-"+part)
        mark,(game,) = arena.batch(source,tag,read(source/tag/"in.json"))
        records = read(source/"complete.json")
        label = ("reset-" if reset else "")+part
        grade = read(arena.ROOT/(label+"-checked.json"))
        compare([sha(records),records["marks"][tag]],[grade["inputs"],mark])
        t = game["turns"][e["index"]-1]
        p = clean(t["public"])
        compare([token,e["board"],e["player"],e["played"],e["side"]],
                [part+"/"+tag+"/"+t["id"],sha(p),t["engine"],name(t["selected"]),p["current_turn"]])
        key = part+"."+tag+"."+str(e["index"])
        require(key not in cases and 0<e["steps"]<=11,"Invalid fork")
        cases[key] = dict(position=p,max=11)
        info[key] = dict(source=token,case=e["board"],group=e["group"],player=e["player"],
                         goal=e["steps"],played=e["played"],old_board=e["board"] in archive)
    return cases,dict(questions=info,duplicates=duplicates,refs=refs)


def pairs(info,results):
    """Report both the deadline of the original proof and the fixed cap."""
    groups = {}
    for key,v in info.items():
        a,b = [results[who+"/"+key+".maximum"] for who in matches.ARMS]
        for r,arm in zip((a,b),matches.ARMS):
            compare([arm,key,11,"maximum"],[r["arm"],r["fork"],r["bound"],r["pace"]])
        compare(a["actor"],b["actor"])
        group = groups.setdefault(v["group"],Counter())
        group["pairs"] += 1
        group["seen"] += int(v["old_board"])
        group["changed"] += int(a["first"]!=b["first"])
        for mark,cut in (("target",v["goal"]),("cap",11)):
            left,right = (r["outcome"]=="won" and r["actions"]<=cut for r in (a,b))
            group[mark+"_installed"] += int(left)
            group[mark+"_trial"] += int(right)
            group[mark+"_gains"] += int(right and not left)
            group[mark+"_losses"] += int(left and not right)
        if b.get("claims"):
            first = b["claims"][0]
            group["immediate_proof"] += int(first["at"]==1)
            group["later_proof"] += int(first["at"]>1)
            group[b["finding"]] += 1
            if first["at"]==1:
                require(first["due"]<=11 and b["finding"]=="converted","Unfulfilled opening proof")
        for r in (a,b):
            for side in ("actor_times","defense_times"):
                c = r[side]
                group[r["arm"]+"_late"] += c["late"]
                group[r["arm"]+"_emergency"] += c["emergency"]
    compare(2*len(info),len(results))
    return groups


def graded(args,tmp,stage,games,header):
    observed,bases,normalized = {},{},{}
    cfg = header["baseline"]["profile"]
    for tag,(arm,key,q,turns) in games.items():
        clean_turns = []
        for i,(p,t,request) in enumerate(matches.inputs(q,turns,cfg["caps"],bool(cfg["memory"]))):
            uid = tag+"/"+str(i)
            f = t["forecast"]
            if "early" in f or f.get("stop")=="extended_win":
                compare(["trial","advanced"],[arm,t["engine"]])
                row,proposal = experiment.measure(dict(q,position=clean(p)),t,"early")
                if "early" in row: observed[uid] = row["early"]
                if proposal: bases[uid] = request,f["extension_win"]["ordinary"]
            clean_turns.append(dict(t,forecast={k:v for k,v in f.items() if k!="early"}))
        normalized[tag] = arm,key,q,clean_turns
    comparisons = experiment.check_bases(args,tmp/"forecast",bases)
    matches.grade(args,tmp,stage,normalized,dict(header,early=observed,replay=comparisons),False)
    checked = read(stage/"conversion-checked.json")
    compare(checked.pop("check"),sha(checked))
    summary = pairs(header["questions"],checked["results"])
    record = dict(checked,pairs=summary)
    stamp(stage/"finish-pairs.json",dict(record,check=sha(record)),True)
    print(summary,flush=True)


def exercise(args,tmp):
    plan = read(PLAN)
    compare([78371,"maximum",11,7000,3],[plan[k] for k in ("seed","pace","cap","ms","control_after")])
    cases,source = sources(args.root,args.reset,plan["control_after"])
    queue = [v for v in matches.orders(cases,plan["seed"]) if v[2]["pace"]==plan["pace"]]
    compare(2*len(cases),len(queue))
    print("Forks",len(cases),Counter(x["group"] for x in source["questions"].values()),flush=True)
    if args.mode=="select": return
    stage = args.lab/("finish-reset" if args.reset else "finish-original")
    baseline = arena.prepare(args.godot,args.book,args.table,args.build,args.package,tmp/"base")
    origin = args.root/"play-games"
    enemy,ctrl = arena.duel(args.godot,args.book,arena.control(),origin)
    compare(read(origin/"arena.json")["paired"],ctrl)
    challenger = experiment.early.stage(args.godot,args.lab,tmp/"trial-worker")
    header = dict(source,reset=args.reset,baseline=baseline,trial=challenger,opponent=ctrl,plan=digest(PLAN),
                  script=digest(Path(__file__)),timing=digest(Path(experiment.__file__)),
                  verifier=digest(Path(matches.__file__)),replay=digest(Path(matches.live.__file__)),
                  grader=digest(Path(matches.trial.__file__)),orders=sha(queue))
    for arm,player in zip(matches.ARMS,(args.package,tmp/"trial-worker")):
        path = stage/arm
        if args.mode=="play": path.mkdir(parents=True,exist_ok=True)
        active = tmp/arm
        active.mkdir()
        engine = arena.driver(active,"duel",dict(advanced=player,openings=enemy))
        spec = dict(header,driver=engine,arm=arm)
        stamp(active/"arena.json",spec,True)
        stamp(path/"arena.json",spec,args.mode=="play")
    games,marks = {},{}
    for arm,key,q in queue:
        active,path = tmp/arm,stage/arm
        tag = q["id"]
        uid = arm+"/"+tag
        if args.mode=="play" and not (path/tag).exists():
            arena.batch(active,tag,[q],godot=args.godot)
            (active/tag).rename(path/tag)
        marks[uid],(data,) = arena.batch(path,tag,[q])
        games[uid] = arm,key,q,data["turns"]
    compare(len(games),len(queue))
    if args.mode=="grade": graded(args,tmp,stage,games,dict(header,marks=marks))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("select","play","grade"))
    for k in ("godot","root","build","table","book","package","lab"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--reset",action="store_true")
    args = cli.parse_args()
    with TemporaryDirectory(dir=args.root) as scratch:
        exercise(args,Path(scratch))

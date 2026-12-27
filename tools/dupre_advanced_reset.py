"""Repeat desktop matches from verified sandbox resets. Preserve the historical preset schedules."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import layout
import check_dupre_advanced_regular as incumbent
from check_dupre_advanced_trials import inputs
from check_dupre_native import compare
import dupre_advanced_arena as arena
import dupre_advanced_live as live
from dupre_advanced_package import validate
import dupre_advanced_scores as scores
from dupre_match_safety import risks
import dupre_sandbox_starts as scenes
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_defenses as defense
import time_dupre_advanced as trials
import time_dupre_advanced_regular as regular

SERIES = ("opening","roster","regular","games","mirrors")
GAMES = ("regular","games","mirrors")


def schedule(original,series,starts):
    """Change just the board in each earlier task. Compare every other request field."""
    earlier = original/("play-"+series)
    log = read(earlier/"complete.json")
    selected = [k for k in log["marks"] if series!="regular" or k.split(".")[1]=="start"]
    ordered = {}
    for tag in selected:
        previous = read(earlier/tag/"in.json")
        compare(log["marks"][tag]["jobs"],sha(previous))
        fresh = []
        for job in previous:
            p = job["position"]
            by_color = {v["color"]:v["type"].removesuffix("_king") for v in p["pieces"]
                        if v["type"].endswith("_king")}
            if p["current_turn"]=="white":
                action = "start"
            else:
                require(series=="opening","Unexpected Black start")
                action = job["id"].split(".")[2]
            board = starts[".".join((by_color["white"],by_color["black"],action))]
            compare(board,scenes.entered(p,board))
            fresh.append(dict(job,position=board))
        ordered[tag] = fresh
    expected = dict(opening=256,roster=128,regular=16,games=32,mirrors=16)[series]
    compare(expected,sum(map(len,ordered.values())))
    return ordered,digest(earlier/"complete.json")


def setup(args,series,folder):
    if series!="regular":
        return arena.prepare(args.godot,args.book,args.table,args.build,args.package,folder,mixed=series in GAMES)
    folder.mkdir(exist_ok=True)
    package = validate(args.package,args.godot)
    spec = dict(release=args.package.name,rules=package["rules"],version=package["tested"],godot=package["godot"],
                regular=sha({p.as_posix():digest(p) for p in sorted(Path("scripts/ai").rglob("*.gd"))}),
                observer=regular.script(folder,args.package),runner=digest(Path(regular.__file__)))
    regular.stamp(folder/"arena.json",spec,True)
    return spec


def pilot(schedule):
    """First two batches only. Test delivery, loading and review outside measured play."""
    return {k:[dict(q,length=min(2,q["length"])) for q in schedule[k]] for k in list(schedule)[:2]}


def sealed(args,series,*,visit=None):
    play = args.mode=="play"
    out = args.out/("play-"+series)
    trials_cfg = setup(args,series,out)
    setup_old = read(args.original/("play-"+series)/"arena.json")
    if series=="regular":
        for k,v in trials_cfg.items(): compare(v,setup_old[k])
    else:
        compare(setup_old,trials_cfg)
    jobs,prior = schedule(args.original,series,scenes.load(args.out))
    if args.pilot: jobs = pilot(jobs)
    fixture = dict(phase="3d.3n.5d",series=series,pilot=args.pilot,source=prior,starts=digest(scenes.REPORT),
                   arena=sha(trials_cfg),tasks=sha(jobs),order=list(jobs),script=digest(Path(__file__)))
    regular.stamp(out/"schedule.json",fixture,play or args.mode=="setup")
    if args.mode=="setup":
        print(series,len(jobs),sum(map(len,jobs.values())),sha(jobs))
        return
    marks = {}
    for tag,tests in jobs.items():
        marks[tag],records = arena.batch(out,tag,tests,godot=args.godot if play else None)
        if visit: visit(tag,tests,records,trials_cfg)
    compare(trials_cfg,setup(args,series,out))
    record = dict(schedule=fixture,marks=marks)
    regular.stamp(out/"complete.json",record,play)
    print(series,len(marks),"batches",sha(record),flush=True)
    return trials_cfg,record


def first_reply(p):
    """Expected difference for a matched opening move from either side."""
    expected = deepcopy(p)
    king, = [v for v in expected["pieces"] if v["color"]=="white" and v["type"].endswith("_king")]
    if p["current_turn"]=="black":
        # White just played. Only the saved preset is still pending.
        compare(True,king[scenes.FLAG])
        king[scenes.FLAG] = False
    else:
        # After Black replies both flags have cleared. The reset board has
        # already paid White's first tick, including on a one-move probe.
        compare(["white",False],[p["current_turn"],king[scenes.FLAG]])
        king["current_cooldown"] = max(0,king["current_cooldown"]-1)
    return expected


def comparison(old,new):
    """Locate the first actual difference. A disagreement may involve either player's response."""
    n = next((i for i,(a,b) in enumerate(zip(old,new)) if a["played"]!=b["played"]),None)
    def brief(t):
        return dict(player=t["engine"],action=t["played"],us=t["commit_us"],
                    depth=t.get("forecast",{}).get("depth"),stop=t.get("forecast",{}).get("stop"))
    report = dict(was=len(old),now=len(new),first=None,old_result=old[-1]["settled"]["battle"]["result"],
                  result=new[-1]["settled"]["battle"]["result"])
    if n is None:
        compare(len(old),len(new))
        a,b = old[-1]["settled"],new[-1]["settled"]
        compare(first_reply(a) if len(old)==1 else a,b)
    else:
        report.update(first=n+1,earlier=brief(old[n]),current=brief(new[n]))
    return report


def regular_inputs(job,turns,caps):
    memory = live.new_memory()
    seen = set()
    p = job["position"]
    for t in turns:
        side = p["current_turn"]
        if side not in seen:
            compare(["not_started","",0],[t["before"][k] for k in ("exit_reason","family","book_moves_played")])
            seen.add(side)
        q = live.request(t,caps,memory) if t["engine"]=="advanced" else 0
        yield p,t,q
        p = t["settled"]
    compare(set(arena.SIDES),seen)


def results(series,rows,matches):
    if series=="opening": return scores.openings(rows)
    if series=="roster": return scores.roster(rows,matches)
    if series=="games": return scores.games(rows,matches)
    if series=="mirrors": return scores.mirrors(rows,matches)
    compare("regular",series)
    pairs = {}
    for king in read(regular.PLAN)["quiet"]:
        a,b = (matches[king+".start."+side] for side in arena.SIDES)
        compare([a["initial"],a["seed"]],[b["initial"],b["seed"]])
        for side,g in zip(arena.SIDES,(a,b)):
            compare(["advanced",["advanced","regular"]],[g["players"][side],sorted(g["players"].values())])
            compare(g["result"],g["players"].get(g["winner"],g["winner"]))
            if g["winner"]=="unfinished": compare(120,g["length"])
        pairs[king] = dict(white=a["result"],black=b["result"])
    compare(len(matches),2*len(pairs))
    # Ask for the shared clocks without combining these games with the quiet panel.
    report = incumbent.summary(matches,rows,pilot=True)
    report["panels"] = {"start":dict(pairs=pairs,clock=report["clock"],results=report["count"],
                                       cycles=sum(g["cycle"] for g in matches.values()))}
    return report


def review(args,series):
    dest = args.out/("grade-"+series)
    dest.mkdir(exist_ok=True)
    earlier = args.original/("play-"+series)
    known = read(earlier/"complete.json")
    checks,rows,matches,alerts,changes = [],{},{},{},{}
    pending = {k:{} for k in ("regular",*arena.VERSIONS)}

    def flush(who):
        items = pending[who]
        if not items: return
        print("Checking",who,len(items),flush=True)
        if who=="regular":
            with TemporaryDirectory(dir=dest) as tmp:
                facts,trace = risks(args.godot,Path(tmp),items)
        else:
            prior = who=="openings"
            trace,facts,_ = live.audit(args.godot,args.book if prior else args.build,args.table,dest,
                                       items,control=prior,arena=True)
        checks.append(dict(player=who,keys=sha(list(items)),check=trace))
        for key,(p,t,_) in items.items():
            row = rows[key]
            risk = facts.get(key,{})
            if risk:
                compare(risk["winner"],t["settled"]["battle"]["result"])
                row.update(risk)
            else:
                require(t["reason"]!="","Missing safety review")
                row.update(safe=False)
            if not row["safe"] or row["missed"] or not row["timely"]:
                alerts[key] = dict(board=sha(p),action=t["played"],result=risk,clock=t["commit_us"])
        items.clear()

    def observe(tag,jobs,records,cfg):
        profile = cfg["version" if series=="regular" else "profile"]
        before,originals = arena.batch(earlier,tag,read(earlier/tag/"in.json"))
        compare(known["marks"][tag],before)
        first = True
        for job,current,old in zip(jobs,records,originals):
            turns = current["turns"]
            key = tag+"/"+job["id"]
            if not args.pilot or series=="opening": changes[key] = comparison(old["turns"],turns)
            if series=="roster" and not args.pilot: matches[tag] = scores.early_game(job,turns)
            if series in GAMES:
                matches[tag] = dict(scores.game(job,turns),initial=sha(job["position"]),seed=job["context"]["seed"],
                                start_hash=sha(job["position"]),advice=job["book"],moves=[sha(t["played"]) for t in turns])
            offers = (regular_inputs(job,turns,profile["caps"]) if series=="regular" else
                      inputs(job,turns,profile["caps"],bool(profile["memory"])))
            for p,t,q in offers:
                k = tag+"/"+t["id"]
                require(k not in rows,"Duplicate turn")
                who = t["engine"]
                row = incumbent.regular(job,t) if who=="regular" else scores.move(job,t,first)
                row.update(think=t["think_us"],answer_times=[a-t["commit_us"] for a in t["answers_us"]])
                rows[k] = row
                first = False
                pending[who][k] = p,t,q
                if len(pending[who])>=160: flush(who)

    cfg,log = sealed(args,series,visit=observe)
    for who in pending: flush(who)
    compare(len(rows),sum(sum(v["lengths"]) for v in log["marks"].values()))
    study = {} if args.pilot else results(series,rows,matches)
    native = [item["check"] for item in checks if item["player"]!="regular"]
    choices = Counter(x["kind"] for t in rows.values() for x in t["choices"])
    overview = dict(positions=len(rows),commands=len(rows)+sum(choices.values()),choices=choices,
                    lines=sum(v["claims"]["lines"]["n"] for v in native),
                    replayed=sum(v["claims"]["lines"]["commands"] for v in native),
                    differences=sum(len(v["different_answers"]) for v in native),
                    alarms=len(alerts),changed=sum(v["first"] is not None for v in changes.values()),
                    gaps=[k for k,v in log["marks"].items() if abs(v["gap_us"])>15_000_000])
    result = dict(series=series,arena=cfg,inputs=sha(log),pilot=args.pilot,overview=overview,verified=sha(rows),
                  changes=changes,challenges=alerts,results=study,checks=checks,script=digest(Path(__file__)),
                  variations=scores.variations(rows.values()))
    save(dest/"rows.json",rows)
    save(dest/(series+"-checked.json"),result)
    print(series,overview,flush=True)


def defenses(args,series):
    dest = args.out/("grade-"+series)
    version = layout(args.finder,args.resist)["version"]
    source,tests,alerts,ends = defense.requests(args.out/("play-"+series),dest,series,track_games=series in GAMES)
    outcomes,trace = defense.resolve(args.godot,args.resist,dest,tests)
    danger,previous = defense.evaluate(alerts,ends,outcomes)
    report = dict(referee=version,source=source,driver=digest(Path(defense.__file__)),
                  limit=defense.LIMIT,window=defense.WINDOW,proofs=outcomes,replay=trace,alerts=alerts,
                  endings=ends,warnings=danger,earlier=previous)
    save(dest/(series+"-defenses.json"),report)
    print(series,danger,previous,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("setup","play","review","defenses"))
    cli.add_argument("--pilot",action="store_true")
    cli.add_argument("--series",choices=SERIES,nargs="+",default=list(SERIES))
    for field in ("godot","book","table","build","package","original","out","finder","resist"):
        cli.add_argument("--"+field,required=True,type=Path)
    args = cli.parse_args()
    for field,value in vars(args).items():
        if isinstance(value,Path): setattr(args,field,value.resolve())
    require(args.out!=args.original,"Keep the original matches intact")
    compare(list(SERIES),read(scenes.PLAN)["repeat"])
    for series in args.series:
        if args.mode=="review": review(args,series)
        elif args.mode=="defenses":
            require(not args.pilot,"Do not grade the rehearsals as complete games")
            defenses(args,series)
        else: sealed(args,series)

"""Compare the two frozen desktop previews on the eight quiet regular-player fixtures."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_resistance import layout
from check_dupre_advanced_trials import inputs
from check_dupre_native import compare
from dupre_advanced_arena import ROOT, SIDES, VERSIONS, batch, prepare, task
from dupre_advanced_live import audit
import dupre_advanced_scores as scores
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_defenses as defense
from review_dupre_advanced_preferences import review_changes
import time_dupre_advanced_regular as regular

PLAN = ROOT/"quiet.json"


def schedule(starts):
    plan = read(PLAN)
    kings = read(regular.PAIRS)["mirrors"]
    for tag,original in regular.schedule(starts):
        king,mode,side = tag.split(".")
        if mode!="quiet": continue
        ident = "quiet-"+king+"-"+side
        teams = {s:("advanced" if side==s else "openings") for s in SIDES}
        job = task(ident,starts[king+".quiet"],teams,"maximum",plan["first_seed"]+2*kings.index(king),
                   book=False,length=plan["limit"])
        compare(dict(original,id=ident,players=teams),job)
        compare("advanced",original["players"][side])
        yield ident,job


def paired(games):
    """Keep both assignments. A change in a prompt counts as a different line."""
    report = {}
    for king in read(regular.PAIRS)["mirrors"]:
        a,b = (games["quiet-"+king+"-"+s] for s in SIDES)
        compare([a["initial"],a["seed"]],[b["initial"],b["seed"]])
        for s,g in zip(SIDES,(a,b)):
            compare(["advanced","maximum",len(g["moves"]),sorted(VERSIONS)],
                    [g["players"][s],g["pace"],g["length"],sorted(g["players"].values())])
            if g["winner"]=="unfinished": compare(read(PLAN)["limit"],g["length"])
            compare(g["players"].get(g["winner"],g["winner"]),g["result"])
        first = next((i for i,(x,y) in enumerate(zip(a["moves"],b["moves"]),1) if x!=y),None)
        if not first:
            for k in ("length","signal","winner"): compare(a[k],b[k])
        compare(first is None or first>16,a["first16"]==b["first16"])
        report[king] = dict(white=a["result"],black=b["result"],first_difference=first)
    compare(len(report)*2,len(games))
    return report


def series(godot,book,table,build,package,direct,root,*,play=False):
    played = root/"play-quiet"
    out = root/"grade-quiet"
    if not play:
        require((played/"complete.json").is_file(),"Finish the games first")
        out.mkdir(exist_ok=True)
    signature = prepare(godot,book,table,build,package,played,mixed=True)
    cfg = signature["profile"]
    starts,origins = regular.prepare(godot,direct)
    other = read(root/"play-regular"/"arena.json")
    compare([other["inputs"],other["release"],other["rules"],other["version"],False],
            [origins,package.name,signature["rules"],cfg,other["pilot"]])
    jobs = dict(schedule(starts))
    compare(16,len(jobs))
    identity = dict(arena=sha(signature),origins=origins,plan=digest(PLAN),schedule=sha(jobs),
                    order=list(jobs),script=digest(Path(__file__)))
    regular.stamp(played/"schedule.json",identity,play)
    groups = {k:{} for k in VERSIONS}
    marks,games,rows,alerts,checks = {},{},{},{},[]

    def flush(who):
        items = groups[who]
        if not items: return
        print("Checking",who,len(items),flush=True)
        old = who=="openings"
        receipt,facts,_ = audit(godot,book if old else build,table,out,items,control=old,arena=True)
        checks.append(dict(receipt,player=who,observed=sha(list(items))))
        for k,(p,t,_) in items.items():
            row = rows[k]
            risk = facts.get(k,{})
            if risk:
                compare(t["settled"]["battle"]["result"],risk["winner"])
                row.update(risk)
            else:
                require(t["reason"]!="","Missing risk assessment")
                row.update(safe=False)
            if not row["safe"] or row["missed"] or not row["timely"]:
                alerts[k] = dict(board=sha(p),action=t["played"],reason=t["reason"],result=risk,clock=t["commit_us"])
        items.clear()

    for key,job in jobs.items():
        marks[key],(record,) = batch(played,key,[job],godot=godot if play else None)
        if play: continue
        turns = record["turns"]
        compare(set(VERSIONS),{t["engine"] for t in turns})
        games[key] = dict(scores.game(job,turns),initial=sha(job["position"]),seed=job["context"]["seed"],
                          moves=[sha(t["played"]) for t in turns])
        for i,(p,t,q) in enumerate(inputs(job,turns,cfg["caps"],bool(cfg["memory"]))):
            label = key+"/"+t["id"]
            require(label not in rows,"Repeated decision")
            rows[label] = scores.move(job,t,i==0)
            require(not rows[label]["hit"] and not (q and "opening" in q),"Unexpected opening advice")
            who = t["engine"]
            groups[who][label] = p,t,q
            if len(groups[who])>=180: flush(who)
    compare(signature,prepare(godot,book,table,build,package,played,mixed=True))
    log = dict(schedule=identity,marks=marks)
    regular.stamp(played/"complete.json",log,play)
    if play:
        print("Finished",len(marks),sha(log))
        return
    for who in groups: flush(who)
    compare(sum(sum(m["lengths"]) for m in marks.values()),len(rows))
    pairs = paired(games)
    results = scores.duel_stats(rows,games,dict(maximum=16))
    results.update(pairs=pairs,trajectories=sum(1+int(p["first_difference"] is not None) for p in pairs.values()))
    prompts = Counter(a["kind"] for t in rows.values() for a in t["choices"])
    overview = dict(positions=len(rows),commands=len(rows)+sum(prompts.values()),choices=prompts,alarms=len(alerts),
                    lines=sum(c["claims"]["lines"]["n"] for c in checks),
                    replayed=sum(c["claims"]["lines"]["commands"] for c in checks),
                    differences=sum(len(c["different_answers"]) for c in checks),
                    gaps=[k for k,v in marks.items() if abs(v["gap_us"])>15_000_000])
    report = dict(series="quiet",arena=signature,inputs=sha(log),verified=sha(rows),checks=checks,
                  overview=overview,results=results,challenges=alerts,variations=scores.variations(rows.values()),
                  plan=digest(PLAN),script=digest(Path(__file__)))
    save(out/"rows.json",rows)
    save(out/"quiet-checked.json",report)
    print(overview,results["summary"]["maximum"]["results"])


def dangers(godot,finder,resist,root):
    ref = layout(finder,resist)
    out = root/"grade-quiet"
    source,tests,alerts,ends = defense.requests(root/"play-quiet",out,"quiet",track_games=True)
    results,trace = defense.resolve(godot,resist,out,tests)
    danger,earlier = defense.evaluate(alerts,ends,results)
    save(out/"quiet-defenses.json",dict(referee=ref["version"],source=source,driver=digest(Path(defense.__file__)),
         window=defense.WINDOW,limit=defense.LIMIT,proofs=results,replay=trace,alerts=alerts,
         endings=ends,warnings=danger,earlier=earlier))
    print(danger,earlier)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("play","review","defenses","preferences"))
    for k in ("godot","book","table","build","package","direct","root","finder","resist"):
        cli.add_argument("--"+k,type=Path,required=True)
    a = cli.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,Path): setattr(a,k,v.resolve())
    if a.mode=="preferences":
        review_changes(a.godot,a.book,a.build,a.root,a.root/"preferences-Q",["quiet"])
    elif a.mode=="defenses":
        dangers(a.godot,a.finder,a.resist,a.root)
    else:
        series(a.godot,a.book,a.table,a.build,a.package,a.direct,a.root,play=a.mode=="play")

"""Verify matched games against ordinary Dupré and account for each completed command."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import layout
from check_dupre_native import compare
import dupre_advanced_live as live
from dupre_advanced_scores import game,move,time_stats
from dupre_grants import name
from dupre_match_safety import risks
from dupre_supplement import digest,read,require,save,sha
import review_dupre_advanced_defenses as danger
from time_dupre_advanced_regular import ARCHIVE,PLAN,SIDES,STARTS,arguments,sealed


def regular(job,t):
    info = t["details"]
    compare("regular",t["engine"])
    require(not info["book_hit"] or info["book_enabled"],"Advice on quiet board")
    return dict(case=job["id"],side=t["played"]["color"],action=sha(t["played"]),choices=t["played"]["choices"],
                move=name(t["selected"]),player=t["engine"],pace=job["pace"],hit=info["book_hit"],depth=None,
                work=info["work"],proof="",fallback=info["fallback"],invalid=info["invalid"],status=info["status"],
                backend=info["backend"],us=t["commit_us"],timely=t["commit_us"]<=7000000,missed=False)


def clock(rows):
    # An incumbent strategic fallback and a worker emergency are different events.
    return dict(times=time_stats(t["us"] for t in rows),think=time_stats(t["think"] for t in rows),
                choices=time_stats(x for t in rows for x in t["answer_times"]),
                support=Counter(t["status"] for t in rows),hits=sum(t["hit"] for t in rows),
                depth=Counter(str(t["depth"]) for t in rows if t.get("ordinary")),
                verified=Counter(t["proof"] for t in rows if t["proof"] not in ("","none")),
                fallback=sum(t.get("fallback",False) for t in rows),
                invalid=sum(t.get("invalid",0) for t in rows),emergency=sum(bool(t.get("error")) for t in rows),
                danger=sum(not t["safe"] for t in rows))


def summary(games,rows,pilot):
    schedule = read(PLAN)
    by_panel = {}
    if not pilot:
        for label in STARTS:
            pairs = {}
            for king in schedule["quiet"]:
                prefix = king+"."+label+"."
                results = []
                first,second = (games[prefix+side] for side in SIDES)
                compare([first["initial"],first["seed"]],[second["initial"],second["seed"]])
                for side,g in zip(SIDES,(first,second)):
                    opponent = next(s for s in SIDES if side!=s)
                    compare(["advanced","regular"],[g["players"][side],g["players"][opponent]])
                    if g["winner"]=="unfinished": compare(schedule["limit"],g["length"])
                    compare(g["result"],g["players"].get(g["winner"],g["winner"]))
                    results.append(g["result"])
                pairs[king] = dict(zip(SIDES,results))
            selected = [k for k in games if k.split(".")[1]==label]
            compare(16,len(selected))
            results = dict(Counter(games[k]["result"] for k in selected))
            by_panel[label] = dict(pairs=pairs,results=results,cycles=sum(games[k]["cycle"] for k in selected),
                clock={v:clock([t for t in rows.values() if t["case"] in selected and t["player"]==v])
                       for v in ("advanced","regular")})
    compare(sum(g["length"] for g in games.values()),len(rows))
    return dict(games=games,panels=by_panel,clock={v:clock([t for t in rows.values() if t["player"]==v])
                for v in ("advanced","regular")},count=Counter(g["result"] for g in games.values()))


def grade(godot,package,direct,out,played,build,table,finder,resist,pilot):
    out.mkdir(exist_ok=True)
    setup = read(played/"arena.json")
    cfg = setup["version"]
    # Reuse cached output only under the exact measured standalone executable.
    compare(read(build/"expected.json")["source"],cfg["source"])
    compare(read(ARCHIVE.parent/"search.json")["header"]["binary"],digest(build/"engine/checks"))
    games,rows,checked,alerts = {},{},{},{}
    native,other = {},{}
    def flush():
        print("Checking",len(native),len(other),flush=True)
        signals = {}
        evidence = {}
        if native:
            trace,facts,_ = live.audit(godot,build,table,out,native,arena=True)
            signals.update(facts)
            evidence["native"] = trace
        if other:
            with TemporaryDirectory(dir=out) as tmp:
                facts,evidence["regular"] = risks(godot,Path(tmp),other)
            signals.update(facts)
        for pending in (native,other):
            for k,(p,t,_) in pending.items():
                fact = signals[k]
                row = rows[k]
                compare(t["settled"]["battle"]["result"],fact["winner"])
                row.update(fact)
                if row["missed"] or not row["safe"] or not row["timely"]:
                    alerts[k] = dict(board=sha(p),action=t["played"],result=fact,clock=t["commit_us"])
            pending.clear()
        checked[str(len(checked))] = evidence

    def observe(tag,job,turns):
        require(tag not in games,"Duplicate game")
        p = job["position"]
        g = game(job,turns)
        profile = {}
        memory = live.new_memory()
        for i,t in enumerate(turns):
            k = tag+"/"+t["id"]
            require(k not in rows,"Duplicate turn")
            side = p["current_turn"]
            compare([side,job["players"][side],tag+"."+str(i)],[t["played"]["color"],t["engine"],t["id"]])
            if side not in profile:
                compare(["not_started","",0],[t["before"][f] for f in ("exit_reason","family","book_moves_played")])
            profile[side] = t["engine"]
            if t["engine"]=="advanced":
                q = live.request(t,cfg["caps"],memory)
                require(q and not t["reason"],"Unexpected emergency in "+k)
                row = move(job,t,i==0)
                native[k] = p,t,q
            else:
                row = regular(job,t)
                other[k] = p,t,0
            row.update(think=t["think_us"],answer_times=[v-t["commit_us"] for v in t["answers_us"]])
            rows[k] = row
            p = t["settled"]
        if not pilot: compare(job["players"],profile)
        games[tag] = dict(g,initial=sha(job["position"]),seed=job["context"]["seed"],
                          moves=[name(t["selected"]) for t in turns])
        if len(native)+len(other)>=200: flush()

    identity,marks = sealed(godot,package,direct,played,pilot=pilot,observer=observe)
    compare(identity,setup)
    if native or other: flush()
    positions = len(rows)
    compare(positions,sum(sum(r["lengths"])for r in marks["marks"].values()))
    overview = dict(positions=positions,alarms=len(alerts),commands=positions+sum(len(t["choices"])for t in rows.values()),
                    prompts=Counter(a["kind"] for t in rows.values() for a in t["choices"]),
                    different=sum(len(t["native"]["different_answers"])for t in checked.values() if "native" in t),
                    gaps=[k for k,r in marks["marks"].items()if abs(r["gap_us"])>15000000])
    result = dict(series="regular",arena=identity,inputs=sha(marks),overview=overview,verified=sha(rows),
                challenges=alerts,results=summary(games,rows,pilot),checks=checked,script=digest(Path(__file__)))
    save(out/"rows.json",rows)
    save(out/ARCHIVE.name,result)
    print(overview,result["results"]["count"],flush=True)
    ref = layout(finder,resist)
    source,jobs,risks_now,ends = danger.requests(played,out,"regular",track_games=True)
    verdicts,counts = danger.resolve(godot,resist,out,jobs)
    warned,earlier = danger.evaluate(risks_now,ends,verdicts)
    record = dict(referee=ref["version"],source=source,driver=digest(Path(danger.__file__)),
                  window=danger.WINDOW,limit=danger.LIMIT,proofs=verdicts,replay=counts,alerts=risks_now,
                  endings=ends,warnings=warned,earlier=earlier)
    save(out/"regular-defenses.json",record)
    print(warned,earlier)


if __name__=="__main__":
    grade(**arguments(__doc__,review=True))

"""Match real grant prompts to their searched answer and grade against the outcome of every choice."""
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_grants import extra, name, replay as forecasts
from dupre_lab_play import inspect, replay
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from find_dupre_grants import ARCHIVE, OPTIONS, ROOT
from run_dupre_challenger import stable
from run_dupre_wraith_timed import record
from run_dupre_wraith_worker import route
from time_dupre_grants import BATCHES, PLAYERS, PROFILES, args_of, arguments, collect, panel
from time_dupre_pace import extra_request
from dupre_pace import TARGETS

PRIOR = ROOT.parent/"transfer/resistance-results.json"
REPORT = ROOT/"timed.json"


def submitted(r):
    """Recover the combined command from two distinct real model events."""
    s = stable(r)
    move = route(s)
    played = s["played"]
    require("grant" not in played,"Expected the primary event before its response")
    if "grant" in move:
        require("promotion" not in move and move["kind"]==1 and move["grant"] in OPTIONS,
                "Unknown answer")
        require(played["choices"],"Undelivered movement")
        grant = played["choices"][0]
        compare([played["color"],"movement_type_grant",move["grant"]],
                [grant[k] for k in ("owner","kind","option")])
        # Let the existing checker compare every other field of the
        # forecast and of the two events as one selected command.
        s = dict(s,played=dict(played,grant=grant["option"]))
    return s


def step(r):
    t = record(r)
    choices = r["played"]["choices"]
    times = r["answers_us"]
    compare(len(choices),len(times))
    require(times==sorted(times) and all(t["commit_us"]<=v for v in times),"Prompt order")
    move = t["move"]
    if choices and choices[0]["kind"]=="movement_type_grant":
        compare(t["actor"],choices[0]["owner"])
        move += "/"+choices[0]["option"]
    f = r["forecast"]
    ok = t["commit_us"]<=7_000_000 and t["player"]=="worker" and not t["reason"]
    return dict(move=move,actor=t["actor"],winner=t["winner"],depth=t["depth"],time=t["commit_us"],
                status=t["status"],stop=t["stop"],worker=t["player"],reason=t["reason"],timely=ok,
                prompt_us=times,choices=choices,work=t["work"],score=t["value"],public=t["public"],
                settled=t["settled"],verification=f.get("verification","none"),
                line=[name(m) for m in f.get("line",[])],skips=f.get("grant_skips",0))


def objective(k,item,p,move,proofs):
    if k.startswith("resist."):
        t = item["outcomes"][move]
        succeeds = not t["win"]
        compare(move in item["safe"],succeeds)
    else:
        t = proofs[k+"/"+move]
        succeeds = t["win"]
        compare(move==item["name"],succeeds)
    compare(t["board"],sha(dict(p,random_states=item["position"]["random_states"])))
    return succeeds


def assess(k,item,r,follow,proofs):
    t = step(r)
    allowed = objective(k,item,r["settled"],t["move"],proofs)
    attacking = not k.startswith("resist.")
    d = item["depth"]
    score = t["score"]
    complete = t["status"] in ("completed","last_completed") and score is not None
    if attacking: predicted = complete and score>=1_000_000-d
    else: predicted = complete and t["depth"]>=d and score>-1_000_000+d
    outcome = dict(primary=t,aim="win" if attacking else "survive",depth=d,proved=allowed,
                   passed=allowed and t["timely"],forecast=bool(predicted))
    if follow is not None:
        line = [t]+[step(q) for q in follow]
        require(len(line)<=d and (line[-1]["winner"] or len(line)==d),"Truncated game")
        winner = line[-1]["winner"]
        result = winner==t["actor"] if attacking else winner in ("","draw",t["actor"])
        outcome.update(fresh=line[1:],achieved=result and all(q["timely"] for q in line))
    return outcome


def stats(rows):
    steps = [t["primary"] for t in rows]
    times = [s["time"] for s in steps]
    return dict(n=len(rows),valid=sum(t["passed"] for t in rows),predictions=sum(t["forecast"] for t in rows),
                delivered=sum(s["timely"] for s in steps),answered=sum(bool(s["prompt_us"]) for s in steps),
                later=sum(bool(s["prompt_us"]) and s["prompt_us"][-1]>7_000_000 for s in steps),
                median_us=median(times),total_us=sum(times),worst_us=max(times),
                trials=sum("achieved" in t for t in rows),achieved=sum(t.get("achieved",False) for t in rows),
                credible=sum(t.get("achieved",False) and t["passed"] for t in rows))


def decisions(tests,results,lines):
    proofs = {**read(ARCHIVE)["proofs"],**read(PRIOR)["trees"]}
    rows,parts = {},{player:[] for player in PLAYERS}
    for (player,batch,mode),games in results.items():
        label = "/".join((player,batch,mode))
        data = rows[label] = {}
        for k,t in tests.items():
            game = games[k]
            original = t["position"]
            follow = lines[player][k] if batch==BATCHES[0] and mode=="maximum" else None
            data[k] = assess(k,t,game,follow,proofs)
            parts[player].append((original,game,TARGETS[mode]))
            p = game["settled"]
            for r in follow or []:
                parts[player].append((p,r,TARGETS[mode]))
                p = r["settled"]
    return rows,parts


def summarize(rows):
    measures = {}
    for player in PLAYERS:
        for mode in PROFILES:
            selected = [t for b in BATCHES for t in rows["/".join((player,b,mode))].values()]
            measures[player+"/"+mode] = {a:stats([r for r in selected if r["aim"]==a])
                                          for a in ("win","survive")}
    return measures


def verify(godot,grade,engines,parts):
    proofs,lines,metadata = {},{},{}
    for player,engine in engines.items():
        tasks = {}
        for p,r,target in parts[player]:
            task = extra_request(stable(r),target)
            if task: tasks[task["id"]] = task
        responses = dict(zip(tasks,run(engine,list(tasks.values()))))
        compare(len(tasks),len(responses))
        clock = []
        for p,r,target in parts[player]:
            row = submitted(r)
            q = extra_request(row,target)
            inspect(row,p,target,responses[q["id"]] if q else None,proofs)
            f = row["forecast"]
            extra(f)
            for it in f.get("iterations",[]):
                tag = sha([row["public"],it["line"],it["score"],player])
                lines[tag] = row["public"],it,player=="policy"
            clock.append(step(r))
        metadata[player] = dict(queries=len(tasks),results=sha(responses),n=len(clock),
                timely=sum(c["timely"] for c in clock),choices=sum(len(c["choices"]) for c in clock),
                late_choices=sum(t>7_000_000 for c in clock for t in c["prompt_us"]),
                grant_lag_us=[c["prompt_us"][0]-c["time"] for c in clock
                              if c["choices"] and c["choices"][0]["kind"]=="movement_type_grant"])
    return dict(players=metadata,certificates=replay(godot,grade,proofs,{}),lines=forecasts(godot,grade,lines))


def horizons(godot,engines,tests,grade):
    # A separate fixed-depth diagnosis. A witnessed extra kill is
    # disabled here so reported survival extends to exactly d actions.
    questions,lines = {},{}
    jobs = [dict(request(k,t["position"],t["depth"]),witness=False) for k,t in tests.items()
            if k.startswith("resist.")]
    for player,engine in engines.items():
        rows = run(engine,jobs)
        data = {}
        for t,r in zip(jobs,rows):
            k = t["id"]
            compare(t["depth"],r["depth"])
            move = name(r["line"][0])
            data[k] = dict(move=move,survives=move in tests[k]["safe"],
                           value=int(r["value"]),line=[name(m) for m in r["line"]],work=r["resolutions"])
            for it in r["iterations"]:
                tag = sha([t["position"],it["line"],it["score"],player])
                lines[tag] = t["position"],it,player=="policy"
        questions[player] = data
    return dict(positions=questions,lines=forecasts(godot,grade,lines))


def check(godot,base,package,branch,arm,out,grade):
    grade.mkdir()
    tests = panel()
    results,lines,meta = collect(godot,base,package,branch,arm,out,review=grade/"rebuilt")
    rows,parts = decisions(tests,results,lines)
    players = dict(policy=base,search=arm/"engine")
    verified = verify(godot,grade,players,parts)
    sub = grade/"horizons"
    sub.mkdir()
    comparison = horizons(godot,players,tests,sub)
    measures = summarize(rows)
    report = dict(seals=meta,reference=digest(PRIOR),script=digest(Path(__file__)),batches=rows,
                  results=measures,checks=verified,horizons=comparison)
    save(grade/REPORT.name,report)
    for k,v in measures.items(): print(k,v)
    for k,v in comparison["positions"].items(): print(k,[tag for tag,t in v.items() if not t["survives"]])


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--grade",type=Path,required=True)
    args = parser.parse_args()
    check(*args_of(args),args.grade.resolve())

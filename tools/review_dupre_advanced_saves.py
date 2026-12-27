"""Identify the last defensible position by the observed finish. Ask both previews in isolation."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from build_dupre_resistance import layout
from check_dupre_advanced_trials import inputs
from check_dupre_native import compare
from dupre_advanced_arena import ROOT, SIDES, VERSIONS, batch, prepare
import dupre_advanced_live as live
from dupre_advanced_scores import move, clock
from dupre_grants import name
from dupre_proofs import goal
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_defenses as defense
from time_dupre_advanced import MODES, solo, split
from time_dupre_advanced_regular import stamp

PLAN = ROOT/"saves.json"
PANELS = ("games","mirrors","regular","quiet")
DEPTH = 8


def before(p,target,d):
    return goal(p,target,True,d,limit=defense.LIMIT)


def line(game,turns,winner):
    """The same number of primaries remain for either side's alternatives."""
    require(turns and turns[-1]["settled"]["battle"]["over"],"Incomplete game")
    compare(winner,turns[-1]["settled"]["battle"]["result"])
    start = [game["position"]]+[t["settled"] for t in turns[:-1]]
    output = {}
    for i,t in enumerate(reversed(turns[-DEPTH:]),1):
        p = start[-i]
        compare(live.clean(p),live.clean(t["public"]))
        side = p["current_turn"]
        compare([side,game["players"][side]],[t["played"]["color"],t["engine"]])
        output[i] = dict(question=before(p,winner,i),number=len(turns)+1-i,
                         player=t["engine"],action=name(t["selected"]),choices=t["played"]["choices"])
    return output


def load_series(root,series):
    played = root/("play-"+series)
    log = read(played/"complete.json")
    grade = root/("grade-"+series)/(series+"-checked.json")
    result = read(grade)
    compare(digest(ROOT/grade.name),digest(grade))
    compare([series,sha(log),read(played/"arena.json")],[result["series"],result["inputs"],result["arena"]])
    path = ROOT/("defenses-checked.json" if series in ("games","mirrors") else series+"-defenses.json")
    check = read(path)
    prefix = "inputs" in check
    prior = check["inputs"][series] if prefix else check["source"]
    endings = check["games" if prefix else "endings"]
    proofs = check["results" if prefix else "proofs"]
    compare([digest(grade),defense.WINDOW,defense.LIMIT,digest(Path(defense.__file__))],
            [prior,check["window"],check["limit"],check["script" if prefix else "driver"]])
    games = result["results"]["games"]
    compare(set(games),set(log["marks"]))
    lines,known = {},{}
    for tag,row in games.items():
        if row["winner"] not in SIDES: continue
        jobs = read(played/tag/"in.json")
        receipt,(record,) = batch(played,tag,jobs)
        compare(log["marks"][tag],receipt)
        compare([tag,row["length"]],[record["id"],len(record["turns"])])
        track = line(jobs[0],record["turns"],row["winner"])
        compare(min(defense.WINDOW,len(track)),len(endings[tag]))
        for d,s in enumerate(reversed(endings[tag]),1):
            q = track[d]["question"]
            k = sha(q)
            proof = proofs[k]
            compare([k,s["number"],s["before"],s["winner"],d,sha(q["position"])],
                    [s["test"],track[d]["number"],proof["status"],proof["target"],proof["depth"],proof["board"]])
            compare(proof,known.setdefault(k,proof))
        lines[series+"/"+tag] = track
    return lines,known,dict(grade=prior,defenses=digest(path))


def boundary(track,proven):
    """Stop at the first gap. A later known loss cannot fill an earlier unknown."""
    forced = []
    for d in range(1,len(track)+1):
        s = track[d]
        q = s["question"]
        compare(d,q["depth"])
        k = sha(q)
        if k not in proven:
            return None,q
        proof = proven[k]
        status = proof["status"]
        if status=="won":
            forced.append(k)
            continue
        require(status in ("survives","open"),"Invalid proof")
        side = q["position"]["current_turn"]
        role = "unresolved" if status=="open" else "response" if side==q["side"] else "defense"
        result = dict(forced=forced,case=k,kind=role,depth=d,actor=side,winner=q["side"],
                      **{field:s[field] for field in ("number","player","action","choices")})
        return result,None
    return dict(forced=forced,kind="already_forced",depth=len(forced)),None


@lru_cache(maxsize=1)
def verification(godot,trial):
    return sha([digest(Path(defense.__file__)),digest(trial/"build.json"),
                digest(PLAN),digest(godot),read(ROOT/"release.json")["rules"]])


def prove(godot,trial,folder,questions,proven):
    """Recheck complete proofs with Godot. Save each small block independently."""
    todo = {k:v for k,v in questions.items() if k not in proven}
    for _,block in split(list(todo),6):
        tests = {k:todo[k] for k in block}
        source = sha([block,verification(godot,trial)])
        folder.mkdir(parents=True,exist_ok=True)
        path = folder/(source+".json")
        if not path.exists():
            rows,counts = defense.resolve(godot,trial,folder,tests)
            save(path,dict(source=source,rows=rows,check=sha(rows),counts=counts))
        cached = read(path)
        compare([source,sha(cached["rows"]),set(block)],[cached["source"],cached["check"],set(cached["rows"])])
        for k,proof in cached["rows"].items():
            q = tests[k]
            compare([k,q["depth"],q["side"],sha(q["position"])],
                    [sha(q),proof["depth"],proof["target"],proof["board"]])
            proven[k] = proof


def locate(godot,root,finder,trial,out,series):
    plan = read(PLAN)
    compare([list(PANELS),8,2_000_000,3,72839],[plan[k] for k in ("series","depth","limit","rounds","seed")])
    compare([plan["depth"],plan["limit"]],[DEPTH,defense.LIMIT])
    require(len(set(series))==len(series) and set(series)<=set(PANELS),"Bad panel selection")
    out.mkdir(exist_ok=True)
    stamp(out/"panels.json",series,True)
    ref = layout(finder,trial)
    tracks,known,parents = {},{},{}
    for panel in series:
        games,initial,parents[panel] = load_series(root,panel)
        tracks.update(games)
        for k,v in initial.items(): compare(v,known.setdefault(k,v))
    previous = set(known)
    while True:
        questions = {}
        for track in tracks.values():
            _,q = boundary(track,known)
            if q: questions[sha(q)] = q
        if not questions: break
        print("Additional questions",Counter(q["depth"] for q in questions.values()),flush=True)
        prove(godot,trial,out/"proofs",questions,known)
    positions,rows = {},{}
    for label,track in tracks.items():
        item,pending = boundary(track,known)
        compare(None,pending)
        rows[label] = item
        if item["kind"]=="defense":
            code = item["case"]
            q = track[item["depth"]]["question"]
            compare(sha(q),code)
            compare(q,positions.setdefault(code,q))
    counts = Counter(r["kind"] for r in rows.values())
    detail = dict(inputs=parents,plan=digest(PLAN),method=digest(Path(__file__)),referee=ref["version"],
                  games=rows,counts=counts,extra={k:v for k,v in known.items() if k not in previous},
                  questions={k:known[k] for k in positions},index=sha(positions))
    save(out/"positions.json",positions)
    save(out/"saves-found.json",detail)
    print("Games",len(rows),counts,len(positions),"distinct defenses",flush=True)

def positions(out):
    d = read(out/"saves-found.json")
    questions = read(out/"positions.json")
    compare([digest(PLAN),sha(questions),set(questions)],[d["plan"],d["index"],set(d["questions"])])
    for k,q in questions.items():
        compare([k,"survives",True],[sha(q),d["questions"][k]["status"],q["position"]["current_turn"]!=q["side"]])
    return questions


def schedule(cases):
    plan = read(PLAN)
    ordered = sorted(cases)
    for attempt in range(plan["rounds"]):
        keys = ordered if attempt==0 else ordered[::-1] if attempt==1 else ordered[1::2]+ordered[::2]
        for group,block in split(keys,8):
            tests = [(k,cases[k]["position"],False) for k in block]
            yield from solo(tests,attempt,group,plan["seed"],"round"+str(attempt+1))


def arena(godot,book,table,build,package,out,*,play=False,visit=None):
    folder = out/"challenges"
    cfg = prepare(godot,book,table,build,package,folder)
    cases = positions(out)
    jobs = dict(schedule(cases))
    version = dict(schedule=sha(jobs),index=sha(cases),plan=digest(PLAN),arena=sha(cfg))
    stamp(folder/"schedule.json",version,play)
    marks = {}
    for tag,block in jobs.items():
        marks[tag],games = batch(folder,tag,block,godot=godot if play else None)
        if visit:
            visit(tag,block,games,cfg["profile"])
    record = dict(version=version,marks=marks)
    stamp(folder/"complete.json",record,play)
    return record,cfg


def reply(p,target,remaining):
    if p["battle"]["over"]:
        return ("won" if p["battle"]["result"]==target else "survives"),None
    if remaining==0: return "survives",None
    return "",before(p,target,remaining)


def verdict(row):
    if not row["timely"] or row["actual"]!="worker" or row["reason"] or row["missed"]:
        return "uncredited"
    if row["after"]=="open": return "open"
    if row["after"]=="won": return "lost"
    compare("survives",row["after"])
    if any(c["owner"]!=row["side"] for c in row["choices"]): return "conditional"
    return "held"


def score(cases,rows):
    groups = defaultdict(list)
    for r in rows.values():
        groups[r["case"],r["player"],r["pace"]].append(r)
    passed,summary = {},{}
    for player in VERSIONS:
        for pace in MODES:
            by_board,selections = {},[]
            for k in cases:
                attempts = groups[k,player,pace]
                compare(3,len(attempts))
                selections.extend(attempts)
                by_board[k] = sum(t["verdict"]=="held" for t in attempts)
            label = player+"-"+pace
            passed[label] = sorted(k for k,n in by_board.items() if n>=2)
            summary[label] = dict(reliable=len(passed[label]),cases=len(cases),
                votes=Counter(map(str,by_board.values())),results=Counter(r["verdict"] for r in selections),
                times=clock(selections) if selections else {})
    compare(12*len(cases),len(rows))
    return dict(passed=passed,summary=summary)


def check(godot,finder,resist,book,table,build,package,out):
    found = read(out/"saves-found.json")
    compare(found["referee"],layout(finder,resist)["version"])
    cases = positions(out)
    evaluation = out/"review"
    evaluation.mkdir(exist_ok=True)
    rows,questions,children,checks = {},{},{},[]
    pending = {v:{} for v in VERSIONS}
    def confirm(who):
        items = pending[who]
        if not items: return
        old = who=="openings"
        info,facts,_ = live.audit(godot,book if old else build,table,evaluation,items,control=old,arena=True)
        checks.append(dict(info,player=who,order=sha(list(items))))
        for k,(_,t,_) in items.items():
            if k in facts:
                compare(facts[k]["winner"],t["settled"]["battle"]["result"])
                rows[k].update(facts[k])
            else:
                require(bool(t["reason"]),"Missing safety result")
                rows[k].update(safe=False)
        items.clear()

    def observe(tag,jobs,records,profile):
        for i,(job,record) in enumerate(zip(jobs,records)):
            (p,t,q), = inputs(job,record["turns"],profile["caps"],bool(profile["memory"]))
            key = job["id"]
            case = cases[key]
            compare([case["position"],False],[p,any(job["book"].values())])
            require(not q or not set(q).intersection(("tried","opening")),"Unexpected advice")
            idx = tag+"/"+key
            require(idx not in rows,"Duplicate observation")
            r = rows[idx] = move(job,t,i==0)
            who = r["player"]
            pending[who][idx] = p,t,q
            child = t["settled"]
            r["settled"] = sha(child)
            outcome,goal_after = reply(child,case["side"],case["depth"]-1)
            if goal_after:
                code = sha(goal_after)
                compare(goal_after,questions.setdefault(code,goal_after))
                children[idx] = code
            else:
                r["after"] = outcome
            if len(pending[who])>=96: confirm(who)

    log,signature = arena(godot,book,table,build,package,out,visit=observe)
    for who in pending: confirm(who)
    answers = {}
    prove(godot,resist,out/"proofs",questions,answers)
    for k,r in rows.items():
        if k in children:
            r["test"] = children[k]
            r["after"] = answers[children[k]]["status"]
        r["verdict"] = verdict(r)
    results = score(cases,rows)
    gaps = {k:m["gap_us"] for k,m in log["marks"].items() if abs(m["gap_us"])>15_000_000}
    save(out/"saves-checked.json",dict(results,source=digest(out/"saves-found.json"),inputs=sha(log),plan=digest(PLAN),
            arena=signature,method=digest(Path(__file__)),answers=answers,checks=checks,rows=rows,gaps=gaps))
    print({k:v["results"] for k,v in results["summary"].items()},gaps,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("locate","play","check"))
    for key in ("godot","root","finder","resist","book","table","build","package","out"):
        cli.add_argument("--"+key,type=Path,required=True)
    cli.add_argument("--series",choices=PANELS,nargs="+",default=list(PANELS))
    args = cli.parse_args()
    def paths(names):
        return [getattr(args,k).resolve() for k in names.split()]
    if args.mode=="locate":
        locate(*paths("godot root finder resist out"),args.series)
    elif args.mode=="play":
        arena(*paths("godot book table build package out"),play=True)
    else:
        check(*paths("godot finder resist book table build package out"))

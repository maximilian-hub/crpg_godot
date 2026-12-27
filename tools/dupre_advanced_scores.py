"""Grade real waits, game outcomes and published plan objectives separately."""
from collections import Counter, defaultdict
from statistics import median
from tempfile import TemporaryDirectory
from pathlib import Path

import check_dupre_grant_clock as grants
from check_dupre_book_games import track
from check_dupre_book_play import note
from check_dupre_native import compare
from check_dupre_pairs import balance, comparable, placement, repetition
from check_dupre_transfer import reached
from dupre_advanced_replay import advance
import dupre_advanced_middles as middles
from dupre_grants import name, primary
from dupre_restarts import deferred, launch
from dupre_supplement import digest, read, require, sha
from time_dupre_advanced import MODES, ORDER, PLAN, PRIOR, SIDES, VERSIONS, buckets, challenges, panels

FLOORS = (3,5,6,7,8,9)


def move(q,t,first):
    r = note(t)
    f = t["forecast"]
    if r["matched"]:
        compare(r["proposed"],r["move"])
        require(r["hit"] or r["reason"]=="matched_by_search","Unexplained match")
    if r["hit"]: require(f["depth"] in (5,6) and r["depth"]==0,"Book credited as search")
    if t["after"]["active"]:
        compare(t["before"]["own_actions_played"]+1,t["after"]["own_actions_played"])
        require(t["after"]["family"] and t["after"]["book_moves_played"]<7,"Expired book")
    if not t["before"]["active"] and t["before"]["exit_reason"]!="not_started":
        compare([{},t["before"],t["random_before"]],[t["details"]["book"],t["after"],t["random_after"]])
    it = f.get("iterations",[])
    side = t["played"]["color"]
    win = bool(it and it[0]["score"]>=999999)
    proof = f.get("verification","none")
    move_name = name(t["selected"])
    complete = t["actual"]=="worker" and not t["reason"]
    ordinary = complete and not r["hit"] and proof=="none"
    variation = {}
    if "variation" in f:
        variation = dict(f["variation"],original=name(it[-1]["line"][0]),
                         reason="repetition" if t["details"].get("tried") else "development")
        require(ordinary and t["engine"]=="advanced","Unexpected post-search check")
    compare(q["players"][side],t["engine"])
    return dict(case=q["id"],pace=q["pace"],player=t["engine"],side=side,first=first,
                move=move_name,us=r["us"],stop=r["stop"],error=r["error"],actual=r["actual"],
                work=f.get("resolutions",0),nodes=f.get("nodes",0),action=sha(t["played"]),
                score=f.get("value"),proof=proof,ordinary=ordinary,depth=r["depth"],
                attempted=f.get("attempted",0),status=f.get("status",""),book=t["details"]["book_enabled"],
                reason=r["reason"],proposed=r["proposed"],hit=r["hit"],family=r["family"],
                matched=r["matched"],prepare_us=r["prepare"],checked=f["depth"] if r["hit"] else 0,
                choices=t["played"]["choices"],responses=t["policies"],choice_us=r["answers"],
                missed=win and t["settled"]["battle"]["result"]!=side,visits=len(t["details"].get("tried",[])),
                solved=f.get("tablebase"),summon=launch(t["public"],t["played"]),
                replaces=deferred("dismiss",t["public"],t["played"]),
                variation=variation,timely=complete and r["us"]<=7_000_000)


def variations(rows):
    """Count work after the last completed iteration separately from winning a deeper one."""
    result = {}
    for reason in ("repetition","development"):
        tests = [r["variation"] for r in rows if r.get("variation",{}).get("reason")==reason]
        result[reason] = dict(attempts=len(tests),changed=sum(t["changed"] for t in tests),
                              limited=sum(t["limited"] for t in tests),probes=sum(t["probes"] for t in tests),
                              work=sum(t["work"] for t in tests))
    return result


def game(q,turns):
    history = [q["position"]]+[t["settled"] for t in turns]
    last = history[-1]["battle"]
    who = last["result"] if last["over"] else "unfinished"
    require(who in (*SIDES,"draw","unfinished"),"Bad outcome")
    start = balance(history[0])
    harm = next((i for i,p in enumerate(history) if balance(p)["hp"]!=start["hp"]),None)
    placement_loop = repetition([placement(p) for p in history])
    loop = repetition([comparable(p) for p in history])
    return dict(players=q["players"],pace=q["pace"],length=len(turns),winner=who,
                result=q["players"].get(who,who),start=start,finish=balance(history[-1]),first_damage=harm,
                repeated=loop,placement=placement_loop,cycle=bool(loop and loop["at_end"]),
                first16=sha([t["played"] for t in turns[:16]]),signal=sha([t["played"] for t in turns]),
                families={s:next((t["after"]["family"] for t in reversed(turns) if t["played"]["color"]==s),
                                 "") for s in SIDES})


def time_stats(values):
    data = sorted(values)
    n = len(data)
    if not n: return dict(n=0)
    return dict(n=n,median=median(data),p95=data[(95*n+99)//100-1],p99=data[(99*n+99)//100-1],
                maximum=data[-1],total=sum(data),late=sum(v>7_000_000 for v in data))


def clock(rows):
    ordinary = [r for r in rows if r["ordinary"]]
    return dict(times=time_stats(r["us"] for r in rows),
                first=time_stats(r["us"] for r in rows if r["first"]),
                warm=time_stats(r["us"] for r in rows if not r["first"]),
                emergency=sum(t["actual"]=="emergency" for t in rows),
                unsupported=sum(t["error"]=="unsupported" for t in rows),
                empty=sum(not r["depth"] and not r["hit"] and r["proof"]=="none" for r in rows),
                choices=time_stats(t for r in rows for t in r["choice_us"]),
                partial=sum(r["status"]=="partial_comparison" for r in rows),
                proofs=Counter(r["proof"] for r in rows),stops=Counter(r["stop"] for r in rows),
                depth=Counter(str(r["depth"]) for r in ordinary),
                work=sum(r["work"] for r in rows),nodes=sum(r["nodes"] for r in rows),
                visits=sum(bool(r["visits"]) for r in rows),
                missed=sum(r["missed"] for r in rows),danger=sum(not r["safe"] for r in rows),
                clean=sum(r["timely"] for r in rows))


def reliable(by_case):
    for rows in by_case.values(): compare(3,len(rows))
    return {str(d):sum(sum(r["ordinary"] and r["depth"]>=d for r in rows)>=2 for rows in by_case.values())
            for d in FLOORS}


def timings(data,*,middle=False):
    groups = {k:q["king"] for k,q in middles.load().items()} if middle else buckets()
    compare(576 if middle else 732,len(data))
    results,pairs = {},{}
    for pace in MODES:
        assigned = {}
        for player in VERSIONS:
            all_rows = {k:[r for r in data.values() if (r["case"],r["pace"],r["player"])==(k,pace,player)]
                        for k in groups}
            assigned[player] = all_rows
            for group in ["main",*sorted(set(groups.values()))]:
                values = {k:v for k,v in all_rows.items() if (groups[k]!="defense" if group=="main" else groups[k]==group)}
                key = "/".join([player,pace,group])
                results[key] = dict(clock([r for v in values.values() for r in v]),boards=len(values),
                                    floors=reliable(values))
        same = []
        comparisons = {}
        for k in groups:
            x,y = (assigned[e][k] for e in VERSIONS)
            def describe(rows):
                return dict(moves=Counter(r["move"] for r in rows),depths=[r["depth"] for r in rows],
                            unsafe=sum(not r["safe"] for r in rows),us=median(r["us"] for r in rows))
            # Restrict matched-decision timing to uncut, equal-depth searches
            # with the same command, follow-up choices, and returned score.
            equal = (all(r["timely"] and r["ordinary"] and r["status"]=="completed" for r in x+y)
                     and len({(r["depth"],r["score"],r["action"]) for r in x+y})==1)
            if equal: same.append(k)
            comparisons[k] = dict(left=describe(x),right=describe(y),matched=equal,
                    changes=len({r["action"] for r in x+y})>1,
                    distinct=not bool({r["action"] for r in x}&{r["action"] for r in y}))
        only = [k for k in same if groups[k]!="defense"]
        matched = {e:time_stats(r["us"] for k in only for r in assigned[e][k]) for e in VERSIONS}
        pairs[pace] = dict(matched=matched,cases=comparisons)
    return dict(groups=results,pairs=pairs)


def openings(data):
    compare(256,len(data))
    result = {}
    for engine in VERSIONS:
        for pace in MODES:
            rows = [r for r in data.values() if r["player"]==engine and r["pace"]==pace]
            enabled = [r for r in rows if r["book"]]
            off = [r for r in rows if not r["book"]]
            compare([32,32],[len(enabled),len(off)])
            require(all(not t["proposed"] and not t["hit"] for t in off),"Book active despite setting")
            for side in SIDES:
                sample = [r for r in enabled if r["side"]==side]
                compare(16,len(sample))
                result["/".join([engine,pace,side])] = dict(
                    on=clock(sample),off=clock([r for r in off if r["side"]==side]),
                    hits=time_stats(r["us"] for r in sample if r["hit"]),
                    proposed=sum(bool(r["proposed"]) for r in sample),
                    declined=sum(bool(r["proposed"]) and not r["hit"] for r in sample),
                    matched=sum(r["matched"] for r in sample),
                    prepare=time_stats(r["prepare_us"] for r in sample),
                    reasons=Counter(r["reason"] for r in sample))
    return result


def early_game(q,turns):
    """Use the same definition of development and reversals as the seven-ply study."""
    require(all(q["book"].values()),"Missing roster advice")
    info,_ = track(dict(start=q["position"],turns=turns,enabled=True,pace=q["pace"]))
    rows = info["rows"]
    return dict(game(q,turns),case=q["id"],seed=q["context"]["seed"],start_hash=sha(q["position"]),
                moves=[r["move"] for r in rows],book=sum(r["hit"] for r in rows),
                minors=sum(r["development"] for r in rows),rook=sum(r["rook"] for r in rows),
                repeat=sum(r["repeat_rook"] for r in rows),back=sum(r["reversed"] and r["rook"] for r in rows))


def roster(rows,matches):
    compare(128,len(matches))
    teams = {player:{} for player in VERSIONS}
    for label,g in matches.items():
        who = g["players"]["white"]
        compare([who,g["case"]+"-"+who,"maximum"],[g["players"]["black"],label,g["pace"]])
        require(g["case"] not in teams[who],"Duplicate roster game")
        teams[who][g["case"]] = g
    first,second = (teams[player] for player in VERSIONS)
    compare(set(first),set(second))
    compare([64,64,64],[len(first),len({v["seed"] for v in first.values()}),
                        len({v["start_hash"] for v in first.values()})])
    for k,g in first.items():
        compare([g["seed"],g["start_hash"]],[second[k]["seed"],second[k]["start_hash"]])
    report = {}
    for player,cases in teams.items():
        turns = [r for r in rows.values() if r["player"]==player]
        compare(sum(g["length"] for g in cases.values()),len(turns))
        compare({(k,s) for k in cases for s in SIDES},{(r["case"],r["side"]) for r in turns})
        metrics = {k:sum(g[k] for g in cases.values()) for k in ("minors","rook","repeat","back","book")}
        compare(metrics["book"],sum(r["hit"] for r in turns))
        report[player] = dict(metrics,clock=clock(turns),variations=variations(turns),
            lines=len({tuple(g["moves"]) for g in cases.values()}),
            families=sorted({fam for g in cases.values() for fam in g["families"].values() if fam}))
    return dict(groups=report,games=matches,changed=sum(first[k]["first16"]!=second[k]["first16"] for k in first))


def duel_stats(rows,matches,counts):
    compare(sum(counts.values()),len(matches))
    report = {}
    for pace,size in counts.items():
        sample = {k:v for k,v in matches.items() if v["pace"]==pace}
        compare(size,len(sample))
        grouped = defaultdict(list)
        for k,v in sample.items(): grouped[k.rsplit("-",1)[0]].append(v)
        for both in grouped.values():
            compare(["advanced","openings"],sorted(v["players"]["white"] for v in both))
        report[pace] = dict(results=Counter(m["result"] for m in sample.values()),
            by_side={s:Counter(m["result"] for m in sample.values() if m["players"][s]=="advanced") for s in SIDES},
            pairs=len(grouped),finished_pairs=sum(all(m["result"]!="unfinished" for m in g) for g in grouped.values()),
            unique16=len({m["first16"] for m in sample.values()}),cycles=sum(m["cycle"] for m in sample.values()),
            players={v:clock([r for r in rows.values() if r["pace"]==pace and r["player"]==v]) for v in VERSIONS})
    return dict(summary=report,games=matches)


def games(rows,matches):
    return duel_stats(rows,matches,dict(maximum=8,balanced=24))


def mirror_pairs(plan,matches):
    """Compare the actual lines. A different seed need not produce a new game."""
    seeds = plan["mirrors"]["seeds"]
    compare([8,16,1],[len(set(seeds)),len(matches),len({m["start_hash"] for m in matches.values()})])
    pairs = {}
    for seed in seeds:
        a,b = (matches[f"mirror-{seed}-{s}"] for s in SIDES)
        for side,g in zip(SIDES,(a,b)):
            compare([seed,"maximum",dict.fromkeys(SIDES,True),"advanced",sorted(VERSIONS)],
                    [g["seed"],g["pace"],g["advice"],g["players"][side],sorted(g["players"].values())])
            compare(g["length"],len(g["moves"]))
            require(0<g["length"]<=plan["limit"],"Invalid Classic game length")
            if g["winner"]=="unfinished": compare(plan["limit"],g["length"])
            else: require(g["winner"] in (*SIDES,"draw"),"Unknown terminal")
            compare(g["players"].get(g["winner"],g["winner"]),g["result"])
        different = next((i for i,(x,y) in enumerate(zip(a["moves"],b["moves"]),1) if x!=y),None)
        if different is None:
            for key in ("length","winner","signal"): compare(a[key],b[key])
        compare(different is None or different>16,a["first16"]==b["first16"])
        pairs[str(seed)] = dict(white=a["result"],black=b["result"],first_difference=different)
    return pairs


def mirrors(rows,matches):
    result = duel_stats(rows,matches,dict(maximum=16))
    return dict(result,by_seed=mirror_pairs(read(PLAN),matches))


def returns(rows,matches):
    compare(56,len(matches))
    data,summary = {},{}
    for k,m in matches.items():
        parts = [v for tag,v in rows.items() if tag.startswith(k+"/")]
        compare(m["length"],len(parts))
        data[k] = dict(m,clock=clock(parts),summons=sum(t["summon"] for t in parts),
                       replacements=sum(t["replaces"] for t in parts),
                       answers=[(i,r["choices"]) for i,r in enumerate(parts,1) if r["choices"]],
                       moves=[r["move"] for r in parts],visits=[r["visits"] for r in parts],
                       proofs=[r["proof"] for r in parts],
                       solutions=[r["solved"] for r in parts if r["solved"]])
    for pace in MODES:
        for player in VERSIONS:
            key = player+"-"+pace
            entries = [r for k,r in data.items() if k.startswith(key+"-")]
            compare(14,len(entries))
            repeats = [r for k,r in data.items() if k.startswith(key+"-loop.")]
            compare(6,len(repeats))
            summary[key] = dict(winners=Counter(r["winner"] for r in entries),
                                 cycles=sum(v["cycle"] for v in repeats),
                                 replaces=sum(v["replacements"] for v in entries),
                                 moves=clock([t for t in rows.values() if t["player"]==player and t["pace"]==pace]))
    return dict(summary=summary,games=data)


def plans(godot,out,answers):
    """Reuse the independently checked setup and defense only on a matching board."""
    previous = {v["case"]:v for v in read(PRIOR)["studies"]["cases"].values()}
    tests,original = challenges(),panels()
    trees = {**read(grants.ARCHIVE)["proofs"],**read(grants.PRIOR)["trees"]}
    result,summary = {},{}
    traces,lookup = {},{}
    for key,records in answers.items():
        for k in original:
            p = original[k]["position"]
            line = records[k][0]["forecast"].get("line",[])
            if not line: continue
            label = sha([p,line])
            traces[label] = dict(id=label,position=p,moves=line,cost=50)
            lookup[key,k] = label
    with TemporaryDirectory(dir=out) as tmp:
        decoded = {r["id"]:r for r in advance(godot,Path(tmp),list(traces.values()))}
    for pace in MODES:
        for ordering in ORDER:
            label = ordering+"-"+pace
            records = answers[label]
            compare(set(tests),set(records))
            grants_ok = {}
            for k in (set(tests)-set(original))|{"grant.0"}:
                if k.startswith("alt."): continue
                first,*rest = records[k]
                grants_ok[k] = grants.assess(k,tests[k],first,rest,trees)
            compare(15,len(grants_ok))
            positions = {}
            for k,item in original.items():
                sequence = records[k]
                first = sequence[0]
                actor,d = item["position"]["current_turn"],item["depth"]
                predicted = first["forecast"].get("line",[])
                board = dict(first["settled"],random_states=item["position"]["random_states"])
                old = previous[k]
                proof = old["proof"]
                forced = (proof["root"]["verified"] and proof["played"]["verified"] and
                          sha(item["position"])==proof["root"]["board"] and sha(board)==proof["played"]["board"]
                          and old["selected"]==name(first["selected"]))
                projected = decoded.get(lookup.get((label,k)))
                expect = (first["forecast"].get("status") in ("completed","last_completed")
                          and reached(projected,actor,d))
                def achieved(turns,n):
                    return (len(turns)==n and all(grants.step(t)["timely"] for t in turns)
                            and turns[-1]["played"]["winner"]==actor)
                outcome = achieved(sequence,d)
                alt = records.get("alt."+k,[])
                distinct_reply = bool(alt and len(predicted)>=2 and primary(predicted[1])!=primary(old["response"]["move"]))
                applicable = bool(forced and distinct_reply)
                success = bool(alt and achieved(alt,d-2))
                positions[k] = dict(plies=d,setup=forced,forecast=expect,played=outcome,
                    alternative=bool(alt),distinct=distinct_reply,applicable=applicable,responded=success,
                    line=[name(t["selected"]) for t in sequence],reply=[name(t["selected"]) for t in alt])
            result[label] = dict(plans=positions,grants={k:{key:v[key] for key in ("passed","achieved","forecast")}
                                for k,v in sorted(grants_ok.items())})
            summary[label] = {k:sum(row[k] for row in positions.values())
                              for k in ("setup","forecast","played","alternative","distinct","applicable","responded")}
            summary[label].update(valid=sum(v["passed"] for v in grants_ok.values()),
                                  achieved=sum(v["achieved"] for v in grants_ok.values()))
    return dict(source=digest(PRIOR),distinct=len(traces),lines=sha(decoded),summary=summary,results=result)

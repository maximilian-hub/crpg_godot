"""Qualify a single signed Advanced preview against its source and actual play evidence."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_engine import LIB
from check_dupre_advanced_limits import LIMITS, compare_controls
from check_dupre_advanced_package import ARCHIVE as INVALID, report as invalid_report
from check_dupre_advanced_ownership import ARCHIVE as OWNERSHIP, BOOK, HISTORY
import check_dupre_advanced_development as development
import check_dupre_advanced_gain as gain
import check_dupre_advanced_resume as recovery
from check_dupre_native import compare
import dupre_after_rook as early
import dupre_declined_rook as declined
from dupre_advanced import ENGINE, PLAN, ROOT, SOURCES
from dupre_advanced_arena import PLAN as TRIAL_PLAN
from dupre_advanced_budget import CANNON, PLAN as PACE, settings
import dupre_advanced_middles as middles
import dupre_advanced_display as display
import dupre_advanced_ties as ties
from dupre_advanced_package import configure, parent, stage, validate
from dupre_advanced_scene import DEVELOPMENT,GROUPS
from dupre_advanced_source import COMPOSITION, SOURCE, restore
from dupre_gain_wide import aggregate
from dupre_opening_scene import MODES
from dupre_supplement import digest, move, read, require, save, sha
from qualify_dupre_openings import timed
import review_dupre_advanced_defenses as danger
from review_dupre_advanced_opposition import contests,review
from run_dupre_challenger import stable
from time_dupre_advanced import DUELS,PAIRS,SERIES,VERSIONS

SCENES = (ROOT/"headless.json",ROOT/"window.json")
NATIVE = ("search","interruptions","responses","targets-checked","visits-checked")
OPPOSITION = ("visits","clock","opening","middles")
TOOLS = ("dupre_advanced","dupre_advanced_source","dupre_advanced_budget","dupre_advanced_package",
         "dupre_advanced_arena","dupre_advanced_scores","dupre_advanced_live","dupre_advanced_replay",
         "dupre_advanced_returns","dupre_advanced_visits","dupre_advanced_cases","dupre_advanced_exam",
         "dupre_advanced_scene","time_dupre_advanced","time_dupre_advanced_search","check_dupre_advanced","check_dupre_advanced_budget",
         "check_dupre_advanced_scene","check_dupre_advanced_limits","check_dupre_advanced_trials",
         "check_dupre_advanced_targets","check_dupre_advanced_visits","guard_dupre_advanced",
         "check_dupre_advanced_responses","check_dupre_advanced_package","qualify_dupre_advanced",
         "review_dupre_advanced_defenses","review_dupre_advanced_opposition","check_dupre_advanced_ownership",
         "dupre_advanced_middles","dupre_advanced_ties","check_dupre_advanced_ties",
         "review_dupre_advanced_records","review_dupre_matches")


def code(key):
    return Path("tools")/(key+".py")


def evidence():
    paths = [PLAN,COMPOSITION,SOURCE,TRIAL_PLAN,PAIRS,PACE,LIMITS,INVALID,OWNERSHIP,BOOK,HISTORY,*SCENES,parent.TESTED,
             middles.ARCHIVE,middles.PLAN,middles.MATCHES,
             display.PLAN,display.ARCHIVE,code("dupre_advanced_display"),
             recovery.SCRIPT,recovery.ARCHIVE,code("check_dupre_advanced_resume"),
             ROOT/"arena.gd.in",ROOT/"records.gd.in",ROOT/"exam-checked.json",ROOT/"sequence.cpp",
             ROOT/"defenses-checked.json",ROOT/"speed.json",ROOT/"speed-checked.json",
             gain.ARCHIVE,gain.HISTORICAL,code("check_dupre_advanced_gain")]
    paths.extend(ROOT/(k+".json") for k in (*NATIVE,"visits","returns","positions","defenses","tactics"))
    paths.extend(ROOT/(k+"-checked.json") for k in SERIES)
    paths.extend(ROOT/(k+"-opposition.json") for k in OPPOSITION)
    paths.extend(code(k) for k in TOOLS)
    if "confirmed" in read(COMPOSITION)["components"]:
        paths.extend([ties.PLAN,ties.PATCH,ties.ARCHIVE,ROOT/"ties-rechecked.json"])
    if "development" in read(COMPOSITION)["components"]:
        paths.extend([early.PLAN,early.PATCH,early.COMBINED,early.GAMES,development.ARCHIVE,
                      development.PACK,development.ORIGINAL,early.ROOT/"sequences-checked.json"])
        paths.extend(code(k) for k in ("dupre_after_rook","check_dupre_after_rook","play_dupre_rook_lead",
                                       "check_dupre_sequences","check_dupre_advanced_development"))
    if "declined" in read(COMPOSITION)["components"]:
        paths.extend([declined.PLAN,declined.PATCH,declined.COMBINED,declined.GAMES])
        paths.extend(code(k) for k in ("dupre_declined_rook","check_dupre_declined_rook",
                                       "play_dupre_declined_rook"))
    paths.extend(ENGINE/(SOURCES[k][0]+".json") for k in read(COMPOSITION)["components"])
    return {p.resolve().relative_to(Path.cwd()).as_posix():digest(p) for p in paths}


def scenes(r):
    compare(list(GROUPS),list(r["batches"]))
    tests = DEVELOPMENT if "development" in read(COMPOSITION)["components"] else {}
    compare([126+len(tests),81+len(tests)],[r["decisions"],r["checked"]])
    compare(dict(flags=[1,5],turns=6,replayed=12,attributed=12),r["batches"]["starts"]["recordings"])
    compare({"annotated","clean"},set(r["batches"]["starts"]["record"]["exports"]))
    compare(digest(code("check_dupre_advanced_scene")),r["script"])
    for k,b in r["batches"].items():
        compare([r["release"],k,r["rendered"],digest(code("dupre_advanced_scene"))],
                [b["record"][f] for f in ("release","label","render","script")])
        compare(r["rendered"],bool(b["images"]))
    rows = {key+"/"+k:v for key,b in r["batches"].items() for k,v in b.get("rows",{}).items()}
    regular = {k for k,v in rows.items() if v["player"]=="regular"}
    compare({"mixed/giant22/0","mixed/queen20/0"},regular)
    faults = {v["injected"]:[v["player"],v["fallback"]] for v in rows.values() if v["injected"]}
    compare(dict(expire=["emergency","deadline"],late=["worker",""],zero=["worker","unverified_fallback"]),faults)
    actual = [v for k,v in rows.items() if not v["injected"] and k not in regular]
    compare(78+len(tests),len(actual))
    for key,(_,move) in tests.items():
        item = rows["tactics/"+key+"/0"]
        compare([move,True,"development"],[item["move"],item["variation"]["changed"],item["variation"]["reason"]])
    if tests:
        compare(rows["tactics/opening.knight/0"]["variation"],r["batches"]["tactics"]["recordings"]["variation"])
        compare([2,7,7,0],[r["exports"][k] for k in ("games","decisions","positions","emergency")])
    require(all(v["player"]=="worker" and not v["fallback"] and v["cap"]==9
                and 0<v["commit_us"]<=7_000_000 for v in actual),"Unexpected delay or fallback")
    starts = [v for k,v in rows.items() if "/start/" in k]
    compare([32,8],[len(starts),sum(not v["book"]["enabled"] for v in starts)])
    short = [v for v in actual if v["book"]["hit"]]
    require(short and all(v["book"]["enabled"] and v["depth"]==0 and v["book"]["checked"] in (5,6)
                          for v in short),"Missing or mislabeled book action")
    solved = [v for v in actual if v["solved"]]
    compare([25,25],[v["solved"]["distance"] for v in solved])
    require(all(v["depth"]==0 and v["verification"]=="tablebase" for v in solved),"False depth credit")
    compare(["g5f4","@f7c3","a6a5","b6a5"],[rows[k]["move"] for k in
            ("plans/engulf.4/0","plans/grant.0/0","tactics/split102/0","tactics/split102/1")])
    compare("rook",rows["plans/grant.0/0"]["choices"][0]["option"])
    claims = r["answers"]["claims"]
    require(claims["choices"]>=8 and claims["delays"]["pairs"]>=1 and claims["solved"]["n"]==2,
            "Missing proof coverage")
    ordinary = [r for r in actual if not r["book"]["hit"] and r["verification"]=="none"]
    summary = dict(normal=timed(actual),starts=timed(starts),early=timed(short),lookup=timed(solved),
                   ordinary=timed(ordinary),depths=dict(Counter(str(t["depth"]) for t in ordinary)),
                   exceptions=faults,proofs=dict(Counter(v["verification"] for v in actual)),
                   lines=claims["lines"]["n"],commands=claims["lines"]["commands"],danger=sorted(r["danger"]),
                   frames=sum(v["frames"]["frames"] for v in actual),
                   long_frames=sum(v["frames"]["over_50ms"] for v in actual),
                   max_gap_us=max(v["frames"]["max_us"] for v in actual))
    return rows,summary


def compare_runs(a,b,invalid,limits,release):
    compare({release},{r["release"] for r in (a,b,invalid)})
    compare([False,True],[a["rendered"],b["rendered"]])
    compare(invalid_report(release,invalid["outcomes"]),invalid)
    x,headless = scenes(a)
    y,window = scenes(b)
    compare(list(x),list(y))
    for label in x:
        if x[label]["player"]=="regular": continue
        def clean(v): return stable({f:t for f,t in v.items() if f not in ("frames","status_text")})
        compare(clean(x[label]),clean(y[label]),label)
    for mode in MODES:
        one,two = [r["batches"][mode]["cases"] for r in (a,b)]
        compare(list(one),list(two))
        for label,rows in one.items():
            compare(len(rows),len(two[label]))
            for first,last in zip(rows,two[label]):
                # A live deadline may cut a different iteration. Verify both
                # decisions and each shared complete iteration below.
                compare(dict(first,depth=None),dict(last,depth=None),label)
    manual = compare_controls(a,b,limits)
    return dict(headless=headless,window=window,control_depths=manual,manual_per_mode=len(limits["headless"]),
                damaged=len(invalid["outcomes"]))


def confirmation(spec,memory,limits_test):
    if "confirmed" not in spec["components"]: return {}
    require("memory" in spec["components"] and not memory["alerts"],"A visit cost depth, health or safety")
    compare([digest(code("check_dupre_advanced_visits")),digest(ROOT/"visits.json")],
            [memory["method"],memory["fixture"]])
    record = read(ROOT/"ties-rechecked.json")
    compare(dict(memory["study"],record=digest(ROOT/"visits-checked.json")),record["version"])
    for r in (read(ties.ARCHIVE),record):
        compare([digest(path) for path in (ties.PLAN,ties.PATCH,ROOT/"visits.json",code("dupre_advanced_ties"),
                                          code("check_dupre_advanced_ties"))],
                [r[k] for k in ("rules","patch","source","checks","method")])
        n = r["counts"]["changes"]
        compare([n,n,n,3*n],[len(r["exact"]),r["replay"]["n"],r["safety"]["tests"],r["cuts"]["n"]])
        require(n>0 and all(case["alternatives"]>=2 for case in r["exact"].values()),
                "No independent confirmation")
        require(len(r["risks"])==n and all(v["safe"] and v["hp"]>=0 for v in r["risks"].values()),
                "Unexpected danger after a tied move")
    compare(len(memory["changed"]),record["pairs"])
    cuts = limits_test["results"]["interaction"]["variation"]
    require(cuts["confirmation"]["changed"] and len(cuts["limits"])==5,"Missing interrupted tie checks")
    return dict(history=memory["confirmation"],exact=record["counts"],interruptions=record["cuts"]["n"])


def opening_choices(r,rule=early):
    """Prove ties on every changed opening board, including the final combined player."""
    name = rule.__name__
    compare([digest(rule.PLAN),digest(code("check_"+name)),digest(code(name)),False],
            [r[k] for k in ("plan","method","order","quick")])
    compare(692,r["original"]["answered"])
    for k in ("answered","statuses","depths","proofs","stops"): compare(r["original"][k],r["after"][k])
    n = len(r["changes"])
    require(n>0 and set(r["changes"])<=set(r["touched"])<=set(r["eligible"]),"Invalid development coverage")
    compare(set(r["exact"]),set(r["changes"]))
    compare(2*n,r["interruptions"]["cuts"])
    compare(2*len(r["touched"]),r["safety"]["tests"])
    for k,e in r["exact"].items():
        v = r["changes"][k]["players"]
        require(2<=e["alternatives"]<=e["roots"] and e["depth"]>=6 and e["original"]!=e["selected"],
                "Missing equal option "+k)
        for player,field in (("prior","original"),(rule.LABEL,"selected")):
            compare([e[field],e["depth"],e["score"]],[v[player][j] for j in ("move","depth","score")])
        if rule==declined:
            require(move(r["changes"][k]["proposal"]) not in (e["original"],e["selected"]),
                    "Changed a book match")
        risk = v[rule.LABEL]["risks"]
        require(risk["safe"] and risk["hp"]>=0,"King exposed after development")
    compare(set(r["changes"]),set(r["opposition"]["comparisons"]))
    counts = review.count(r["opposition"]["comparisons"],rule.LABEL)
    counts["renewal"] = dict(counts["renewal"])
    compare(counts,r["opposition"]["summary"])
    require(not counts["new_loss"] and not counts["worse_hp"],"Unsafe reply to development")
    return dict(changes=n,cuts=2*n,roots=sum(e["roots"] for e in r["exact"].values()),
                extra=r["after"]["work"]-r["original"]["work"],renewal=counts)


def opening_play(rule):
    games = read(rule.GAMES)
    prior = early.ROOT/"sequences-checked.json"
    method = "play_dupre_declined_rook" if rule==declined else "play_dupre_rook_lead"
    compare([digest(prior),digest(rule.ARCHIVE),digest(code("check_dupre_sequences")),digest(code(method))],
            [games[k] for k in ("prior","fixed","verification","method")])
    base = read(prior)["arms"]["prior"]
    compare(base["prefixes"],games["prefixes"])
    compare(set(base["games"]),set(games["games"]))
    compare(set(games["comparison"]),set(games["games"]))
    result = games["results"]
    start,end = [r["prefixes"]["16/both"] for r in (base,result)]
    compare([38,608,608,0],[len(games["games"]),end["n"],end["safe"],result["policy"]])
    changes = result["checks"]["additional"]["checks"]
    require(any(v["changed"] for v in changes.values()),"The new rule never influenced a game")
    if rule==declined:
        compare(digest(code("play_dupre_rook_lead")),games["observer"])
        require(any(changes[k]["changed"] for k in games["declines"]),"No declined proposal in play")
        for k,d in games["declines"].items():
            require(d["proposal"] not in (d["original"],d["selected"]),"Book override")
            compare(d["original"]!=d["selected"],changes[k]["changed"])
            game,i = k.rsplit("/",1)
            compare(d["selected"],games["games"][game]["moves"][int(i)-1])
    return start,end


def development_checks(spec,version):
    if "development" not in spec["components"]: return {}
    fixed,combined = read(early.ARCHIVE),read(early.COMBINED)
    compare([spec["components"]["development"]["source"],digest(early.PATCH),digest(development.ORIGINAL)],
            [fixed["version"]["source"],fixed["version"]["patch"],fixed["prior"]])
    baseline = read(development.ARCHIVE)["arms"]["prior"]
    compare([digest(development.ARCHIVE),baseline["cases"],baseline["results"],fixed["links"]],
            [combined[k] for k in ("prior","inputs","control","links")])
    start,end = opening_play(early)
    result = dict(isolated=opening_choices(fixed),combined=opening_choices(combined),before=start,after=end)
    if "declined" not in spec["components"]:
        compare(version,combined["version"])
        return result
    isolated,final = read(declined.ARCHIVE),read(declined.COMBINED)
    compare([spec["components"]["declined"]["source"],fixed["version"]["source"]],
            [isolated["version"][k] for k in ("source","parent")])
    compare(version,final["version"])
    compare(combined["version"]["components"]+["declined"],version["components"])
    for previous,current in ((early.ARCHIVE,isolated),(early.COMBINED,final)):
        parent_report = read(previous)
        compare([digest(previous),digest(declined.PATCH),288,parent_report["results"],
                 parent_report["inputs"],parent_report["links"],parent_report["after"]],
                [current[k] for k in ("prior","patch","proposals","control","inputs","links","original")])
        compare(162,current["after"]["stops"]["book"])
    baseline,played = opening_play(declined)
    compare(start,baseline)
    result["declined"] = dict(isolated=opening_choices(isolated,declined),combined=opening_choices(final,declined),
                              before=end,after=played)
    return result


def searches(spec,limits):
    compare(digest(PLAN),spec["plan"])
    compare(digest(code("dupre_advanced")),spec["tool"])
    for k,v in spec["components"].items(): compare(digest(ENGINE/(SOURCES[k][0]+".json")),v["evidence"])
    results = [read(ROOT/(k+".json")) for k in NATIVE]
    root,limits_test,responses,decisions,memory = results
    header = root["header"]
    compare([spec["source"]]*6,[header["algorithm"],limits_test["source"],responses["version"],
            decisions["study"]["source"],memory["study"]["source"],limits["version"]["source"]])
    compare([digest(COMPOSITION)]*4,[header["composition"],decisions["study"]["composition"],
                                     memory["study"]["composition"],limits["version"]["composition"]])
    compare([header["binary"]]*4,[limits_test["binary"],decisions["study"]["binary"],
                                    memory["study"]["binary"],limits["version"]["binary"]])
    compare([587,57],[root["counts"][k]["n"] for k in ("regression","work")])
    for k,r in root["review"].items():
        require(not any({"unsafe","win","no search"}&set(x) for x in r["alerts"].values()),"New loss in "+k)
    compare(digest(code("guard_dupre_advanced")),limits_test["script"])
    controls = {"interruption","capacity","interaction","book","endings"}
    for role,cases in (("development",DEVELOPMENT),("declined",declined.CASES)):
        if role not in spec["components"]: continue
        controls.add(role)
        checked = limits_test["results"][role]
        compare(set(cases),set(checked))
        for k,(tag,move) in cases.items():
            r = checked[k]
            compare([tag,move,3],[r["identifier"],r["changed"],len(r["cuts"])])
    compare(controls,set(limits_test["results"]))
    compare(dict(split=32,raise_dead=16),responses["results"]["prompts"])
    compare(32,len(decisions["tests"]))
    require(not decisions["departures"],"Investigate tactical changes")
    require(not any({"unsafe","win","earlier","pawn"}&set(v) for v in memory["alerts"].values()),
            "Repetition regression")
    compare([310,32,38],[memory["summary"][k]["n"] for k in ("original","live","maximum")])
    timing = read(ROOT/"speed-checked.json")
    compare(header,timing["header"]["trial"])
    compare(114,len(timing["cases"]))
    compare(digest(ROOT/"speed.json"),timing["header"]["plan"])
    return dict(commands=root["replay"]["lines"]["commands"],speed=timing["summary"],changes={k:v["changes"]
                  for k,v in root["review"].items()},prompts=responses["results"]["prompts"],
                tests=len(decisions["tests"]),visits=memory["summary"],response_code=responses["controller"],
                confirmation=confirmation(spec,memory,limits_test),
                development=development_checks(spec,memory["study"]))


def opposition():
    baseline = read(parent.TESTED)["version"]["source"]
    outcomes = {}
    for name in OPPOSITION:
        original = ROOT/(name+"-checked.json")
        record = read(ROOT/(name+"-opposition.json"))
        compare([digest(code("review_dupre_advanced_opposition")),digest(original),baseline],
                [record[k] for k in ("method","source","opponent")])
        cases = contests(read(original),name)
        compare(cases,record["pairs"])
        result = record["report"]
        if not cases:
            compare({},result)
            outcomes[name] = dict(n=0)
            continue
        compare(set(cases),set(result["comparisons"]))
        counts = review.count(result["comparisons"],"experiment")
        counts["renewal"] = dict(counts["renewal"])
        compare(counts,result["summary"])
        compare([len(cases),0],[counts["n"],counts["new_loss"]])
        outcomes[name] = counts
    return outcomes


def defenses():
    record = read(ROOT/"defenses-checked.json")
    compare([digest(code("review_dupre_advanced_defenses")),danger.WINDOW,danger.LIMIT],
            [record[k] for k in ("script","window","limit")])
    sources = {name:ROOT/(name+"-checked.json") for name in SERIES}
    compare({k:digest(p) for k,p in sources.items()},record["inputs"])
    seen,completed = set(),set()
    for series,path in sources.items():
        data = read(path)
        if series in DUELS:
            finished = {k for k,g in data["results"]["games"].items() if g["winner"] in danger.SIDES}
            require(completed.isdisjoint(finished),"Overlapping game identifiers")
            completed.update(finished)
        for name,item in data["challenges"].items():
            key = series+"/"+name
            seen.add(key)
            row = record["alerts"][key]
            if item["result"] and not item["result"]["safe"]:
                proof = record["results"][row["test"]]
                compare([item["board"],2,danger.opposite(item["action"]["color"])],
                        [proof["board"],proof["depth"],proof["target"]])
            else: compare("",row["test"])
            if row["player"]=="advanced":
                require(row["timely"] and not row["missed"],"Incomplete Advanced turn "+key)
                compare("forced_loss",row["status"],key)
    compare(seen,set(record["alerts"]))
    compare(completed,set(record["games"]))
    before = sha(record)
    totals = danger.evaluate(record["alerts"],record["games"],record["results"])
    compare(before,sha(record))
    compare(list(map(dict,totals)),[record["danger"],record["earlier"]])
    return {k:record[k] for k in ("danger","earlier","replay")}


def coverage(record):
    games = record["results"]["games"]
    kings = read(PAIRS)["mirrors"]
    c = read(TRIAL_PLAN)["roster"]
    cases = {a+"."+b:c["first_seed"]+i*8+j for i,a in enumerate(kings) for j,b in enumerate(kings)}
    compare([64,128],[len(cases),len(games)])
    groups = record["results"]["groups"]
    total = 0
    for player in VERSIONS:
        rows = []
        for k,seed in cases.items():
            g = games[k+"-"+player]
            compare([k,seed,c["pace"],{"white":player,"black":player}],
                    [g["case"],g["seed"],g["pace"],g["players"]])
            compare(games[k+"-advanced"]["start_hash"],g["start_hash"])
            compare(g["length"],len(g["moves"]))
            require(2<=g["length"]<=c["length"] and (g["length"]==c["length"] or g["winner"]!="unfinished"),
                    "Incomplete roster opening "+k)
            rows.append(g)
        compare(64,len({g["start_hash"] for g in rows}))
        for m in ("minors","rook","repeat","back","book"):
            compare(sum(g[m] for g in rows),groups[player][m])
        n = sum(g["length"] for g in rows)
        total += n
        clock = groups[player]["clock"]
        compare(n,clock["times"]["n"])
        if player=="advanced":
            compare([n,0,0,0],[clock[m] for m in ("clean","emergency","unsupported","missed")])
            require(groups[player]["book"] and groups[player]["families"],"Entire roster left the book")
            compare(groups[player]["variations"],record["variations"])
    compare(total,record["overview"]["positions"])


def pinned_speed(release):
    record = read(gain.ARCHIVE)
    reference = read(gain.HISTORICAL)
    compare([release,digest(gain.HISTORICAL),digest(code("check_dupre_advanced_gain")),
             reference["inputs"]["build"]["binary"]],
            [record[k] for k in ("release","version","script","referee")])
    compare({s:digest(ROOT/(s+"-checked.json")) for s in gain.SERIES},record["inputs"])
    compare(set(reference["boards"]["decisions"]),set(record["history"]))
    compare(set(gain.ARMS),set(record["results"]))
    groups = reference["inputs"]["positions"]["groups"]
    for arm,result in record["results"].items():
        compare(set(record["history"]),set(result["rows"]))
        compare(33,result["trials"])
        for k,r in result["rows"].items():
            compare(record["history"][k]["events"][arm],[t["event"] for t in r["trials"]])
            compare(reference["results"]["five"]["rows"][k]["old_us"],r["old_us"])
            compare(not any(t["flags"] for t in r["trials"]),r["eligible"])
        compare({k:aggregate(v,result["rows"]) for k,v in groups.items()},result["groups"])
    return {a:v["groups"] for a,v in record["results"].items()}


def comparisons(release,profile):
    versions = dict(openings=read(parent.TESTED)["release"],advanced=release)
    summary = {}
    for name in SERIES:
        record = read(ROOT/(name+"-checked.json"))
        compare([name,versions,profile],[record["series"],record["arena"]["versions"],record["arena"]["profile"]])
        compare([digest(code(k)) for k in ("check_dupre_advanced_trials","dupre_advanced_scores","dupre_advanced_replay")],
                [record["script"],record["scores"],record["replay"]])
        compare(digest(TRIAL_PLAN),record["arena"]["plan"])
        if name in (*DUELS,"smoke"): require(record["arena"]["paired"],"Missing opponent")
        else: compare({},record["arena"]["paired"])
        if name in ("clock","opening","middles","pinned"):
            compare(dict(clock=732,opening=256,middles=576,pinned=36)[name],len(record["rows"]))
            compare(sha(record["rows"]),record["verified"])
            require(all(v["timely"] and not v["missed"] for v in record["rows"].values()
                        if v["player"]=="advanced"),"Unreliable "+name)
        if name=="middles":
            from dupre_advanced_scores import timings
            import json
            compare(json.loads(json.dumps(timings(record["rows"],middle=True))),record["results"])
        if name=="clock":
            defense = [v for v in record["rows"].values() if v["case"]==CANNON and v["player"]=="advanced"]
            compare([["b5b6",9]]*6,[[v["move"],v["depth"]] for v in defense])
        if name=="plans":
            rows = record["results"]["summary"]
            compare(6,len(rows))
            for v in rows.values():
                compare([31,31,31,27,27,15],[v[k] for k in ("setup","forecast","played","alternative","responded","valid")])
        if name in ("games","returns"):
            compare(32 if name=="games" else 56,len(record["results"]["games"]))
        if name=="mirrors":
            from dupre_advanced_scores import mirror_pairs
            games = record["results"]["games"]
            compare(mirror_pairs(read(TRIAL_PLAN),games),record["results"]["by_seed"])
            compare(sum(g["length"] for g in games.values()),record["overview"]["positions"])
            compare(dict(Counter(g["result"] for g in games.values())),
                    record["results"]["summary"]["maximum"]["results"])
        if name=="roster": coverage(record)
        summary[name] = record["overview"]
    exam = read(ROOT/"exam-checked.json")
    compare(versions,exam["versions"])
    compare(84,len(exam["tests"]))
    for pace in settings():
        row = exam["summary"]["advanced-"+pace]
        compare([21,21+row["fresh"]],[row["safe"],row["timely"]])
    return dict(overview=summary,exam=exam["summary"],opposition=opposition(),defenses=defenses(),
                archived=pinned_speed(release))


def ownership(release,controller):
    data = read(OWNERSHIP)
    compare([release,controller,digest(code("check_dupre_advanced_ownership"))],
            [data["release"],data["controller"],data["script"]])
    compare(set(settings()),set(data["results"]))
    for row in data["results"].values():
        b,h = row["book"],row["history"]
        compare([digest(BOOK),26,4,{"6":12,"5":12}],[b[k] for k in ("driver","n","executed","depths")])
        compare([digest(HISTORY),4,8,4,48],[h[k] for k in ("driver","n","executed","dropped","remembered")])
        compare(b["arena"],h["arena"])
    return dict(book=52,history=8,dropped=8,recalled=96)


def rendered_middles(release):
    desktop = read(display.ARCHIVE)
    previous = ROOT/"middles-checked.json"
    compare([release,digest(code("dupre_advanced_display")),digest(display.PLAN),
             digest(middles.ARCHIVE),digest(previous)],
            [desktop[k] for k in ("release","method","plan","boards","reference")])
    compare([288,digest(code("dupre_advanced_live"))],
            [desktop["trace"][k] for k in ("choices","script")])
    rows,blocks = desktop["rows"],desktop["groups"]
    expected = list(display.schedule(read(display.PLAN)))
    compare([k for k,_,_ in expected],list(blocks))
    tags = []
    for k,boards,options in expected:
        seal = blocks[k]["seal"]
        compare([sha(boards),sha(options)],[seal["positions"],seal["options"]])
        tags.extend(k+"/"+case+"/0" for case in options["order"])
    compare(tags,list(rows))
    summary = display.summarize(rows,display.aliases(read(previous)["rows"]))
    compare(summary,desktop["summary"])
    for s in summary.values():
        compare([144,0,0,0],[s["times"]["n"],s["late"],s["unsafe"],s["missed"]])
    return summary


def recovered(release):
    record = read(recovery.ARCHIVE)
    compare([release,digest(code("check_dupre_advanced_resume")),digest(recovery.SCRIPT)],
            [record[k] for k in ("release","script","driver")])
    cases = record["cases"]
    compare({q["id"]:sha(q) for q in recovery.jobs()},{k:r["input"] for k,r in cases.items()})
    for tag,row in cases.items():
        branch = tag.split("/")[-1]
        expected = dict(ready="worker",cancel="discarded",deadline="emergency")[branch]
        compare(["ready" if branch=="ready" else "searching",expected,1 if branch=="cancel" else 2],
                [row[k] for k in ("observed","result","submissions")])
        require(row["retry"] and row["settled"] and row["immediate"] in ("busy","idle"),"Missing retry")
        if branch=="ready": compare("idle",row["immediate"])
    compare(dict(Counter(r["immediate"] for r in cases.values())),record["immediate"])
    compare(dict(worker=4,discarded=4,emergency=4),record["results"])
    return record["results"]


def results(release,profile):
    spec = read(COMPOSITION)
    compare(configure(spec,profile["worker"],{k:v["depth"] for k,v in settings().items()}),profile)
    limits = read(LIMITS)
    desktop = compare_runs(*(read(p) for p in SCENES),read(INVALID),limits,release)
    desktop["middles"] = rendered_middles(release)
    desktop["recovery"] = recovered(release)
    native = searches(spec,limits)
    desktop["state"] = ownership(release,native["response_code"])
    return dict(desktop=desktop,native=native,play=comparisons(release,profile))


def certify(godot,package,out):
    require(not out.exists(),"Write a fresh receipt")
    data = validate(package,godot)
    with TemporaryDirectory() as tmp:
        restore(Path(tmp)/"checkout")
        compare(data["controller"],stage(Path(tmp)/"controller",data["tested"]))
    earned = results(package.name,data["tested"])
    compare(data["controller"],earned["native"]["response_code"])
    record = dict(release=package.name,version=data["tested"],rules=data["rules"],worker=data["files"][LIB],
                  godot=data["godot"],evidence=evidence(),measured=earned)
    save(out,record)
    return record


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("godot","package","out"): parser.add_argument("--"+key,type=Path,required=True)
    args = parser.parse_args()
    print(certify(args.godot.resolve(),args.package.resolve(),args.out.resolve())["release"])

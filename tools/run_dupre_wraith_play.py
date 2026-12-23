"""Check complete offline Wraith decisions against wide root windows and Godot."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_mixed import overlapping, pinned, positions
from dupre_native_coverage import complete, early_win, notation, request
from dupre_native_depth import compare_bounds, run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith import PACKED, walk
from dupre_wraith_frontier import fixtures
from dupre_wraith_play import ARMS, PREVIOUS, ROOT, build, defenses
from run_dupre_native_search import group
from run_dupre_wraith_frontier import primary, sources as previous_sources

ARCHIVE = ROOT/"checks.json"
ORACLE = "res://"+str(ROOT/"oracle.gd")


def sources():
    files = [PREVIOUS, ROOT/"play.patch", ROOT/"oracle.gd"]
    files += [Path("tools")/f for f in ("dupre_wraith_play.py","run_dupre_wraith_play.py",
              "dupre_native_coverage.py","dupre_native_depth.py","dupre_depth_ladder.gd",
              "dupre_native/rules.gd","dupre_mixed.py","dupre_supplement.py")]
    return {str(p):digest(p) for p in files}


def bare(move):
    return {k:v for k,v in move.items() if k not in ("color","promotion")}


def scores(table):
    """A root represents its best promotion. Discard order, never a route."""
    values = {}
    for row in table:
        key = sha(bare(row["action"]))
        require(key not in values and row["bound"]=="exact","Duplicate or inexact root")
        values[key] = int(row["value"])
    return values


def pair(exe,tasks):
    ordered = run_search(exe,tasks)
    exact = run_search(exe,[dict(t,exact=True) for t in tasks])
    equal = 0
    for t,s,e in zip(tasks,ordered,exact):
        for r in (s,e):
            require(complete(r,t["depth"]) or early_win(r),"Incomplete "+t["id"])
            require(not r["assumptions"]["samples"] and not r["extension"]["random"],"Chance")
            compare(r["iterations"][-1]["line"],r["line"])
            compare(r["iterations"][-1]["score"],r["value"])
            compare(r["depth"],len(r["tables"]))
        equal += compare_bounds(s,e)
        for a,b in zip(s["iterations"],e["iterations"]):
            compare(a["line"],b["line"],t["id"])
            compare(a["score"],b["score"])
            require(len(a["line"])<=a["depth"] or
                    (a["depth"]>=3 and len(a["line"])==a["depth"]+1 and
                     abs(a["score"])==1000000-len(a["line"])),"Extra nonterminal action")
    return ordered,exact,equal


def summarize(s):
    return dict(depth=s["depth"],score=int(s["value"]),line=list(map(notation,s["line"])),
                work=s["resolutions"],verification=s["verification"],extension=s["extension"]["resolutions"],
                policy=s["policy_choices"],promotions=s["promotion_work"]["choices"]-s["policy_choices"])


def panel(out,tasks,truth):
    """Run the small boards before the pack. Isolate the filter, then the two order changes."""
    arms = {}
    tables = {}
    decisions = {}
    for name in ARMS:
        print(name,len(tasks),"positions",flush=True)
        results,full,equal = pair(out/name/"checks",tasks)
        if name=="old": baseline = results
        current = {}
        for t,s,e in zip(tasks,results,full):
            k = t["id"]
            decisions.setdefault(k,{})[name] = [s["resolutions"],int(s["value"]),notation(s["line"][0])]
            current[k] = [scores(tab) for tab in e["tables"]]
            if k in truth:
                row = truth[k]
                actions = [sha(bare(a)) for a in row["legal"]]
                for table in current[k]: compare(sorted(actions),sorted(table),k)
                # A winning primary with no pending choice must be verified by
                # resolution, even if a different action had the same score.
                require(early_win(s)==bool(row["wins"]),"Early win mismatch "+k)
                if early_win(s):
                    i = actions.index(sha(bare(s["line"][0])))
                    require(i in row["wins"] and i not in row["prompts"],"Unsettled win "+k)
        if name in ("simple","hints"):
            compare(tables["filter"],current,name)
        tables[name] = current
        arms[name] = dict(ordered=sha(results),exact=sha(full),ties=equal,
            roots=sum(len(tab) for tabs in current.values() for tab in tabs),
            work=sum(s["resolutions"] for s in results),wide_work=sum(e["resolutions"] for e in full),
            extension=sum(s["extension"]["resolutions"] for s in results),
            wins=sum(early_win(s) for s in results))
    changed = {}
    for k,tabs in tables["filter"].items():
        for depth,(a,b) in enumerate(zip(tables["old"][k],tabs),1):
            compare(sorted(a),sorted(b))
            if a!=b: changed.setdefault(k,{})[str(depth)] = sum(a[i]!=b[i] for i in a)
    for t,s,b in zip(tasks,results,baseline):
        k = t["id"]
        decisions[k] = dict(summarize(s),comparison=decisions[k])
        if k in PACKED or k in changed:
            decisions[k]["iterations"] = [[int(i["score"]),notation(i["line"][0])] for i in s["iterations"]]
            decisions[k]["before"] = [[int(i["score"]),notation(i["line"][0])] for i in b["iterations"]]
    stats = dict(arms=arms,changed=changed,decisions=decisions,inputs=sha(tasks))
    return stats,results,full,baseline


def regression(out,boards,small):
    previous = read(PREVIOUS)["regression"]
    exe = out/"hints/checks"
    old = out/"guarded/checks"
    tasks = [request(k,r["position"],5,840) for k,r in boards.items()]
    before,after = run_search(old,tasks),run_search(exe,tasks)
    compare(previous["decisions"],sha(before))
    for t,s,r in zip(tasks,before,after):
        if t["id"] in PACKED:
            require(s["status"]=="unsupported" and r["status"]!="unsupported","Wraith boundary")
        else:
            compare(s,r,t["id"])
    unsupported = [t["id"] for t,s in zip(tasks,after) if s["status"]=="unsupported"]
    require("charge48" in unsupported and "win44" in unsupported,"Minotaur accepted")
    compare([{"status":"unsupported"}]*len(small),run_search(old,small))

    mixed = [request(k,p) for k,p in {**positions(),**overlapping()}.items()]
    limited = [request(t["id"],t["position"],1,work=n) for t in pinned() for n in range(1,5)]
    stats = {name:sha(run_search(exe,batch)) for name,batch in
             (("ordered",mixed),("exact",[dict(t,exact=True) for t in mixed]),("limits",limited))}
    compare(previous["mixed"],stats)
    return dict(unchanged=len(tasks)-len(PACKED),unsupported=unsupported,guarded=len(small),
                packed=sha(after),mixed=stats)


def prompts(rows,decisions):
    # The unrestricted rules transcript explores every option, including
    # answers that the search can only assume. Check those separately.
    report = {}
    for r in rows:
        k = r["id"]
        if not k.startswith(("promotion.","split.")): continue
        actor = r["initial"]["position"]["current_turn"]
        require(all(t["status"]=="pending" for t in r["roots"]),"Missing choice")
        leaves = [t for t in walk(r["roots"]) if t["status"]=="completed"]
        require(leaves and all(t["state"]["position"]["battle"]["result"]==actor for t in leaves),
                "Prompt has an escape "+k)
        s = decisions[k]
        require(s["depth"]==3 and s["score"]==999999,"Unresolved prompt "+k)
        if k.startswith("promotion."):
            compare(("none",12,0),(s["verification"],s["promotions"],s["policy"]))
        else:
            compare(("rejected",0,30),(s["verification"],s["promotions"],s["policy"]))
        report[k] = dict(primaries=len(r["roots"]),continuations=len(leaves))
    return report


def proof(godot,out,tasks,exact,baseline):
    positions = defenses()
    cases = [dict(id=k,position=p,horizon=2 if k.startswith("escape.") else 4)
             for k,p in positions.items()]
    truth = group(godot,out/"defend",cases,ORACLE)
    controls = [t for t in tasks if t["id"] in positions]
    plain = run_search(out/"hints/checks",[dict(t,witness=False) for t in controls])
    results = {}
    for t,ref,off in zip(cases,truth,plain):
        k,h = t["id"],t["horizon"]
        i = next(i for i,r in enumerate(tasks) if r["id"]==k)
        wide = exact[i]
        moves = {sha(bare(a["move"])):a["score"] for a in ref["roots"]}
        compare(moves,scores(wide["tables"][h-1]),k)
        # For the delayed shot only, compare the one-action win check with
        # a full extra ply. Static material scores at different depths can
        # differ. Every losing first move must already be identified.
        if h==4:
            screen = scores(wide["tables"][2])
            compare({k:v for k,v in moves.items() if v < -999990},
                    {k:v for k,v in screen.items() if v < -999990})
        def outcome(it):
            return moves[sha(bare(it["line"][0]))]
        def first_safe(s):
            return next(a["depth"] for a in s["iterations"] if outcome(a)>-999990)
        prior,unfiltered,enabled = map(first_safe,(baseline[i],off,wide))
        compare((h,h,h if h==2 else h-1),(prior,unfiltered,enabled),k)
        require(all(outcome(a)>-999990 for a in wide["iterations"][enabled-1:]),"Defense lost "+k)
        results[k] = dict(horizon=h,work=ref["work"],old=prior,off=unfiltered,enabled=enabled,
            scores={notation(a["move"]):a["score"] for a in ref["roots"]},
            moves=[notation(a["line"][0]) for a in wide["iterations"]],
            prior=[notation(a["line"][0]) for a in baseline[i]["iterations"]])
    return results


def queen(godot,out,row,decision):
    # The continuation in a five-ply forecast gives White four plies.
    # Let White start again, with a fresh budget and a fifth ply.
    move = decision["line"][0]
    child, = [r for r in row["roots"] if bare(r["command"]["action"])==bare(move)]
    require(child["status"]=="completed","Interrupted Wraith 42 decision")
    pos = child["state"]["position"]
    task = request("reply",pos,5)
    check = dict(id="reply",position=row["initial"]["position"],reply=move)
    ref, = group(godot,out/"reply",[check],ORACLE)
    replies = ref["replies"]
    compare(child["state"]["legal"],[r["move"] for r in replies])
    require(replies and all(r["answers"]>0 and not r["losses"] for r in replies),"Immediate loss")
    takes = [r["move"] for r in replies if r["captures"]]
    ordered,full,_ = pair(out/"hints/checks",[task])
    s,e = ordered[0],full[0]
    compare(decision["line"][1:],s["iterations"][3]["line"])
    compare(-decision["value"],s["iterations"][3]["score"])
    routes = sorted(sha(bare(a)) for a in child["state"]["legal"])
    report = dict(queen=ref["queen"],replies=len(replies),distinct=len(set(routes)),outcomes=sum(r["answers"] for r in replies),
        losses=sum(r["losses"] for r in replies),captures=list(map(notation,takes)),
        transcript=sha(ref),search=sha([s,e]),fresh=summarize(s),forecasts=[])
    for it,tab in zip(s["iterations"],e["tables"]):
        # Quarterly grants can expose the same command twice. Preserve
        # multiplicity in the search and check both scores and promotions.
        compare(routes,sorted(sha(bare(r["action"])) for r in tab))
        unique = {}
        for row in tab:
            key = sha(bare(row["action"]))
            compare(unique.setdefault(key,row),row)
        values = scores(unique.values())
        report["forecasts"].append(dict(score=int(it["score"]),line=list(map(notation,it["line"])),
            captures={notation(a):values[sha(bare(a))] for a in takes}))
    return report,task,s


def replay(godot,out,tasks,results):
    # Use the actual actor after every pass and the core's policy for each
    # unsearched choice. Check every iteration, including terminal distance.
    batch = []
    expected = []
    for t,s in zip(tasks,results):
        for it in s["iterations"]:
            batch.append(dict(id=t["id"]+"/"+str(it["depth"]),position=t["position"],moves=it["line"]))
            expected.append(it["score"])
    rows = group(godot,out/"lines",batch,ORACLE)
    details = {}
    answers = Counter()
    retained = passes = 0
    for r,score,q in zip(rows,expected,batch):
        compare(int(score),r["score"],r["id"])
        compare(len(q["moves"]),len(r["turns"]))
        turns = r["turns"]
        for a,b in zip(turns,turns[1:]): retained += a["actor"]==b["actor"]
        passes += sum(t["passes"] for t in turns)
        for t in turns:
            for a in t["answers"]:
                answers[("searched" if a["searched"] else "policy")+"/"+a["kind"]] += 1
        k = r["id"].rsplit("/",1)[0]
        if k.startswith(("passes.","pass_","promotion.","split.","impact.","contact.")) or k in PACKED or k=="reply":
            details[k] = r
    return dict(iterations=len(rows),actions=sum(len(r["turns"]) for r in rows),retained=retained,
                answers=dict(answers),passes=passes,transcript=sha(rows),examples=details)


def check(godot,out,builds,boards,rows):
    data = dict(sources=sources(),build=builds)
    prior = read(PREVIOUS)
    compare(prior["sources"],previous_sources())
    compare(prior["roots"]["inputs"],sha([r["initial"]["position"] for r in rows]))
    compare(prior["roots"]["oracle"],sha([primary(r) for r in rows]))
    truth = {r["id"]:primary(r) for r in rows}
    public = {r["id"]:r["initial"]["position"] for r in rows}
    compare(118,len(public))
    small = [request(k,p,3) for k,p in public.items() if k.removesuffix("_due") not in PACKED]
    packed = [request(k,public[k]) for k in PACKED]
    shifted = [request(k+"_due",public[k+"_due"]) for k in PACKED]
    extra = [request(k,p) for k,p in defenses().items()]
    data["regression"] = regression(out,boards,small+packed+shifted+extra)
    small += extra + [request(k,p) for k,p in overlapping().items()]
    data["small"],s,exact,before = panel(out,small,truth)
    data["prompts"] = prompts(rows,data["small"]["decisions"])
    data["proof"] = proof(godot,out,small,exact,before)
    print("Small controls and exhaustive defenses verified",flush=True)
    data["packed"],p,_,_ = panel(out,packed,truth)
    data["shifted"],d,_,_ = panel(out,shifted,truth)
    # Sanitize the entire small suite plus the first three iterations on
    # denser positions. The same full-depth runs above use optimized code.
    checks = small+[dict(t,depth=3) for t in packed+shifted]
    control = s+run_search(out/"hints/checks",checks[len(s):])
    compare(control,run_search(out/"sanitized",checks))
    data["sanitized"] = dict(requests=len(checks),transcript=sha(control))
    index = next(i for i,t in enumerate(packed) if t["id"]=="wraith42")
    board = next(r for r in rows if r["id"]=="wraith42")
    data["safety"],task,reply = queen(godot,out,board,p[index])
    data["lines"] = replay(godot,out,small+packed+shifted+[task],s+p+d+[reply])
    compare(data["sources"],sources())
    save(out/"checks.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print("Wraith decisions, regression checks and Godot replays passed",flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use a new temporary directory")
    folder.mkdir()
    engine = str(args.godot.resolve())
    compiled = build(folder)
    base,a,b,c = fixtures(engine,folder)
    check(engine,folder,compiled,base,a+b+c)

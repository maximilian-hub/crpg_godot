"""Check the standalone Wraith player at work and clock boundaries."""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import early_win, notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_limits import ROOT, PREVIOUS, boundaries, build, oracle, positions
from dupre_wraith_play import defenses
from probe_dupre_wraith_stops import ARCHIVE as STOPS, sweep
from run_dupre_native_coverage import inventory
from run_dupre_wraith_play import bare, sources as play_sources

ARCHIVE = ROOT/"checks.json"


def sources():
    files = [PREVIOUS, STOPS, ROOT/"tick.patch", ROOT/"oracle.gd"]
    files += [Path("tools")/f for f in ("dupre_wraith_limits.py","run_dupre_wraith_limits.py",
        "probe_dupre_wraith_stops.py","dupre_native/depth/proof.gd","dupre_native/slime/oracle.gd",
        "dupre_native/worker/cpu.gd","dupre_previous_defense_audit.gd")]
    return {str(f):digest(f) for f in files}


def selected(truth,move):
    # An emergency primary can leave promotion to the CPU's queen default.
    # Match the full route, including each intermediate landing.
    choices = [p for p in truth["plans"] if bare(p["move"])==bare(move)]
    if "promotion" not in move and any("promotion" in p["move"] for p in choices):
        move = dict(move,promotion="queen")
    matches = [p for p in choices if p["move"]==move]
    require(len(matches)==1,"Missing or ambiguous plan on "+truth["id"])
    return matches[0]


def grade(s,base,truth):
    """Check legality, accounting and claims independently of tactical safety."""
    name = truth["id"]
    require(s["status"]!="unsupported" and s["line"],"Missing decision "+name)
    move = s["line"][0]
    choice = selected(truth,move)
    d = s["depth"]
    compare(base["iterations"][:d],s["iterations"],name)
    compare(d,len(s["iterations"]))
    require(s["verification"] in ("won","none","rejected"),"Invalid verification")
    compare(s["attempted"],len(s["tables"]))
    require(d<=s["attempted"]<=min(d+1,5),"Unexpected attempt "+name)
    for i,table in enumerate(s["tables"]):
        expected = base["tables"][i]
        compare(expected if i<d else expected[:len(table)],table,name)
    compare(s["root_rows"],base["tables"][d-1] if d else [])
    calls = s["resolutions"]
    promo = s["promotion_work"]
    require(0<=s["policy_choices"]<=promo["choices"]<=calls and
            promo["choices"]-s["policy_choices"]+promo["pruned"]<=4*promo["prompts"],
            "Choice budget "+name)
    e = s["extension"]
    compare(e["resolutions"],e["wins"]+e["nonwins"]+e["pending"])
    require(e["resolutions"]+promo["choices"]<=calls and not s["assumptions"]["samples"],
            "Unexpected work "+name)
    if s["verification"]=="won":
        require(early_win(s) and choice["direct"] and not choice["pending"] and
                calls==s["iterations"][0]["resolutions"]+1,"Unproved win "+name)
    if s["status"]=="completed":
        compare(base,s,name)
    else:
        require(s["stop"] in ("clock","work") and d<5,"Missing stop "+name)
        if d: require(calls>=s["iterations"][-1]["resolutions"],"Unpaid iteration "+name)
        require(calls<=base["resolutions"],"Excess work "+name)
        if s["status"]=="last_completed":
            require(d>0 and s["line"]==s["iterations"][-1]["line"] and
                    s["value"]==s["iterations"][-1]["score"],"Unfinished iteration "+name)
        else:
            require(s["value"] is None and len(s["line"])==1,"Scored an incomplete result "+name)
            if s["status"]=="partial_comparison":
                pair = s["pair"]
                a,b = pair["prior"],pair["alternative"]
                require(pair["depth"]==d+1==s["attempted"] and d>=2 and
                        pair["completed_roots"]==len(s["tables"][-1]),"Wrong comparison depth")
                compare(a["action"],s["iterations"][-1]["line"][0])
                compare(b["action"],move)
                require(a in s["tables"][-1] and b in s["tables"][-1] and
                        a["bound"]==b["bound"]=="exact" and a["value"]<b["value"] and
                        not any(v["root"]==move for v in s["vetoes"]),"Unproved alternative "+name)
            else:
                require(d<=1 and s["status"] in ("unverified_fallback","all_refuted"),
                        "Bad fallback "+name)
                if not d: require("promotion" not in move,"Leaked tentative promotion")
    compare("pair" in s,s["status"]=="partial_comparison")
    return choice


def guard(exe,boards,truth):
    tasks = [request(k,boards[k]["position"],5,w,ms) for k in ("charge48","win44")
             for w,ms in ((-1,-1),(0,-1),(-1,0),(0,0))]
    compare([dict(status="unsupported")]*len(tasks),run_search(exe,tasks))
    late = {}
    for k,p in boundaries().items():
        events = truth[k]["events"]
        compare("split",truth[k]["kind"])
        require(truth[k]["owner"]!=p["current_turn"] and
                events.index("turn_passed")<events.index("arc_mortar_impact")<events.index("reaction_queued"),
                "Missing pass-entry reaction")
        batch = [request(k,p,d,n) for d,n in ((1,-1),(5,1),(5,2),(5,3),(2,-1),(5,-1))]
        one,first,second,*invalid = run_search(exe,batch)
        require(one["status"]=="completed" and one["depth"]==one["resolutions"]==1,"Invalid root")
        for work,r in enumerate((first,second),1):
            compare(one["iterations"],r["iterations"])
            compare(one["line"],r["line"])
            compare(("last_completed","work",work),(r["status"],r["stop"],r["resolutions"]))
        compare([dict(status="unsupported")]*3,invalid)
        late[k] = dict(owner=truth[k]["owner"],first=notation(one["line"][0]),checks=sha([one,first,second,*invalid]))
    return dict(minotaur=len(tasks),late=late)


def record(trials,results,baseline,truth):
    """No grade for elapsed speed. Count forced losses separately from illegal plans."""
    status,depth,unsafe = Counter(),Counter(),Counter()
    verified = direct = 0
    compare(len(trials),len(results))
    for t,s in zip(trials,results):
        k = t["id"]
        row = grade(s,baseline[k],truth[k])
        if t["work"]>=0:
            require(s["resolutions"]<=t["work"],"Work overrun "+k)
            if s["stop"]=="work": compare(t["work"],s["resolutions"])
        else:
            require(s["stop"]!="work","Unexpected work stop")
        if s["stop"]=="clock": require(t["ms"]>=0,"Unexpected clock")
        if t["ms"]==0: compare("clock",s["stop"])
        if not row["safe"]: unsafe[k] += 1
        direct += row["direct"]
        verified += early_win(s)
        status[s["status"]] += 1
        depth[str(s["depth"])] += 1
    return dict(count=len(trials),status=dict(status),depth=dict(depth),unsafe=dict(unsafe),
                direct=direct,verified=verified,transcript=sha(results))


def fixed(out,panel,base,truth):
    exe = out/"checks"
    trial = [request(k,p,work=0) for k,p in panel.items()]
    empty = run_search(exe,trial)
    expired = [dict(t,work=-1,ms=0) for t in trial]
    late = run_search(exe,expired)
    compare(late,run_search(exe,[dict(t,ms=0) for t in trial]))
    for a,b in zip(empty,late):
        compare(("work","clock"),(a["stop"],b["stop"]))
        for s in (a,b):
            compare(("unverified_fallback",0,0,None,[]),
                    (s["status"],s["resolutions"],s["depth"],s["value"],s["root_rows"]))
        compare(a["line"],b["line"])
    report = dict(zero=record(trial,empty,base,truth),expired=record(expired,late,base,truth))
    compare(report["zero"]["unsafe"],report["expired"]["unsafe"])

    # Preserve the previously recorded defense transitions byte for byte.
    info = read(PREVIOUS)
    saved = {k:sweep(exe,request(k,p),info["proof"][k]) for k,p in defenses().items()}
    compare(read(STOPS)["cases"],saved)
    report["defenses"] = sha(saved)

    # Check the commit boundary on every board and every work count in
    # the direct wins and selected promotion and reaction sequences.
    requests = []
    stops = {}
    for k,p in panel.items():
        s = base[k]
        first = s["iterations"][0]["resolutions"]
        work = {0,1,first-1,first,first+1,840}
        if early_win(s) or k.startswith(("promotion.","split.","impact.")):
            work.update(range(s["resolutions"]+1))
        elif k.startswith(("release.","raise_entry.","pass_raise.","pass_split.","promote_")):
            work.update(range(first+2))
        requests.extend(request(k,p,work=n) for n in sorted(work))
    results = run_search(exe,requests)
    compare(results,run_search(exe,requests[::-1])[::-1])
    for i in range(0,len(requests),96):
        compare(results[i:i+96],run_search(out/"sanitized",requests[i:i+96]))
    for t,s in zip(requests,results):
        k,w = t["id"],t["work"]
        b = base[k]
        compare(min(w,b["resolutions"]),s["resolutions"],k)
        compare(sum(i["resolutions"]<=w for i in b["iterations"]),s["depth"],k)
        compare("work" if w<b["resolutions"] else "",s["stop"],k)
        compare(early_win(b) and w>=b["resolutions"],early_win(s),k)
        if k.startswith(("promotion.","split.","impact.")): stops.setdefault(k,{})[w] = s
    report["work"] = record(requests,results,base,truth)
    report["answers"] = {}
    for k,sequence in stops.items():
        if k.startswith("promotion."):
            for w in range(6):
                r = sequence[w]
                compare(max(0,w-1),r["promotion_work"]["choices"])
                compare(w==5,"promotion" in r["line"][0])
                compare("none",r["verification"])
        elif k.startswith("split."):
            other = "black" if k.endswith("white") else "white"
            for w in range(16):
                r = sequence[w]
                # Assumptions count options considered, including the one
                # pending at interruption. Only a resolution charges an answer.
                compare(w-(w+2)//3,r["policy_choices"])
                compare({other+"/split":w-w//3} if w else {},r["assumptions"]["choices"])
                compare("none",r["verification"])
            compare("rejected",sequence[16]["verification"])
        else:
            for w in range(1,6):
                compare(w-1,sequence[w]["policy_choices"])
                compare(int(w==5),sequence[w]["depth"])
        report["answers"][k] = dict(first=base[k]["iterations"][0]["resolutions"],
            first_answers=sequence[base[k]["iterations"][0]["resolutions"]]["promotion_work"]["choices"],
            last=base[k]["verification"],policy=base[k]["policy_choices"])
    return report


def ticks(out,panel,base,truth):
    """Expire at every clock read. The ordinary build supplies complete results."""
    work = {}
    for k,p in panel.items():
        if early_win(base[k]) or k.startswith(("promotion.","split.")):
            work[k] = request(k,p)
        elif k.startswith(("escape.","delay.","impact.","engulf_loss.")):
            work[k] = request(k,p,3 if k.startswith("delay.") else 2)
    references = run_search(out/"checks",list(work.values()))
    reports = {}
    for (k,t),reference in zip(work.items(),references):
        results = []
        # The limit is synthetic. Never combine these with wall times.
        for start in range(0,4096,64):
            block = [dict(t,ms=i) for i in range(start,start+64)]
            for s in run_search(out/"tick/checks",block):
                results.append(s)
                if s["status"]=="completed": break
                compare("clock",s["stop"])
            if results[-1]["status"]=="completed": break
        compare(reference,results[-1],k)
        transitions = []
        for n,s in enumerate(results):
            plan = grade(s,reference,truth[k])
            state = [s["depth"],s["status"],s["verification"],notation(s["line"][0]),plan["safe"]]
            if not transitions or transitions[-1][1:]!=state: transitions.append([n,*state])
        if early_win(reference):
            compare(["none","rejected","won"],[s["verification"] for s in results[-3:]])
            require(all(s["status"]!="completed" for s in results[:-1]),"Early verification "+k)
        reports[k] = dict(stops=len(results)-1,changes=transitions,transcript=sha(results))
    return reports


def exposed(out,panel,base,truth):
    """Look for safety regressions as well as saves at every small work limit."""
    report = {}
    for k,p in panel.items():
        plans = truth[k]["plans"]
        if all(a["safe"] for a in plans): continue
        require(any(a["safe"] for a in plans),"No safe move on "+k)
        reference = base[k]
        h = 3 if k.startswith("delay.") else 2
        last = reference["iterations"][min(h,reference["depth"])-1]["resolutions"]
        if early_win(reference): last += 1
        changes = []
        for start in range(0,last+2,32):
            trials = [request(k,p,work=w) for w in range(start,min(start+32,last+2))]
            block = run_search(out/"checks",trials)
            compare(block,run_search(out/"checks",trials[::-1])[::-1])
            for t,s in zip(trials,block):
                plan = grade(s,reference,truth[k])
                result = [s["depth"],s["status"],notation(s["line"][0]),plan["safe"]]
                if not changes or result!=changes[-1][1:]: changes.append([t["work"],*result])
        report[k] = dict(limits=last+2,changes=changes)
    return report


def timed(out,panel,base,truth,reverse):
    """Real steady clock only. Keep actual observations out of deterministic checks."""
    exe = out/"checks"
    keys = list(panel)
    budgets = (1,5,25,100)
    if reverse:
        keys.reverse()
        budgets = budgets[::-1]
    stats = {}
    for ms in budgets:
        batch = [request(k,panel[k],ms=ms) for k in keys]
        rows = run_search(exe,batch)
        stats[str(ms)] = record(batch,rows,base,truth)
        stats[str(ms)]["clock"] = sum(r["stop"]=="clock" for r in rows)
        stats[str(ms)]["risks"] = [[t["id"],r["status"],r["depth"],r["resolutions"],notation(r["line"][0])]
            for t,r in zip(batch,rows) if t["id"] in stats[str(ms)]["unsafe"]]
    # Concentrate on positions known to lose at some short work limits.
    focus = [k for k in keys if k.startswith(("escape.","delay.","engulf_loss."))]
    trials = [request(k,panel[k],ms=1) for i in range(50) for k in focus[i%len(focus):]+focus[:i%len(focus)]]
    results = run_search(exe,trials)
    stats["focus"] = record(trials,results,base,truth)
    stats["focus"]["clock"] = sum(r["stop"]=="clock" for r in results)
    stats["focus"]["min_work"] = {k:min(r["resolutions"] for t,r in zip(trials,results) if t["id"]==k) for k in focus}
    return stats


def references(panel,base,truth):
    old = read(PREVIOUS)
    compare(old["sources"],play_sources())
    cases = {k:v for name in ("small","packed","shifted") for k,v in old[name]["decisions"].items()}
    compare(sorted(cases),sorted(panel))
    report = {}
    for k in panel:
        s = base[k]
        row = cases[k]
        ref = truth[k]
        require(early_win(s) or s["status"]=="completed" and s["depth"]==5,"Incomplete "+k)
        it = s["iterations"][row["depth"]-1]
        compare((row["score"],row["line"]),(int(it["score"]),list(map(notation,it["line"]))),k)
        compare(any(a["direct"] for a in ref["plans"]),early_win(s))
        if k in old["proof"]:
            scores = old["proof"][k]["scores"]
            compare({m:v>-999990 for m,v in scores.items()},
                    {notation(p["move"]):p["safe"] for p in ref["plans"]})
        require(grade(s,s,ref)["safe"],"Unsafe unrestricted search "+k)
        if early_win(s): compare(row["work"],s["resolutions"])
        bad = [notation(p["move"]) for p in ref["plans"] if not p["safe"]]
        if bad: report[k] = bad
    rows = [truth[k] for k in panel]
    return dict(inputs=sha(panel),oracle=sha(truth),full=sha(base),boards=len(panel),
        work=sum(r["work"] for r in rows),plans=sum(len(r["plans"]) for r in rows),
        direct=sum(early_win(s) for s in base.values()),losses=report,
        stress={k:[i["resolutions"] for i in s["iterations"]] for k,s in base.items()
                if s["resolutions"]>1000000})


def check(out,compiled,boards,panel,rows):
    data = dict(build=compiled,sources=sources())
    truth = {r["id"]:r for r in rows}
    tasks = [request(k,p) for k,p in panel.items()]
    base = dict(zip(panel,run_search(out/"checks",tasks)))
    data["reference"] = references(panel,base,truth)
    print("Unrestricted searches and independent survival checks matched",flush=True)
    data["guard"] = guard(out/"checks",boards,truth)
    compare(data["guard"],guard(out/"sanitized",boards,truth))
    data["fixed"] = fixed(out,panel,base,truth)
    print("Work limits and sanitizer checks passed",flush=True)
    data["ticks"] = ticks(out,panel,base,truth)
    print("Artificial clock stops matched",flush=True)
    data["exposed"] = exposed(out,panel,base,truth)
    compare(data["sources"],sources())
    save(out/"checks.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    print("All deterministic clock stops and risk sweeps checked",flush=True)
    # Fresh timing is not expected to match an earlier observation.
    batches = [timed(out,panel,base,truth,reverse) for reverse in (False,True)]
    save(out/"deadlines.json",dict(checks=sha(data),batches=batches))
    for batch in batches:
        for label,r in batch.items():
            print(label,r["count"],"decisions,",r["clock"],"clock stops,",r["unsafe"],"unsafe")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use a new temporary directory")
    folder.mkdir()
    engine = str(args.godot.resolve())
    builds = build(folder)
    public = {r["id"]:r for r in inventory(engine,folder)[0]}
    cases = positions(public)
    evidence = oracle(engine,folder,cases)
    check(folder,builds,public,cases,evidence)

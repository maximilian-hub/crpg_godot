"""Ask which player could force the observed finish, including each prompt owner."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import PLAN,analyze,layout,verify
from check_dupre_endings import decode
from check_dupre_native import compare
from dupre_grants import name
from dupre_proofs import goal,propose
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore,series
from prove_dupre_pairs import ARCHIVE as PRIOR,BASE,change,opposite

ARCHIVE = PLAN.parent/"resistance-checked.json"
LIMITS = (2_000_000,10_000_000)


def controls():
    tests,expected = {},{}
    # Exact 3- and 4-primary distances. Give the strong and the weak
    # side the move. Test both sides of the horizon in both colors.
    for key,d in ((8846,3),(9871,4)):
        for dark in (False,True):
            p = decode(key,dark)
            for horizon in (d-1,d):
                k = f"{key}/{int(dark)}/{horizon}"
                tests[k] = goal(p,"black" if dark else "white",True,horizon)
                expected[k] = "won" if horizon==d else "survives"
    return tests,expected


def check_controls(godot,finder,trial,out,endings):
    tests,expected = controls()
    for k,q in endings.items():
        tests[k] = q
        expected[k] = "won"
    candidates = analyze(trial/"analysis",tests)
    compare(candidates,analyze(trial/"instrumented",tests))
    compare(expected,{k:r["status"] for k,r in candidates.items()})
    other = {k:(q if expected[k]=="won" else goal(q["position"],opposite(q["side"]),False,q["depth"]))
             for k,q in tests.items()}
    first = propose(finder,other)
    require(all(r["status"]=="candidate" for r in first.values()),"Unconfirmed prior verdict")
    with TemporaryDirectory(dir=out) as folder:
        proofs = verify(godot,Path(folder)/"controls",tests,candidates)
    stops = {}
    for k,q in tests.items():
        total = candidates[k]["work"]
        require(total>0,"Unplayed reference")
        for n in sorted({0,total-1,total}): stops[k+"/"+str(n)] = dict(q,limit=n)
    rows = analyze(trial/"analysis",stops)
    compare(rows,analyze(trial/"instrumented",stops))
    for k,r in rows.items():
        wanted = candidates[k.rsplit("/",1)[0]]
        n = stops[k]["limit"]
        compare(wanted if n==wanted["work"] else dict(work=n,status="limit",tokens=[]),r)
    return dict(status=dict(Counter(expected.values())),cases=sha(tests),proofs=sha(proofs),
                agreement=sha(first),interrupts=len(stops),results=sha(rows))


def agenda(record,turns):
    """Use primary numbers, including retained turns. Do not assume alternating actors."""
    rows = {v["n"]:v for v in record["cases"].values() if "finish" in v["why"]}
    first,end = min(rows),len(turns)
    compare(list(range(first,end+1)),sorted(rows))
    winner = turns[-1]["settled"]["battle"]["result"]
    prior = {n:record["verdicts"][r["before"]]["status"] for n,r in rows.items()}
    require(all(v in ("won","open") for v in prior.values()),"Unexpected baseline verdict")
    if "open" not in prior.values():
        earlier = [n for n in range(1,first) if turns[n-1]["played"]["color"]==opposite(winner)]
        require(earlier,"No earlier defense")
        for n in range(max(earlier),first): prior[n] = "new"
    return dict(sorted(prior.items()))


def query(turns,n):
    p = turns[n-2]["settled"]
    target = turns[-1]["settled"]["battle"]["result"]
    moves = [v["played"] for v in turns[n-1:]]
    require(n>1 and not p["battle"]["over"],"Bad game index")
    compare(p["current_turn"],moves[0]["color"])
    return goal(p,target,True,len(moves),guide=moves,limit=LIMITS[0])


def check(godot,trial,out,key,q):
    attempts = []
    for limit in LIMITS:
        job = dict(q,limit=limit)
        r = analyze(trial/"analysis",{key:job})[key]
        attempts.append(dict(limit=limit,status=r["status"],work=r["work"]))
        if r["status"]!="limit": break
    result = dict(status="open",question=sha(q),attempts=attempts)
    count = sum(max(1,-v) for v in r["tokens"])
    print(key,r["status"],r["work"],count,"commands to check",flush=True)
    if r["status"] in ("limit","unsupported"): return result
    with TemporaryDirectory(dir=out) as folder:
        proof = verify(godot,Path(folder)/"grade",{key:job},{key:r})[key]
    s = proof["summary"]
    compare(count,s["actions"]+s["prompts"])
    owns = proof["side"]==q["position"]["current_turn"]
    if owns: compare(1,len(s["roots"]))
    first = s["roots"][0]["action"] if owns else None
    return dict(result,status=r["status"],certificate=sha(proof),side=proof["side"],first=first,
                evidence={v:s[v] for v in ("actions","prompts","leaves","results","latest","answers")})


def transition(turns,n,prior,answers):
    t = turns[n-1]
    move = t["played"]
    before = answers[n]["status"]
    after = answers[n+1]["status"] if n<len(turns) else "won"
    kind = change(before,after)
    row = dict(n=n,depth=len(turns)+1-n,actor=move["color"],prior=prior[n],played=name(move),
               choices=move["choices"],forecast={k:t["forecast"].get(k) for k in ("value","depth","stop")},
               before=before,after=after,change=kind)
    if kind in ("exposed","released") and answers[n].get("first"):
        row["alternative"] = name(answers[n]["first"])
    return row


def audit(godot,book,direct,source,finder,trial,out):
    build = layout(finder,trial)
    history,base = read(PRIOR),read(BASE)
    compare(history["identity"]["series"],digest(BASE))
    seal,jobs = series(book,direct,source)
    compare(base["series"],seal)
    meta = dict(plan=digest(PLAN),version=build["version"],previous=digest(PRIOR),script=digest(Path(__file__)))
    out.mkdir(exist_ok=True)
    games,small = {},{}
    for k,r in history["games"].items():
        _,turns = restore(source,k,jobs[k])
        games[k] = turns,agenda(r,turns)
        for n in (len(turns)-1,len(turns)):
            compare("won",games[k][1][n])
            small[k+"/"+str(n)] = query(turns,n)
    compare(14,len(small))
    checks = check_controls(godot,finder,trial,out,small)
    print("Checked",checks["status"],checks["interrupts"],flush=True)
    # Shorter disputes first, especially cases with contested choices.
    samples = sorted((len(turns)-n+1,k,n) for k,(turns,prior) in games.items()
                     for n,status in prior.items() if status!="won")
    answers = {k:{n:dict(status="won") for n,v in prior.items() if v=="won"} for k,(_,prior) in games.items()}
    totals = Counter()
    for d,k,n in samples:
        key = k+"/"+str(n)
        q = query(games[k][0],n)
        compare(d,q["depth"])
        path = out/(k+"-"+str(n)+".json")
        if not path.exists():
            row = check(godot,trial,out,key,q)
            save(path,dict(meta=meta,result=row,digest=sha(row)))
        record = read(path)
        row = record["result"]
        compare([meta,sha(q),sha(row)],[record["meta"],row["question"],record["digest"]])
        answers[k][n] = row
        for v in ("actions","prompts","leaves"): totals[v] += row.get("evidence",{}).get(v,0)
    stats = {}
    for k,(turns,prior) in games.items():
        rows = [transition(turns,n,prior,answers[k]) for n in prior]
        stats[k] = dict(cases=rows,checked={str(n):answers[k][n] for n,v in prior.items() if v!="won"})
        print(k,[(r["n"],r["change"],r.get("alternative","")) for r in rows if r["prior"]!="won"])
    labels = Counter(v["status"] for g in stats.values() for v in g["checked"].values())
    counts = Counter(r["change"] for g in stats.values() for r in g["cases"])
    result = dict(meta=meta,controls=checks,games=stats,results=dict(labels),transitions=dict(counts),added=dict(totals))
    save(out/ARCHIVE.name,result)
    print(labels,counts,totals)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","direct","source","finder","trial","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in paths))

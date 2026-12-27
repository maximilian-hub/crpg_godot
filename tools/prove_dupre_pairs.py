"""Work backward from each real finish or immediate loss with independent proof trees."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as BASE, ROOT
from dupre_grants import name
from dupre_proofs import JUDGE,checked,goal,propose,verified
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import restore, series

PLAN = ROOT/"tactics.json"
ARCHIVE = ROOT/"finishes.json"
LOW,HIGH = 200000,2000000


def opposite(side):
    return {"white":"black","black":"white"}[side]


def questions(job,turns,unsafe):
    last = turns[-1]["settled"]["battle"]["result"]
    specs = {}
    if last in ("black","white"):
        for n in range(max(1,len(turns)-7),len(turns)+1):
            specs[n,len(turns)+1-n,last] = ["finish"]
    for n in unsafe:
        loser = turns[n-1]["played"]["color"]
        specs.setdefault((n,2,opposite(loser)),[]).append("direct")
    cases = {}
    for (n,d,attacker),why in sorted(specs.items()):
        p = turns[n-2]["settled"] if n>1 else job["position"]
        k = str(n)+"/"+str(d)+"/"+attacker
        guide = [t["played"] for t in turns[n-1:n-1+d]]
        grade = turns[n-1]["forecast"]
        cases[k] = dict(n=n,depth=d,attacker=attacker,why=why,actor=p["current_turn"],played=guide[0],
                        forecast={f:grade.get(f) for f in ("stop","value","depth","verification")})
    return cases


def roots(job,turns,cases):
    goals = {}
    for t in cases.values():
        for offset,role in enumerate(("before","after")):
            n,d = t["n"]+offset,t["depth"]-offset
            p = job["position"] if n==1 else turns[n-2]["settled"]
            if p["battle"]["over"]:
                t[role] = "won" if p["battle"]["result"]==t["attacker"] else "survives"
            elif d==0:
                t[role] = "survives"
            else:
                key = str(n)+"/"+str(d)+"/"+t["attacker"]
                guide = [v["played"] for v in turns[n-1:n-1+d]]
                pair = {"won":goal(p,t["attacker"],True,d,limit=LOW,guide=guide),
                        "survives":goal(p,opposite(t["attacker"]),False,d,limit=LOW)}
                compare(pair,goals.setdefault(key,pair))
                t[role] = key
    return goals


def solve(godot,finder,folder,tests):
    if not tests: return {},{}
    jobs = {key+"/"+label:q for key,pair in tests.items() for label,q in pair.items()}
    answers = propose(finder,jobs)
    initial = {k:dict(work=r["work"],status=r["status"]) for k,r in answers.items()}
    repeat = {}
    for k,pair in tests.items():
        if all(answers[k+"/"+v]["status"]!="candidate" for v in pair) and pair["won"]["depth"]<=5:
            repeat.update({k+"/"+v:dict(q,limit=HIGH) for v,q in pair.items()})
    if repeat:
        answers.update(propose(finder,repeat))
        jobs.update(repeat)
    found = {k:r for k,r in answers.items() if r["status"]=="candidate"}
    qs = {k:jobs[k] for k in found}
    proof = verified(godot,folder,qs,found) if found else {}
    verdicts,totals = {},Counter()
    for k,pair in tests.items():
        labels = [v for v in pair if k+"/"+v in proof]
        require(len(labels)<=1,"Incompatible proofs")
        row = dict(status=next(iter(labels),"open"),inputs=sha(pair),
                   work={v:answers[k+"/"+v]["work"] for v in pair},
                   efforts={v:initial[k+"/"+v] for v in pair},extended=k+"/won" in repeat)
        if labels:
            code = k+"/"+labels[0]
            r = proof[code]
            s = r["summary"]
            first = s["roots"][0]["action"] if jobs[code]["side"]==jobs[code]["position"]["current_turn"] else None
            row.update(side=r["side"],earliest_action=first,certificate=sha(r),
                       evidence={n:s[n] for n in ("actions","prompts","leaves","results","latest","answers")})
            for field in ("actions","prompts","leaves"): totals[field] += s[field]
        verdicts[k] = row
    return verdicts,dict(totals)


def change(before,after):
    if "open" in (before,after): return "unknown"
    if before==after: return "forced" if before=="won" else "survival"
    return "exposed" if after=="won" else "released"


def assess(godot,finder,out,job,turns,danger):
    cases = questions(job,turns,danger)
    tests = roots(job,turns,cases)
    out.mkdir()
    decisions,totals = solve(godot,finder,out/"godot",tests)
    counts = Counter()
    for row in cases.values():
        outcomes = []
        for label in ("before","after"):
            k = row[label]
            outcomes.append(k if k in ("won","survives") else decisions[k]["status"])
        row["change"] = change(*outcomes)
        counts[row["change"]] += 1
        if row["change"]=="exposed":
            prior = decisions[row["before"]]
            move = prior.get("earliest_action")
            if move is not None: row["survival"] = name(move)
        if "direct" in row["why"]:
            require(outcomes[1]=="won","Immediate danger was not confirmed")
    return dict(cases=cases,verdicts=decisions,counts=dict(counts),totals=totals)


def audit(godot,book,direct,source,finder,out):
    version = checked(finder)
    evidence = read(BASE)
    seal,jobs = series(book,direct,source)
    compare(evidence["series"],seal)
    meta = dict(series=digest(BASE),plan=digest(PLAN),tool=digest(Path(__file__)),oracle=digest(JUDGE),finder=version)
    out.mkdir(exist_ok=True)
    records = {}
    summary,totals,verdicts = Counter(),Counter(),Counter()
    for k,job in jobs.items():
        item = evidence["matches"][k]
        risks = item["samples"]["danger"]
        if item["winner"] not in ("white","black") and not risks: continue
        _,turns = restore(source,k,job)
        file = out/(k+".json")
        if file.exists():
            data = read(file)
            compare(meta,data["identity"])
            result = data["result"]
            compare(sha(result),data["digest"])
        else:
            with TemporaryDirectory(dir=out) as tmp:
                result = assess(godot,finder,Path(tmp)/"proofs",job,turns,risks)
            save(file,dict(identity=meta,result=result,digest=sha(result)))
        print(k,result["counts"],result["totals"],flush=True)
        records[k] = result
        summary.update(result["counts"])
        totals.update(result["totals"])
        verdicts.update(r["status"] for r in result["verdicts"].values())
    result = dict(identity=meta,games=records,transitions=dict(summary),verdicts=dict(verdicts),evidence=dict(totals))
    save(out/ARCHIVE.name,result)
    print(summary,verdicts,totals)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","finder","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

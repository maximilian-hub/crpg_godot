"""Check each arrangement when the two Split policies share a missed defense."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_flight_alternatives import (ARCHIVE as EARLIER, LIMIT, contacts, expand, flight,
        goal, other, pick, referee, source, trace, walk)
from check_dupre_native import compare
from dupre_supplement import digest, read, save, sha

ARCHIVE = flight.ROOT/"shelter.json"


def check(godot,checks,finder,solver,out):
    version = referee.layout(finder,solver)["version"]
    missed = {k:v for k,v in read(EARLIER)["results"]["2"]["cases"].items() if v["status"]=="avoidable"}
    tests = [t for t in contacts() if t["id"] in missed]
    compare([2,2],[len(tests),len(missed)])
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        driver = folder/"shelter.gd"
        driver.write_text(source(checks/"runtime/balanced/ordered"))
        trees = expand(godot,folder,tests,str(driver))
    jobs,records = {},{}
    for k,t in trees.items():
        chosen = trace(t,pick(t,"ordinary"))
        compare(chosen,missed[k]["chosen"])
        paths = {}
        for seq,node in walk(t):
            if "position" not in node: continue
            p = node["position"]
            route = trace(t,seq)
            paths[route] = sha(p)
            for d in (2,4):
                key = str(d)+"/"+sha(p)
                q = goal(p,other(p["current_turn"]),True,d,limit=LIMIT)
                compare(q,jobs.setdefault(key,q))
        compare(list(missed[k]["answers"]),list(paths))
        records[k] = dict(original=chosen,paths=paths)
    answers = referee.analyze(solver/"analysis",jobs)
    compare(answers,referee.analyze(solver/"instrumented",jobs))
    with TemporaryDirectory(dir=out) as tmp:
        proofs = referee.verify(godot,Path(tmp)/"proofs",jobs,answers)
    compare(list(jobs),list(proofs))
    totals = Counter()
    seen = {}
    for key,item in proofs.items():
        q = item["summary"]
        for f in ("actions","prompts","leaves"): totals[f] += q[f]
        seen[key] = dict(result=answers[key]["status"],actions=q["roots"],proof=sha(item))
    for k,r in records.items():
        for d in (2,4):
            outcomes = {route:seen[str(d)+"/"+code]["result"] for route,code in r["paths"].items()}
            if d==2: compare(missed[k]["answers"],outcomes)
            r[str(d)] = outcomes
            rescued = [route for route,status in outcomes.items() if status=="survives"]
            print(k,d,dict(Counter(outcomes.values())),rescued,flush=True)
            if rescued: print(seen[str(d)+"/"+r["paths"][rescued[0]]]["actions"],flush=True)
    report = dict(phase="3d.3i.5e.5c",driver=digest(Path(__file__)),solver=version,
                  earlier=digest(EARLIER),inputs=sha(tests),queries=sha(jobs),
                  summary=totals,decisions=records,evidence=seen)
    save(out/ARCHIVE.name,report)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","checks","finder","solver","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

"""Can a different Split placement rescue a position that still loses?"""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_flight_transfer import (ARCHIVE as EARLIER,LIMIT,METHOD,contacts,expand,flight,
        node_at,other,pending,pick,source,trace,verify,walk)
from check_dupre_native import compare
import build_dupre_resistance as referee
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha

PLAN = flight.ROOT/"alternatives.json"
ARCHIVE = flight.ROOT/"alternatives-checked.json"


def recover(godot,out,checks,study):
    rows,boards = {},{}
    original = read(EARLIER)
    compare(original,read(study/EARLIER.name))
    compare(original["header"]["grade"],digest(METHOD))
    examples = list(contacts())
    compare(sha(examples),original["header"]["schedule"])
    for start in range(0,len(examples),32):
        with TemporaryDirectory(dir=out) as tmp:
            path = Path(tmp)
            driver = path/"rebuild.gd"
            driver.write_text(source(checks/"runtime/balanced/ordered"))
            tests = examples[start:start+32]
            trees = expand(godot,path,tests,str(driver))
        for n in pending(trees).values(): n["live"] = n["rescue"]["best"]
        compare(original["groups"][start//32]["trees"],sha(trees))
        for k,t in trees.items():
            paths = {}
            for prefix,n in walk(t):
                if "position" not in n: continue
                require(len(prefix)==2,"Unexpected choice length")
                code = sha(n["position"])
                boards[code] = n["position"]
                label = trace(t,prefix)
                require(label not in paths,"Ambiguous choice")
                paths[label] = code
            earlier = trace(t,pick(t,"ordinary"))
            recent = trace(t,pick(t,"live"))
            compare(k in original["changed"],earlier!=recent)
            if earlier!=recent:
                for tag,label in (("old",earlier),("new",recent)):
                    compare(original["changed"][k][tag],dict(route=label,position=paths[label]))
            rows[k] = dict(old=earlier,new=recent,paths=paths)
    compare(256,len(rows))
    return original,rows,boards


def current(original,rows):
    answers = {}
    for key,item in original["answers"].items():
        k,tag,n = key.split("/")
        if n=="1": continue
        v = rows[k]
        code = v["paths"][v[tag]]
        answers[n+"/"+code] = item
    return answers


def resolve(godot,out,solver,boards,todo,answers):
    jobs = {}
    for n,k in todo:
        code = str(n)+"/"+k
        if code in answers: continue
        p = boards[k]
        require(not p["battle"]["over"],"Premature terminal")
        jobs[code] = goal(p,other(p["current_turn"]),True,n,limit=LIMIT)
    additions,stats = verify(godot,solver,out,jobs)
    answers.update(additions)
    print("Verified",len(jobs),dict(stats),flush=True)
    return dict(queries=sha(jobs),results=sha(additions),counts=stats,tests=len(jobs))


def outcome(results):
    require(results and set(results)<={"survives","won","open"},"Invalid Split outcomes")
    if "survives" in results: return "avoidable"
    if "open" in results: return "unknown"
    return "forced"


def challenge(godot,solver,out,rows,boards,answers,n):
    relevant = {k:r for k,r in rows.items() if n==2 or r["old"]!=r["new"]}
    compare(256 if n==2 else 42,len(relevant))
    selected = {(n,r["paths"][r[arm]]) for r in relevant.values() for arm in ("old","new")}
    chosen = resolve(godot,out,solver,boards,sorted(selected),answers)
    def result(code): return answers[str(n)+"/"+code]["status"]
    lost = {k:r for k,r in relevant.items() if result(r["paths"][r["new"]])=="won"}
    misses = {(n,b) for r in lost.values() for b in r["paths"].values()}
    extra = resolve(godot,out,solver,boards,sorted(misses),answers)
    categories = Counter()
    alternatives = {}
    for k,r in relevant.items():
        a,b = (result(r["paths"][r[tag]]) for tag in ("old","new"))
        categories[a+" to "+b] += 1
        if k not in lost: continue
        opts = {key:result(value) for key,value in r["paths"].items()}
        alternatives[k] = dict(status=outcome(list(opts.values())),answers=opts,chosen=r["new"])
    failures = Counter(q["status"] for q in alternatives.values())
    print(n,dict(categories),dict(failures),flush=True)
    return dict(transitions=categories,failures=failures,checked=chosen,further=extra,cases=alternatives)


def run(godot,checks,study,finder,solver,out):
    version = referee.layout(finder,solver)["version"]
    out.mkdir(exist_ok=True)
    earlier,rows,boards = recover(godot,out,checks,study)
    compare(earlier["header"]["solver"],version)
    answers = current(earlier,rows)
    known = set(answers)
    results = {str(n):challenge(godot,solver,out,rows,boards,answers,n) for n in (2,4)}
    report = dict(plan=digest(PLAN),earlier=digest(EARLIER),grade=digest(Path(__file__)),
                  roots=sha(rows),boards=sha(boards),results=results,
                  extra={k:v for k,v in answers.items() if k not in known})
    save(out/ARCHIVE.name,report)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","checks","study","finder","solver","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    run(*(getattr(args,k).resolve() for k in keys))

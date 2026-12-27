"""Check hard-won decisions under the combined search at both pace settings."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_advanced import calculate, describe, key, starts
from check_dupre_native import compare
from dupre_advanced import ROOT, check
from dupre_advanced_budget import CANNON, DEFENSES, PLAN, defenses, settings
from dupre_advanced_cases import TACTICS, tactics
from dupre_advanced_replay import proofs, safety
from dupre_advanced_returns import ARCHIVE as RETURNS, PROOF, load
import dupre_advanced_ties as ties
from dupre_grants import name
from dupre_loops import frequency, hinted
from dupre_native_coverage import request
from dupre_restarts import deferred
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"targets-checked.json"
CAP = 6_000_000


def engine(book,table,build):
    record = read(build/"expected.json")
    options = list(record["components"])[1:]
    compare(record,check(book,table,options,build))
    compiled = checked(build/"engine",build/"src")
    compare(record["source"],compiled["source"])
    return dict(source=record["source"],binary=compiled["drivers"]["checks"]["binary"],
                profile=digest(PLAN),components=options,composition=digest(build/"expected.json"))


def questions():
    forced = load()
    pawn = forced["pawn94"]
    cases = dict(cold=pawn["position"],returning=pawn["position"])
    cases.update({CANNON:next(q["position"] for q in defenses() if q["id"]==CANNON)})
    cases.update(tactics())
    cases.update({k:a["position"] for k,a in forced.items() if k.startswith("wraith.")})
    jobs = {}
    for mode,spec in dict(seven=dict(depth=7),**settings(),nine=dict(depth=9)).items():
        for label,p in cases.items():
            k = mode+"/"+label
            q = dict(request(k,p,work=CAP),**spec)
            jobs[k] = hinted(q,pawn["tried"]) if label=="returning" else q
    compare(32,len(jobs))
    return jobs


def inspect_pair(old,new,visits,*,confirmed=False):
    if confirmed or "variation" in new:
        ties.same(old,new,visits)
        return
    # Memory must leave the first six iterations and every minimax value intact.
    for key in ("iterations","tables"): compare(old[key][:6],new[key][:6])
    if old["attempted"]<7: compare(old,new)
    for a,b in zip(old["iterations"],new["iterations"]): compare(a["score"],b["score"])
    for rows in new["tables"][6:]:
        ranks = [frequency(visits,r["action"]) for r in rows]
        compare(sorted(ranks),ranks)


def judge(q,r):
    report = describe(q,r,{}, {})
    report["line"] = [name(m) for m in r["line"]]
    report["history"] = [[name(it["line"][0]),int(it["score"]),it["resolutions"]] for it in r["iterations"]]
    prior = q.get("tried",[])
    if prior: report["frequency"] = frequency(prior,r["line"][0])
    return report


def review(godot,book,table,build,out):
    version = engine(book,table,build)
    require("memory" in version["components"],"These targets require revisit ordering")
    jobs = questions()
    out.mkdir(exist_ok=True)
    answers = dict(zip(jobs,calculate(build/"engine/checks",list(jobs.values()),out,"work")))
    compare(len(jobs),len(answers))
    require(all(r.get("depth",0)>0 for r in answers.values()),"Missing comparison")
    claims = proofs(godot,out,table,jobs,answers)
    risks,coverage,boards = safety(godot,out,starts(jobs,answers))
    tests = {}
    departures = {}
    for k,q in jobs.items():
        r = answers[k]
        h = key(q,r)
        test = tests[k] = dict(judge(q,r),risk=risks[h],child=sha(boards[h]))
        mode,label = k.split("/")
        if label=="returning":
            inspect_pair(answers[mode+"/cold"],r,q["tried"],confirmed="confirmed" in version["components"])
        if mode in settings():
            # A miss is evidence to investigate. Report every one.
            if label=="returning" and test["move"]!="e3e2": departures[k] = "missed forced pawn win"
            if label==CANNON and (test["move"],r["depth"])!=("b5b6",9): departures[k] = "missed defense"
            if label=="split102" and test["move"]!="a6a5": departures[k] = "missed escape"
            if label=="cannon104" and r["verification"]!="longest_defense": departures[k] = "unproved delay"
            if label.startswith("wraith.") and deferred("dismiss",q["position"],r["line"][0]):
                departures[k] = "dropped active pursuit"
        print(k,r["depth"],test["move"],test["score"],r["resolutions"],r["stop"],flush=True)
    record = dict(study=version,method=digest(Path(__file__)),inputs=sha(jobs),results=sha(answers),
                  claims=claims,safety=coverage,fixtures=[digest(p) for p in (RETURNS,PROOF,TACTICS,DEFENSES)],
                  tests=tests,departures=departures)
    save(out/ARCHIVE.name,record)
    print("Departures",departures,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("godot","book","table","build","out")
    for argument in names: parser.add_argument("--"+argument,type=Path,required=True)
    args = parser.parse_args()
    review(*(getattr(args,n).resolve() for n in names))

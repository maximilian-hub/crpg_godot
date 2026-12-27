"""Measure equal-depth effort, with an independent audit of changed work and lines."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_reuse import ARMS,ROOT,trials
from check_dupre_extended_depth import validate,validate_lines
from check_dupre_native import compare
from check_dupre_root_order import inspect,primary
from dupre_combined import prove
from dupre_deeper_order import counters,run
from dupre_grants import name
from dupre_lab_play import replay as certificates
from dupre_match_safety import first
from dupre_native_coverage import request
from dupre_supplement import digest,require,save,sha
from time_dupre_extended_depth import positions

ARCHIVE = ROOT/"work.json"
WORK = 6_000_000


def signature(row):
    # Bound scores and interior lines may depend on move order.
    # Exact root improvements still have to match unconditionally.
    return (row if row["bound"]=="exact" else [primary(row["action"]),row["bound"]])


def check(q,r,prior,checks):
    lines,forced,trees,short = checks
    p = q["position"]
    validate(p,r,q["depth"])
    counters(r)
    require(r["resolutions"]<=q["work"] and 0<r["depth"]<=q["depth"],q["id"])
    legal = None
    for i,it in enumerate(r["iterations"]):
        roots = r["tables"][i]
        actions = inspect(roots,it)
        if legal is None: legal = actions
        require(legal==actions,q["id"]+" root choices changed at "+str(i+1))
        if i<prior["depth"]:
            common = prior["iterations"][i]
            compare([common["score"],common["line"][0]],[it["score"],it["line"][0]],q["id"]+"/"+str(i+1))
            compare([signature(v) for v in prior["tables"][i]],[signature(v) for v in roots])
        key = sha([p,it["score"],it["line"]])
        lines[key] = p,it
    if r["verification"] in ("won","retained_win"): forced.add(key)
    mark = sha([p,r])
    if r["verification"]!="none": trees[mark] = p,r
    if r["verification"]=="reply_win": short[mark] = p,r
    return dict(depth=r["depth"],work=r["resolutions"],result=r["status"],stop=r["stop"],
                move=name(r["line"][0]),verified=r["verification"],score=r["value"],scout=r["scout"],
                memo=r["memo"],levels=[it["resolutions"] for it in r["iterations"]],output=sha(r))


def compare_work(a,b):
    n = min(a["depth"],b["depth"])
    x,y = [r["levels"][n-1] for r in (a,b)]
    return dict(depth=n,old=x,new=y,difference=y-x,depth_change=b["depth"]-a["depth"],
                choice=a["move"]!=b["move"],prior=a["result"],trial=b["result"])


def summary(rows):
    n = len(rows)
    before = sum(r["old"] for r in rows)
    after = sum(r["new"] for r in rows)
    return dict(boards=n,before=before,after=after,save=before-after,
                lower=sum(r["difference"]<0 for r in rows),higher=sum(r["difference"]>0 for r in rows),
                deeper=sum(r["depth_change"]>0 for r in rows),shallower=sum(r["depth_change"]<0 for r in rows),
                changed=sum(r["choice"] for r in rows))


def compare_panel(godot,baseline,book,direct,games,build,out):
    marks = trials(book,build)
    kinds,boards = positions(baseline,book,direct,games)
    compare(57,len(boards))
    jobs = {k:request(k,p,7,work=WORK) for k,p in boards.items()}
    engines = dict(prior=players(book)[0],**{k:build/k/"engine" for k in ARMS})
    cases,bench,actions = {},{},{}
    checks = {},set(),{},{}
    out.mkdir(exist_ok=True)
    for arm,engine in engines.items():
        answers = dict(zip(jobs,run(engine,list(jobs.values()))))
        compare(len(answers),len(jobs))
        if arm=="prior": reference = answers
        cases[arm] = {k:check(q,answers[k],reference[k],checks) for k,q in jobs.items()}
        if arm=="prior": continue
        by_key = {k:compare_work(cases["prior"][k],cases[arm][k]) for k in jobs}
        groups = {group:summary([by_key[k] for k,v in kinds.items() if v==group])
                  for group in sorted(set(kinds.values()))}
        for k,v in by_key.items():
            control = reference[k]["line"][0]
            test = answers[k]["line"][0]
            compare(v["choice"],control!=test)
            if control!=test:
                for player,move in (("prior",control),(arm,test)):
                    key = k+"/"+player
                    actions[key] = dict(id=key,position=boards[k],moves=[move],cost=50)
        bench[arm] = dict(groups=groups,summary=summary(list(by_key.values())),cases=by_key)
        print(arm,bench[arm]["summary"],flush=True)
    lines,forced,trees,short = checks
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        tactics = prove(godot,folder/"proofs",trees)
        prior = certificates(godot,folder,short,{})
        (folder/"audit").mkdir()
        audit = validate_lines(godot,folder/"audit",lines,forced)
        exposures,coverage,settled = first(godot,folder,actions)
    save(out/"positions.json",settled)
    record = dict(source=marks,script=digest(Path(__file__)),inputs=sha(jobs),kinds=kinds,work=WORK,players=cases,
                  result=bench,proofs=sha(tactics),short=prior,audit=audit,safety=coverage,risks=exposures,
                  positions=sha(settled))
    save(out/ARCHIVE.name,record)
    print("Verified",audit["lines"],"lines",len(actions),"changed actions")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","direct","games","build","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    compare_panel(*(getattr(args,k).resolve() for k in keys))

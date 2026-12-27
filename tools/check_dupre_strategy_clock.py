"""Grade the submitted decisions and replay winning strategies against independent rules."""
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from check_dupre_transfer import (assess, conditions, played, review_data, sources, summary, trace)
from dupre_deeper_order import run
from dupre_lab_play import inspect, replay
from dupre_native_coverage import complete, request
from dupre_proofs import checked
from dupre_strategy import LABEL, ROOT, prove
from dupre_supplement import digest, read, require, save, sha
from dupre_transfer_defense import PROOF, certify
from run_dupre_challenger import stable
from run_dupre_deeper_timed import committed, fixed, verify
from run_dupre_wraith_targets import integers
from run_dupre_wraith_worker import check_row
from time_dupre_strategy import PACE, arguments, controller, panels, run_args, validate
from time_dupre_transfer import TIMED

ARCHIVE = ROOT/"timed.json"


def worker(row,pos,cap,reference,proofs):
    task = fixed(row,cap)
    f = row["forecast"]
    if f.get("verification")==LABEL:
        committed(row,pos)
        expected = reference[task["id"]]
        compare(LABEL,expected["verification"])
        require("strategy" not in f and expected["depth"]<cap,"Worker exposed a proof or exceeded its limit")
        check_row(row,pos,{k:v for k,v in expected.items() if k!="strategy"})
    elif f.get("verification")=="reply_win":
        inspect(row,pos,0,reference[task["id"]],proofs)
    else:
        verify(row,pos,cap,reference)


def check_work(godot,engine,out,pairs):
    queries,shallow,lines,proofs = {},{},{},{}
    for cap,pos,r in pairs:
        task = fixed(stable(r),cap)
        if task: queries[task["id"]] = task
        p,f = r["public"],r["forecast"]
        for it in f.get("iterations",[]):
            lines[sha([p,it["line"],it["score"]])] = (p,it)
            if it["depth"]!=f["depth"]-1: continue
            tag = sha([p,it["depth"]])
            queries[tag] = request(tag,p,it["depth"])
            compare(stable(it),shallow.setdefault(tag,stable(it)))
    answers = dict(zip(queries,run(engine,list(queries.values()))))
    compare(len(queries),len(answers))
    for cap,pos,r in pairs: worker(stable(r),pos,cap,answers,proofs)
    for key,it in shallow.items():
        a = answers[key]
        require(complete(a,it["depth"]),"Shorter standalone search failed")
        compare(it,integers(a["iterations"][-1]))
        compare([it["line"],it["score"]],[a["line"],int(a["value"])])
    cases = {k:(queries[k]["position"],a) for k,a in answers.items() if a.get("depth")}
    verified = prove(godot,out/"trees",cases)
    costs = Counter()
    for _,_,r in pairs:
        f = r["forecast"]
        if not f.get("strategy_work"): continue
        key = "proved" if f.get("verification")==LABEL else "discarded"
        costs[key] += 1
        costs[key+"_work"] += f["strategy_work"]
        costs[key+"_total"] += f["resolutions"]
    return dict(queries=len(queries),results=sha(answers),shallower=len(shallow),proof_cost=dict(costs),
                strategies=verified,replay=replay(godot,out,proofs,lines))


def clock(rows):
    times = sorted(r["commit_us"] for r in rows)
    return dict(primaries=len(rows),on_time=sum(r["on_time"] for r in rows),
                late=sum(t>7_000_000 for t in times),emergencies=sum(r["player"]=="emergency" for r in rows),
                total_us=sum(times),median_us=median(times),max_us=max(times),p95_us=times[ceil(.95*len(times))-1],
                statuses=dict(Counter(r["status"] for r in rows)),work=sum(r["work"] for r in rows),
                stops=dict(Counter(r["stop"] for r in rows)),
                depths=dict(Counter(str(r["depth"]) for r in rows)),
                verification=dict(Counter(r["verification"] for r in rows)))


def comparison(prior,new,items):
    compare(list(prior),list(new))
    changed = {}
    for b,games in new.items():
        compare(list(prior[b]),list(games))
        for k,x in games.items():
            old = prior[b][k]["initial"]
            actual = x["initial"]
            compare(old["public"],actual["public"])
            if [old["move"],old["choices"],old["settled"]]!=[actual["move"],actual["choices"],actual["settled"]]:
                changed[b+"/"+k] = [old["move"],actual["move"]]
    def report(data):
        rows = [t for games in data.values() for t in games.values()]
        roots = [r["initial"] for r in rows]
        result = dict(initial=clock(roots),
                      all=clock([t for r in rows for t in (r["initial"],*r["actual"],*r["alternative"])]))
        for d in (3,5,7):
            result[str(d)] = clock([r["initial"] for r in rows if r["solution"]==d])
        for src in (True,False):
            result["public" if src else "composed"] = clock([r["initial"] for games in data.values()
                                                              for k,r in games.items() if items[k]["public"]==src])
        return result
    return dict(changes=changed,prior=report(prior),candidate=report(new))


def check(godot,engine,source,base,finder,package,out,grade):
    data = validate(godot,engine,source,base,package)
    controller(out,package,data)
    items = panels()
    roots,plays,challenges,responses,pairs = review_data(out,items,out/PACE)
    groups,keys = conditions(items,roots)
    grade.mkdir()
    # Rebuild the independent referee questions including all first commands,
    # earlier alternatives and proposed delaying replies. No cached verdicts.
    compare(responses,certify(godot,finder,items,roots,grade/"recertified"))
    replays = trace(godot,grade,groups)
    proof = check_work(godot,engine,grade,pairs)
    results = {}
    for b,games in roots.items():
        results[b] = {k:assess(items[k],g,plays[b].get(k,[]),challenges[b].get(k,[]),
                               responses["decisions"][keys[b][k]],keys[b][k],replays) for k,g in games.items()}
    prior = read(TIMED)
    compare([sources(),package.name],[prior["sources"],prior["release"]])
    diff = comparison(prior["games"],results,items)
    compare(diff["candidate"]["all"],clock([played(r) for _,_,r in pairs]))
    compact = {tag:{k:v for k,v in r.items() if k!="response"} for tag,r in responses["decisions"].items()}
    report = dict(script=digest(Path(__file__)),reference=digest(TIMED),sources=sources(),
                  finder=checked(finder)["binary"],review=digest(out/"defense"/PROOF),decisions=compact,
                  stamps={k:read(out/(k+".json")) for k in ("initial","ordinary","spoiler","candidate")},
                  checks=proof,verified=responses["verified"],games=results,summary=summary(items,results),
                  comparison=diff)
    save(grade/ARCHIVE.name,report)
    print("First actions",diff["changes"],"strategies",len(proof["strategies"]))
    for tag in ("prior","candidate"): print(tag,diff[tag]["initial"],diff[tag]["all"])


if __name__=="__main__":
    parser = arguments(__doc__)
    parser.add_argument("--grade",type=Path,required=True)
    args = parser.parse_args()
    check(*run_args(args),args.grade.resolve())

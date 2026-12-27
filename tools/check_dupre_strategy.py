"""Check optional win proofs against ordinary search, the pure referee and truncated proofs."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from dupre_deeper_order import trial
from dupre_engine_baseline import verified
from dupre_finish import controls
from dupre_lab_play import replay
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_proofs import goal, judge, question
from dupre_strategy import LABEL, PARENT, PATCH, POLICY, ROOT, prepare, prove
from dupre_supplement import digest, read, require, save, sha
from time_dupre_transfer import panels, protocol

REPORT = ROOT/"validation.json"


def align(a,b):
    if a["status"]=="unsupported":
        compare(a,b)
        return
    compare(["completed"]*2,[a["status"],b["status"]])
    depth = b["depth"]
    require(a["depth"]>=depth,"Lost reference")
    compare(a["tables"][:depth],b["tables"])
    before = 0
    # Extra verification work may affect cumulative counts, never
    # the previous comparison, ordering, bounds, score or forecast.
    for x,y in zip(a["iterations"],b["iterations"]):
        delta = y["resolutions"]-x["resolutions"]
        require(before<=delta<=b.get("strategy_work",0),"Unexplained additional effort")
        before = delta
        compare(x,dict(y,resolutions=x["resolutions"]))
    compare([a["iterations"][depth-1]["line"],a["iterations"][depth-1]["score"]],[b["line"],b["value"]])
    if b["verification"]!=LABEL:
        compare(a["depth"],depth)
        if not b.get("strategy_work"): compare(a,b)


def failed(godot,out,rows):
    bad = []
    for k,(p,r) in rows.items():
        if r["verification"]!=LABEL: continue
        tokens = r["strategy"]
        t = goal(p,p["current_turn"],True,len(r["line"]))
        at = next(i for i,v in enumerate(tokens) if v<0)
        attempts = dict(missing=tokens[:-1],extra=tokens+[1],invalid=[99999]+tokens[1:],
                        defense=tokens[:at]+[tokens[at]+1]+tokens[at+1:])
        for kind,path in attempts.items():
            bad.append(question(k+"/"+kind,t,path))
    result = judge(godot,out,bad)
    require(all(x.get("error") and "summary" not in x for x in result.values()),"Damaged tree accepted")
    return dict(n=len(result),inputs=sha(bad),reasons=dict(Counter(r["error"] for r in result.values())))


def stop(engine,rows):
    jobs = {k:request(k,p,7,r["resolutions"]-1) for k,(p,r) in rows.items() if r["verification"]==LABEL}
    results = run_search(engine/"checks",list(jobs.values()))
    for (k,t),s in zip(jobs.items(),results):
        r = rows[k][1]
        compare([r["line"],r["value"],r["iterations"],r["tables"]],[s[x] for x in ("line","value","iterations","tables")])
        compare(["last_completed","work","none",t["work"]],[s[x] for x in ("status","stop","verification","resolutions")])
        require(not any(x in s for x in ("strategy","strategy_size","proof","verified_replies")),"Early publication")
    return dict(count=len(jobs),responses=sha(results))


def samples(baseline):
    verified(baseline)
    controls_by_name = {"test."+k:p for k,p in controls().items()}
    selected = {k:t["position"] for k,t in panels().items()}
    return read(baseline/"boards.json"),{**selected,**controls_by_name}


def same_selections(base,engine,guard,boards,extras):
    original = trial(base/"checks",boards)
    compare(read(PARENT)["baseline"]["five"]["after"],sha(original))
    candidate = trial(engine/"checks",boards)
    compare(candidate,trial(guard/"checks",boards))
    for k,r in candidate.items(): align(original[k],r)
    short = trial(engine/"checks",extras,7)
    compare(short,trial(guard/"checks",extras,7))
    reference = {}
    # Compare a proof at its stopping depth, so no conclusion depends
    # on waiting for a much larger, unused horizon.
    for k,r in short.items():
        require(r["status"]=="completed","New unsupported input")
        depth = r["depth"] if r["verification"]==LABEL else 7
        a, = run_search(base/"checks",[request(k,extras[k],depth)])
        align(a,r)
        reference[k] = a
    info = dict(controls=sha(boards),reference=sha(original),candidate=sha(candidate),
                changes=[k for k,v in candidate.items() if v!=original[k]],tests=sha(extras),
                at_depth=sha(reference),actual=sha(short))
    return {**candidate,**short},info


def validate(godot,baseline,base,parent,engine,guard,source,out):
    out.mkdir()
    original = checked(base,parent)
    compare(read(PARENT)["source"],original["source"])
    info = checked(engine,source)
    debug = checked(guard,source)
    compare([prepare(parent,out/"rebuilt")]*2,[info["source"],debug["source"]])
    require("-fsanitize=address,undefined" in debug["drivers"]["checks"]["flags"],"Missing instrumentation")
    compare(info["worker"]["flags"],original["worker"]["flags"])
    boards,extras = samples(baseline)
    all_cases = {**boards,**extras}
    compare(len(boards)+len(extras),len(all_cases))
    actual,comparison = same_selections(base,engine,guard,boards,extras)
    save(out/"results.json",actual)
    cases = {k:(all_cases[k],r) for k,r in actual.items() if r.get("depth")}
    print("Compared",len(cases),comparison["changes"],flush=True)
    claims = prove(godot,out/"claims",cases)
    faults = failed(godot,out/"broken",cases)
    checks = stop(engine,cases)
    compare(checks,stop(guard,cases))
    proofs,lines,records = {},{},{}
    for k,(p,r) in cases.items():
        if r["verification"]=="reply_win":
            proofs[k] = (p,r)
        if k in extras or k in comparison["changes"]:
            for it in r["iterations"]:
                lines[sha([p,it["line"],it["score"]])] = (p,it)
            records[k] = dict(verification=r["verification"],value=int(r["value"]),depth=r["depth"],
                line=[notation(m) for m in r["line"]],work=r["resolutions"],extra=r.get("strategy_work",0))
    replayed = replay(godot,out,proofs,lines)
    data = dict(source=info["source"],parent=original["source"],protocol=digest(POLICY),patch=digest(PATCH),
                script=digest(Path(__file__)),builder=digest(Path("tools/dupre_strategy.py")),transfer=protocol(),
                worker=info["worker"]["library"],binary=info["drivers"]["checks"]["binary"],
                checked=len(cases),comparison=comparison,records=records,strategies=claims,stops=checks,
                damaged=faults,replay=replayed)
    save(out/REPORT.name,data)
    print(len(claims),checks,faults,replayed)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","base","parent","engine","guard","source","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    params = parser.parse_args()
    validate(*(getattr(params,k).resolve() for k in keys))

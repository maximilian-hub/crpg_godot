"""Optional, work-based pacing between full iterations, with a separate hard deadline."""
import argparse
from collections import Counter
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, compile_checks, fingerprint, load
from dupre_deeper_order import PACKED, check_build, long_jobs, run, source, trial
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_search_trial import Trial
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_settlement import native

ROOT = DEPTH/"pace"
LOCK = ROOT/"protocol.json"
WORK = ROOT/"work.json"
TARGETS = read(LOCK)["arms"]


def estimate(costs):
    """Use the most recent growth into the same odd/even horizon."""
    require(len(costs)>=3,"Short history")
    a,b,c = costs[-3:]
    require(0<a<=b<=c,"Non-monotone work")
    return (c*b+a-1)//a


def stop(full,target):
    """Return the soft stop and estimate, or no stop for a full search.
    A verified win takes precedence over a pacing preference."""
    if not target or full["status"]=="unsupported": return None
    steps = full["iterations"]
    costs = [step["resolutions"] for step in steps]
    for d in range(5,len(steps)):
        spent = costs[d-1]
        if spent>=target: return d,spent
        predicted = estimate(costs[:d])
        if predicted>target: return d,min(predicted,2**53-1)
    return None


def verify_target(raw,full,target):
    planned = stop(full,target)
    if not planned:
        compare(full,raw)
        return
    d,predicted = planned
    compare(["completed","target",d,d,predicted],[raw[k] for k in (
        "status","stop","depth","attempted","estimated_work")])
    compare(full["iterations"][:d],raw["iterations"])
    compare(full["tables"][:d],raw["tables"])
    compare(raw["tables"][-1],raw["root_rows"])
    step = raw["iterations"][-1]
    for k in ("nodes","leaves","resolutions","cutoffs"): compare(step[k],raw[k],k)
    compare([step["score"],step["line"],None,"none"],[raw["value"],raw["line"],raw.get("pair"),raw["verification"]])


def sources(previous):
    files = [LOCK,ROOT/"pace.patch",previous,Path("tools/dupre_pace.py"),
             Path("tools/dupre_search_trial.py"),Path("tools/dupre_deeper_order.py")]
    return {str(p):digest(p) for p in files}


def configure(previous,rule,arm,out):
    data = rule.verified(previous)
    require(arm in rule.timed,"Use a measured worker")
    base = previous/arm
    compare(data["builds"][arm],check_build(base))
    src = source(out)
    shutil.copytree(source(base),src)
    apply(src,ROOT/"pace.patch")
    _,compiler = compile_checks(out,src)
    save(out/"build.json",dict(compiler=compiler,source=fingerprint(src)))
    return check_build(out)


def altered_rows(exe,k,p,full):
    """Trip each comparison exactly at its threshold and to either side."""
    if full["status"]!="completed" or full["depth"]<7: return []
    costs = [i["resolutions"] for i in full["iterations"]]
    tests = []
    for d in (5,6):
        projected = estimate(costs[:d])
        for threshold in (costs[d-1],projected):
            for goal in (threshold-1,threshold,threshold+1):
                if 0<goal<=1000000000:
                    tests.append(dict(request(k,p,7),target=goal))
    # Stop immediately before and after the first decision about time.
    # Supply an explicit work limit and ensure it wins when reached first.
    pivot = costs[4]
    for n in (0,pivot-1,pivot,pivot+1):
        tests.append(dict(request(k,p,7,n),target=1))
    outputs = run_search(exe,tests)
    for t,r in zip(tests,outputs):
        if 0<=t["work"]<pivot:
            require(r["stop"]=="work" and r["depth"]<5 and r["resolutions"]==t["work"],
                    "Soft limit masked exhaustion")
        else:
            verify_target(r,full,t["target"])
    return outputs


def boundaries(exe,inputs,rows):
    # The captures and king shuffles on these authored controls are cheap.
    targets = {k:t for k,t in inputs.items() if k.startswith("8.") or k=="promotion"}
    tested = {k:altered_rows(exe,k,t["position"],rows[k]) for k,t in targets.items()}
    require(sum(len(r) for r in tested.values())>=64,"Insufficient pacing controls")
    first = dict(inputs["promotion"])
    del first["id"]
    invalid = [dict(first,target=v) for v in (-1,1000000001,1.25,False,"9",None)]
    invalid.extend([dict(first,target=1,exact=True),dict(first,target=1,extra=0)])
    compare([{"status":"unsupported"} for _ in invalid],native(exe,"search",invalid))
    compare([rows["promotion"]],[run_search(exe,[dict(inputs["promotion"],target=0)])[0]])
    return dict(count=sum(len(r) for r in tested.values()),malformed=len(invalid),results=sha(tested))


def details(rows,base):
    from run_dupre_deeper_timed import MIDDLE
    kept = {}
    for k in PACKED:
        r,full = rows[k],base[k]
        kept[k] = dict(work=r["resolutions"],depth=r["depth"],stop=r["stop"],
                       estimate=r.get("estimated_work"),verify=r["verification"],value=r["value"],
                       move=notation(r["line"][0]),different=r["line"][0]!=full["line"][0])
    return dict(rows=sha(rows),packed=kept,changed=[k for k,r in kept.items() if r["different"]],
                total=sum(r["work"] for r in kept.values()),
                middle=sum(r["work"] for k,r in kept.items() if k in MIDDLE),
                depths=dict(Counter(str(r["depth"]) for r in kept.values())),
                stopped=sum(r["stop"]=="target" for r in kept.values()))


def study(proof,previous,parent,arm,out):
    rule = Trial(parent)
    info = configure(previous,rule,arm,out)
    boards = load(proof)
    tasks = {t["id"]:t for t in long_jobs(boards)}
    base = previous/arm
    expected = read(base/"seven.json")
    reference = read(base/"five.json")
    compare(reference,trial(out/"checks",boards))
    report = dict(parent=parent,arm=arm,sources=sources(rule.root/"work.json"),build=info,
                  shallow=sha(reference),targets=TARGETS,inputs=sha(tasks),profiles={})
    capped = {}
    for profile,target in TARGETS.items():
        raw = run(out,[dict(t,target=target) for t in tasks.values()])
        rows = dict(zip(tasks,raw))
        for k,r in rows.items():
            verify_target(r,expected[k],target)
            if r.get("stop")=="target": capped[k,r["depth"]] = r
        save(out/(profile+".json"),rows)
        report["profiles"][profile] = entry = details(rows,expected)
        print(profile,entry["total"],entry["depths"],entry["changed"],flush=True)
    # A soft stop must also equal a fixed-depth call, down to optional
    # prompts, witnesses, vetoes, counters and the selected action.
    trimmed = [dict(tasks[k],depth=d) for k,d in capped]
    fixed = run(out,trimmed)
    for full,targeted in zip(fixed,capped.values()):
        copy = dict(targeted,stop="")
        del copy["estimated_work"]
        compare(full,copy)
    report["fixed"] = dict(requests=len(fixed),checks=sha(fixed))
    report["edges"] = boundaries(out/"checks",tasks,expected)
    if WORK.exists(): compare(read(WORK),report)
    save(out/"work.json",report)
    return report


def verified(out):
    expected = read(WORK)
    compare(expected,read(out/"work.json"))
    compare(sources(DEPTH/expected["parent"]/"work.json"),expected["sources"])
    compare(expected["build"],check_build(out))
    for k,v in expected["profiles"].items(): compare(v["rows"],sha(read(out/(k+".json"))))
    return expected


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("proof","previous","out"): parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--parent",required=True)
    parser.add_argument("--arm",required=True)
    args = parser.parse_args()
    print(study(args.proof.resolve(),args.previous.resolve(),args.parent,args.arm,args.out.resolve())["edges"])

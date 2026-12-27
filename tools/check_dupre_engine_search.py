"""Run the editable engine against the frozen public development requests and forecasts."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from dupre_deeper import BOUNDARY, UNSUPPORTED
from dupre_deeper_order import counters, long_jobs, measurements, run, trial
from dupre_engine_baseline import LOCK as BASELINE, verified
from dupre_engine_passes import ROOT
from dupre_pace import TARGETS, verify_target
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper import verify_line
from run_dupre_wraith_horizon import replay

ARCHIVE = ROOT/"search.json"


def preserve(before,after):
    """A new action or unsupported variant may change only the declared new inputs."""
    compare(sorted(before),sorted(after))
    retained,added,refused = {},{},[]
    for k,old in before.items():
        row = after[k]
        if old["status"]!="unsupported":
            compare(old,row,k)
            retained[k] = row
        elif row["status"]=="unsupported":
            compare(old,row,k)
            refused.append(k)
        else:
            added[k] = row
    return dict(unchanged=len(retained),retained=sha(retained),refused=sorted(refused),
                added={k:measurements(v) for k,v in added.items()},results=sha(after))


def verify_new(rows,reference,limit,active,target,lines):
    for k in active:
        r = rows[k]
        if target:
            verify_target(r,reference[k],target)
        else:
            verify_line(r,limit)
        counters(r)
        require(r["status"]=="completed" and r["depth"] and r["line"],k)
        for it in r["iterations"]:
            tag = sha([k,it["line"],it["score"]])
            lines[tag] = (tag,active[k],it,50)


def grade(godot,baseline,engine,out,*,expanded=BOUNDARY):
    verified(baseline)
    info = checked(engine)
    out.mkdir()
    boards = read(baseline/"boards.json")
    active = {k:boards[k] for k in expanded}
    other = sorted(set(UNSUPPORTED+BOUNDARY)-set(expanded))
    lines = {}
    report = dict(source=info["source"],parent=digest(BASELINE),script=digest(Path(__file__)),profiles={})
    tests = {t["id"]:t for t in long_jobs(boards)}
    shallow = trial(engine/"checks",boards)
    save(out/"five.json",shallow)
    report["five"] = preserve(read(baseline/"five.json"),shallow)
    compare(other,report["five"]["refused"])
    verify_new(shallow,{},5,active,0,lines)
    for label,target in TARGETS.items():
        rows = run(engine,[dict(t,target=target) for t in tests.values()])
        results = dict(zip(tests,rows))
        save(out/(label+".json"),results)
        record = preserve(read(baseline/(label+".json")),results)
        compare(other,record["refused"])
        report["profiles"][label] = record
        if label=="maximum": reference = results
        verify_new(results,reference,7,active,target,lines)
    report["replay"] = replay(godot,out,list(lines.values()))
    if ARCHIVE.exists() and set(expanded)==set(BOUNDARY):
        prior = read(ARCHIVE)
        for k in ("parent","five","profiles","replay"): compare(prior[k],report[k])
    save(out/"search.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","baseline","engine","out"): parser.add_argument("--"+k,required=True,type=Path)
    parser.add_argument("--new",nargs="+",choices=(*UNSUPPORTED,*BOUNDARY),default=BOUNDARY)
    args = parser.parse_args()
    result = grade(*(p.resolve() for p in (args.godot,args.baseline,args.engine,args.out)),expanded=args.new)
    print(result["replay"])

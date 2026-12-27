"""Check the opening pilot's desktop evidence and write a separate release receipt."""
import argparse
from pathlib import Path
from statistics import median

from build_dupre_engine import LIB
from check_dupre_book_handoff import ARCHIVE as CLOCK
from check_dupre_native import compare
from check_dupre_opening_limits import LIMITS, PROBES, compare_controls
from check_dupre_opening_package import ARCHIVE as INVALID, FIXTURES, TEST
from check_dupre_opening_scene import sources
from dupre_opening_package import ROOT, controller, validate, version
from dupre_opening_scene import GROUPS, MODES
from dupre_supplement import digest, read, require, save
from qualify_dupre_lab import summary
from run_dupre_challenger import stable

PLAN = ROOT/"protocol.json"
EVIDENCE = (ROOT/"headless.json",ROOT/"window.json",INVALID)


def timed(rows):
    times = sorted(v["commit_us"] for v in rows)
    return dict(count=len(rows),median_us=median(times),maximum_us=times[-1],
                p95_us=times[(95*len(rows)+99)//100-1],p99_us=times[(99*len(rows)+99)//100-1],
                total_us=sum(times))


def measure(batch):
    rows = {(g+"/"+k):v for g,b in batch.items() for k,v in b.get("rows",{}).items()}
    regular = {k:v for k,v in rows.items() if v["player"]=="regular"}
    compare({"mixed/giant22/0","mixed/queen20/0"},set(regular))
    faulty = {r["injected"]:r["player"] for r in rows.values() if r["injected"]}
    compare({"expire":"emergency","late":"worker","zero":"worker"},faulty)
    normal = {k:v for k,v in rows.items() if not v["injected"] and v["player"]!="regular"}
    compare(64,len(normal))
    require(all(v["player"]=="worker" and not v["fallback"] and v["commit_us"]<=7_000_000
                for v in normal.values()),"Unexpected late move or fallback")
    starts = [v for k,v in normal.items() if "/start/" in k]
    compare(32,len(starts))
    short = [v for v in normal.values() if v["book"]["hit"]]
    require(short and all(v["book"]["enabled"] and v["depth"]==0 and v["book"]["checked"] in (5,6)
                          for v in short),"Missing or mislabeled shortcut")
    require(all(r["book"]["hit"] or r["depth"]>=6 for r in starts),"Unsearched opening")
    compare(8,sum(not v["book"]["enabled"] for v in starts))
    compare(["g5f4","@f7c3"],[rows["plans/"+k+"/0"]["move"] for k in ("engulf.4","grant.0")])
    grant = rows["plans/grant.0/0"]
    compare(["strategy_win","rook"],[grant["verification"],grant["choices"][0]["option"]])
    full = [v for v in normal.values() if not v["book"]["hit"]]
    return rows,dict(normal=timed(list(normal.values())),openings=timed(starts),book=timed(short),
                     searched=summary(full),regular=timed(list(regular.values())),forced=faulty,
                     frames=sum(v["frames"]["frames"] for v in normal.values()),
                     gaps_over_50ms=sum(v["frames"]["over_50ms"] for v in normal.values()),
                     max_gap_us=max(v["frames"]["max_us"] for v in normal.values()))


def compare_runs(a,b,invalid,release,limits=None):
    compare(list(GROUPS),read(PLAN)["panels"])
    compare({release},{r["release"] for r in (a,b,invalid)})
    compare([False,True],[a["rendered"],b["rendered"]])
    compare([digest(TEST),digest(Path("tools/check_dupre_opening_package.py")),
             digest(Path("tools/check_dupre_lab_package.py"))],
            [invalid[k] for k in ("test","script","helper")])
    compare([dict(id=k,warning=w,disabled=True,regular=True,loaded=False,ready=True)
             for k,w in FIXTURES.items()],invalid["outcomes"])
    reports,groups = {},[]
    for name,r in (("headless",a),("window",b)):
        compare(sources(),r["sources"])
        compare(list(GROUPS),list(r["batches"]))
        compare([112,67],[r["decisions"],r["checked"]])
        require(r["answers"]["strategies"]>=1,"Missing grant strategy")
        compare({"hazards/duel.black/0":"unverified_fallback","hazards/duel.white/0":"deadline"},
                r["answers"]["exceptions"])
        rows,reports[name] = measure(r["batches"])
        groups.append(rows)
    compare(a["answers"],b["answers"])
    if limits is None: limits = read(LIMITS)
    compare(version()["worker"],limits["worker"])
    reports["manual_depths"] = compare_controls(a,b,limits)
    first,second = groups
    compare(list(first),list(second))
    for k,v in first.items():
        if v["player"]=="regular": continue
        def comparable(row):
            return stable({f:x for f,x in row.items() if f not in ("frames","status_text")})
        compare(comparable(v),comparable(second[k]),k)
    for key in MODES:
        x,y = [r["batches"][key]["cases"] for r in (a,b)]
        compare(list(x),list(y))
        for label,series in x.items():
            compare(len(series),len(y[label]))
            for i,(m,n) in enumerate(zip(series,y[label])):
                # Only the three timed manual trials are independently
                # reconstructed at both recorded work limits above.
                if (key,label) in PROBES:
                    m,n = (dict(row,depth=None) for row in (m,n))
                compare(m,n,label+str(i))
    return reports


def evidence():
    return {str(p):digest(p) for p in (*EVIDENCE,CLOCK,PLAN,LIMITS,Path(__file__),
                                       Path("tools/check_dupre_opening_scene.py"))}


def certify(godot,package,out):
    data = validate(package,godot)
    for build in read(CLOCK)["mark"]["stage"]["buffered"].values():
        compare(controller(build["controller"]),data["controller"])
    report = compare_runs(*(read(p) for p in EVIDENCE),package.name)
    record = dict(version=version(),release=package.name,rules=data["rules"],worker=data["files"][LIB],
                  godot=data["godot"],evidence=evidence(),measured=report)
    require(not out.exists(),"Write a fresh receipt")
    save(out,record)
    return record


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","package","out"): parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    print(certify(cli.godot.resolve(),cli.package.resolve(),cli.out.resolve())["release"])

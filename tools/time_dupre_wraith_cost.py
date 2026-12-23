"""Measure ordinary five-ply work on identical positions, with balanced build order."""
import argparse
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_horizon import ROOT as HORIZON
from dupre_wraith_targets import MIXED
from run_dupre_challenger import stable
from run_dupre_native_settlement import native
from time_dupre_wraith_pursuit import child_seconds

ROOT = HORIZON.parent/"cost"
BASE = MIXED.with_name("cost.json")
LOCK = HORIZON/"checks.json"


def engines(handoff,mixed,horizon):
    old,new = read(BASE),read(LOCK)["build"]
    paths = dict(six=handoff/"checks",mixed=mixed/"checks",pair=horizon/"pair/checks",
                 risk=horizon/"pair-risk/checks")
    expected = dict(six=old["old"],mixed=old["queue"],pair=new["pair"]["compiler"]["binary"],
                    risk=new["pair-risk"]["compiler"]["binary"])
    compare(expected,{k:digest(p) for k,p in paths.items()})
    return paths


def panel(worker):
    original = read(BASE)
    public = {r["id"]:r["position"] for r in read(worker/"inventory/grade.out")}
    requests = [dict(position=public[k.split(".")[0]],depth=5,work=-1,ms=-1,witness=True)
                for k in original["boards"]]
    compare(original["inputs"],sha(requests))
    return requests


def schedule(names):
    # Each build appears twice at each slot and follows every other build
    # twice. The second block uses the opposite position traversal.
    compare(4,len(names))
    block = [[names[(i+j)%4] for j in (0,1,3,2)] for i in range(4)]
    return block+block[::-1]


def ratios(pairs,baseline,variant):
    result = {}
    for resource in ("elapsed_us","cpu_us"):
        values = [row[variant][resource]/row[baseline][resource] for row in pairs]
        result[resource] = dict(median=round(median(values),5),higher=sum(v>1 for v in values),
                                 blocks=[round(median(s),5) for s in (values[:4],values[4:])])
    return result


def measure(paths,requests):
    original = read(BASE)
    compare(original["inputs"],sha(requests))
    def sample(exe,reverse):
        start = child_seconds()
        rows = native(exe,"search",requests[::-1] if reverse else requests)
        cpu = round(1e6*(child_seconds()-start))
        if reverse: rows.reverse()
        compare(original["decisions"],sha(stable(rows)))
        compare(original["commands"],sum(r["resolutions"] for r in rows))
        elapsed = [r["iterations"][-1]["elapsed_us"] for r in rows]
        return dict(elapsed_us=sum(elapsed),cpu_us=cpu,positions=elapsed)

    for exe in paths.values(): sample(exe,False)
    pairs = []
    for i,order in enumerate(schedule(list(paths))):
        row = {name:sample(paths[name],i>=4) for name in order}
        pairs.append(row)
        print(i+1,[(k,r["elapsed_us"],r["cpu_us"]) for k,r in row.items()],flush=True)
    report = {k:ratios(pairs,"mixed",k) for k in paths if k!="mixed"}
    report["risk_over_six"] = ratios(pairs,"six","risk")
    if "pair" in paths:
        report["risk_over_pair"] = ratios(pairs,"pair","risk")
    if "split" in paths:
        report["split_over_risk"] = ratios(pairs,"risk","split")
        report["split_over_six"] = ratios(pairs,"six","split")
    print(report,flush=True)
    return dict(inputs=original["inputs"],decisions=original["decisions"],work=original["commands"],
                engines={k:digest(p) for k,p in paths.items()},boards=original["boards"],pairs=pairs,ratios=report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("handoff","mixed","horizon","worker","out"):
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--split",type=Path,help="Second trial with the split engine replacing the ordering control")
    parser.add_argument("--reverse",action="store_true",help="Reverse build labels in the balanced schedule")
    args = parser.parse_args()
    folder = args.out.resolve()
    require(Path.cwd()!=folder and Path.cwd() not in folder.parents,"Use a new temporary directory")
    folder.mkdir()
    paths = engines(args.handoff,args.mixed,args.horizon)
    if args.split:
        compare(read(ROOT/"checks.json")["builds"]["split"]["search"],digest(args.split/"checks"))
        paths = dict(six=paths["six"],mixed=paths["mixed"],risk=paths["risk"],split=args.split/"checks")
    if args.reverse:
        paths = dict(reversed(list(paths.items())))
    save(folder/"cost.json",measure(paths,panel(args.worker)))

"""Compare two observed desktop runs. Never publish a candidate from one run alone."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from check_dupre_lab import GROUPS, sources
from check_dupre_lab_package import ARCHIVE as INVALID, FIXTURES, TEST
from check_dupre_native import compare
from dupre_lab_package import LIB, ROOT, validate, version
from dupre_supplement import digest, read, require, save

HEADLESS = ROOT/"headless.json"
WINDOW = ROOT/"window.json"
EVIDENCE = (HEADLESS,WINDOW,INVALID)


def summary(entries):
    return dict(count=len(entries),depths=dict(Counter(str(r["depth"]) for r in entries)),
                median_us=median(r["commit_us"] for r in entries),max_us=max(r["commit_us"] for r in entries),
                frames=sum(r["frames"]["frames"] for r in entries),
                gaps_over_50ms=sum(r["frames"]["over_50ms"] for r in entries),
                max_gap_us=max(r["frames"]["max_us"] for r in entries))


def compare_runs(a,b,invalid,release):
    compare({release},{r["release"] for r in (a,b,invalid)})
    compare([False,True],[a["rendered"],b["rendered"]])
    compare(digest(TEST),invalid["test"])
    compare(digest(Path("tools/check_dupre_lab_package.py")),invalid["script"])
    compare([dict(id=k,warning=w,disabled=True,regular=True,loaded=False,ready=True)
             for k,w in FIXTURES.items()],invalid["outcomes"])
    reports = {}
    groups = []
    for name,r in (("headless",a),("window",b)):
        compare(sources(),r["sources"])
        compare(list(GROUPS),list(r["batches"]))
        compare([108,63],[r["decisions"],r["checked"]])
        compare([344,1290,23],[r["replay"][k] for k in ("lines","actions","verified_replies")])
        rows = {k:v for item in r["batches"].values() for k,v in item.get("rows",{}).items()}
        groups.append(rows)
        regular = {k:v for k,v in rows.items() if v["player"]=="regular"}
        compare({"giant22/0","queen20/0"},set(regular))
        normal = [v for v in rows.values() if not v["injected"] and v["player"]!="regular"]
        compare(60,len(normal))
        require(all(v["player"]=="worker" and not v["fallback"] and v["commit_us"]<=7_000_000 for v in normal),
                "Unexpected late move or fallback")
        compare({"expire","late","zero"},{v["injected"] for v in rows.values() if v["injected"]})
        openings = [v for k,v in rows.items() if k.startswith("start/")]
        require(len(openings)==30 and all(v["depth"]>=6 for v in openings),"Missing openings")
        reports[name] = dict(normal=summary(normal),openings=summary(openings),regular=summary(list(regular.values())))
    compare(a["answers"],b["answers"])
    compare(a["replay"],b["replay"])
    first,second = groups
    compare(list(first),list(second))
    for k,v in first.items():
        if v["player"]=="regular": continue
        fields = [f for f in v if f not in ("commit_us","think_us","return_us","frames","status_text")]
        compare([v[f] for f in fields],[second[k][f] for f in fields],k)
    for key in ("controls","ownership"):
        x,y = [r["batches"][key]["cases"] for r in (a,b)]
        compare(list(x),list(y))
        for label,series in x.items():
            compare(len(series),len(y[label]))
            for i,(m,n) in enumerate(zip(series,y[label])):
                # Manual Think can hit its clock a ply earlier in a window.
                if label=="held" and key=="controls":
                    require(min(m["depth"],n["depth"])>=5,"Held search lost depth")
                    reports["manual_depths"] = [m["depth"],n["depth"]]
                    n = dict(n,depth=m["depth"])
                compare(m,n,label+str(i))
    return reports


def certify(godot,package,out):
    data = validate(package,godot)
    report = compare_runs(*(read(p) for p in EVIDENCE),package.name)
    record = dict(version=version(),release=package.name,rules=data["rules"],worker=data["files"][LIB],
                  godot=data["godot"],evidence={p.name:digest(p) for p in EVIDENCE},measured=report)
    require(not out.exists(),"Write a fresh receipt")
    save(out,record)
    return record


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","package","out"): parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    print(certify(cli.godot.resolve(),cli.package.resolve(),cli.out.resolve())["release"])

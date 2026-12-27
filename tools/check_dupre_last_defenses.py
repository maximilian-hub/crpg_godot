"""Verify which actual worker decisions avoid a forced loss through the recorded finish."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_resistance as referee
from check_dupre_cannon_depth import ARCHIVE as ROOK,resolve
import check_dupre_extended_clock as clock
from check_dupre_native import compare
from check_dupre_split_escape import ARCHIVE as ESCAPE,FOCUS
from dupre_supplement import digest,read,require,save,sha
from time_dupre_last_defenses import ARCHIVE,CANNON,PLAN,PRIOR,cases,panel


def known(study,cannon):
    # The same move text can stand for different answers or cooldowns.
    # Index by the full settled position and the remaining objective.
    checked = {}
    def add(k,board,status,source):
        v = checked.setdefault((k,board),dict(status=status,source=source))
        compare(v["status"],status)
    for k,v in study.items(): add(k,sha(v["after"]),"won","record")
    archive = read(ROOK)
    compare(read(cannon/ROOK.name),archive)
    compare(archive["case"],sha(study[CANNON]))
    children = read(cannon/"children.json")
    compare(archive["children"],sha(children))
    for n,p in children.items():
        label = archive["proof"][n]["status"]
        if label!="open": add(CANNON,sha(p),label,"cannon")
    split = read(ESCAPE)
    compare(split["initial"],sha(study[FOCUS]["position"]))
    for node in split["choices"].values():
        tag = node["position"]
        label = split["tests"]["defense"][tag]["status"]
        if label!="open": add(FOCUS,tag,label,"split")
    return checked


def judge(godot,study,rows,positions,prior,solver,out):
    queries = {}
    for row in rows.values():
        k = row["key"]
        p = positions[row["board"]]
        compare(row["board"],sha(p))
        key = sha([k,row["board"]])
        if key not in queries:
            entry = prior.get((k,row["board"]))
            if entry is None:
                depth = study[k]["question"]["depth"]-1
                entry = dict(resolve(godot,out,solver,key,p,depth),source="fresh")
            queries[key] = entry
        row["verdict"] = queries[key]["status"]
        row["evidence"] = key
    return queries


def summarize(rows):
    report = {}
    for r in rows.values():
        bins = report.setdefault(r["key"],{}).setdefault(r["pace"],{}).setdefault(r["player"],[])
        bins.append(r)
    for modes in report.values():
        for players in modes.values():
            for a,v in players.items():
                compare(3,len(v))
                live = [r for r in v if not r["error"] and r["actual"]=="worker" and r["us"]<=7_000_000]
                players[a] = dict(reliable=clock.reliable(v),moves=dict(Counter(r["move"] for r in v)),
                                  verdicts=dict(Counter(r["verdict"] for r in v)),timely=len(live),
                                  defenses=sum(r["verdict"]=="survives" for r in live))
    return report


def audit(godot,book,direct,trial,source,played,cannon,finder,solver,out):
    version = referee.layout(finder,solver)["version"]
    compare(read(PRIOR)["meta"]["version"],version)
    study = cases(source)
    proved = known(study,cannon)
    stamp,items,rows,queries = clock.unpack(*panel(study),book,direct,trial,source,played,plan=PLAN)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        meta = clock.verify(godot,book,trial,folder,rows,items,queries)
        positions = read(folder/"positions.json")
    compare(meta["positions"],sha(positions))
    save(out/"positions.json",positions)
    results = judge(godot,study,rows,positions,proved,solver,out)
    rates = summarize(rows)
    report = dict(plan=digest(PLAN),method=digest(Path(__file__)),grade=digest(Path(clock.__file__)),
        series=sha(stamp),header=stamp["header"],solver=version,sample=sha(study),
        previous=[digest(p) for p in (PRIOR,ROOK,ESCAPE)],tests=rows,decisions=rates,resistance=results,
        overall=clock.overview(rows)["all"],**meta)
    save(out/ARCHIVE.name,report)
    for k,values in rates.items():
        for pace,arms in values.items(): print(k,pace,arms)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","direct","trial","source","played","cannon","finder","solver","out")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in paths))

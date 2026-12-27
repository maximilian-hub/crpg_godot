"""Compare four frozen Classic engines on independent material and on familiar families."""
import argparse
from collections import Counter
from pathlib import Path

import check_dupre_center as center
import check_dupre_four as four
from check_dupre_four_transfer import compare_depths, disposition
import check_dupre_lessons as practice
from check_dupre_native import compare
import dupre_lessons_transfer as pool
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = practice.ROOT/"challenge-checked.json"


def verify_set(folder):
    lock = read(pool.ARCHIVE)
    compare(lock,read(folder/pool.ARCHIVE.name))
    h,s = lock["header"],lock["sample"]
    for k,p in (("practice",practice.ARCHIVE),("previous",pool.old.ARCHIVE),("plan",pool.PLAN),
                ("script",Path(pool.__file__)),("driver",pool.DRIVER),("rules",pool.four.ORACLE)):
        compare(h[k],digest(p))
    spec = read(pool.PLAN)
    for tag in spec["new"]:
        mark = h["graphs"][tag]
        compare(mark,read(folder/tag/"verified.json"))
        compare(mark["values"],digest(folder/tag/"graph.bin"))
        compare(mark["header"]["trial"],digest(folder/tag/"trial.cpp"))
    boards = read(folder/"boards.json")
    compare([s["n"],s["ids"]],[len(boards),sha(boards)])
    hashes = [digest(folder/("trial-"+str(i)+".json")) for i in range(0,s["pool"],32)]
    compare(s["records"],sha(hashes))
    counts = Counter()
    seen = set()
    for k,r in boards.items():
        p,tag = r["position"],r["tag"]
        compare(r["key"],pool.encode(p,r["side"],tag))
        compare(k,r["group"]+"."+str(r["key"]))
        compare(r["group"],tag+"."+str(r["root"]))
        require(tag in spec[r["family"]] and r["good"] and r["bad"] and not r["immediate"],k)
        counts[r["group"]] += 1
        seen.add(pool.signature(p))
    compare(len(boards),len(seen))
    compare(s["quota"],dict(counts))
    require(0<max(counts.values())<=32,"Invalid sample size")
    return boards


def panel(boards,players):
    measures = {}
    for arm,model in players.items():
        results = four.summary(boards,model)
        results["outcomes"] = Counter(("win" if boards[k]["root"] else "hold")+
                                       " to "+str(v["bounds"]) for k,v in model.items())
        measures[arm] = results
        print(arm,results["n"],results["status"],results["work"],flush=True)
    changes = {}
    for name in ("previous","lookup","center"):
        delta = disposition(boards,players[name],players["learned"])
        print(name,delta["swings"],len(delta["known_deteriorations"]),flush=True)
        changes[name] = delta
    return dict(summaries=measures,changes=changes)


def check(godot,book,source,trial,entry_build,central,fit,candidate,inputs,out):
    version = practice.layout(entry_build,fit,candidate)
    compare(read(practice.ARCHIVE)["version"],version)
    compare(read(center.ARCHIVE)["version"],center.layout(book,trial,entry_build,central))
    pool.four.verified(book,source)
    boards = verify_set(inputs)
    cells = pool.four.table(source/"classic.bin")
    out.mkdir(exist_ok=True)
    players,evidence = {},{}
    for label,location in (("previous",trial),("lookup",entry_build),("center",central),("learned",candidate)):
        print("Checking",label,flush=True)
        model,info = four.grade(godot,out,cells,boards,location/"engine",lookup=label!="previous")
        players[label],evidence[label] = model,info
    order = practice.compare_order(boards,entry_build,fit,candidate)
    compare([evidence[k]["decisions"] for k in ("lookup","learned")],[order["first"],order["second"]])
    middle = compare_depths(boards,entry_build,central)
    groups = {}
    for family in ("new","familiar","all"):
        group = {k:v for k,v in boards.items() if family=="all" or v["family"]==family}
        print(family,flush=True)
        groups[family] = panel(group,{name:{k:v[k] for k in group} for name,v in players.items()})
    rows = {k:dict(group=v["group"],root=v["root"],good=v["good"],bad=v["bad"],
                   players={name:a[k] for name,a in players.items()}) for k,v in boards.items()}
    save(out/ARCHIVE.name,dict(practice=digest(practice.ARCHIVE),prior=digest(center.ARCHIVE),
          inputs=digest(pool.ARCHIVE),script=digest(Path(__file__)),grade=digest(Path(four.__file__)),
          results=groups,cases=rows,evidence=evidence,preference=order,center=middle))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","trial","entry_build","central","fit","candidate","inputs","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

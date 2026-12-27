"""Evaluate a frozen king preference on the reserved files and distinct rook positions."""
import argparse
from collections import Counter
from pathlib import Path

import check_dupre_center as center
import check_dupre_four as four
import dupre_four_transfer as pool
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = pool.ROOT/"confirmation-checked.json"


def disposition(boards,reference,player):
    record = four.changes(reference,player)
    marks = Counter()
    worse = {}
    for k,row in boards.items():
        a,b = reference[k],player[k]
        if a["status"]==b["status"] and a["bounds"]==b["bounds"]: continue
        marks[row["group"]+"/"+a["status"]+" to "+b["status"]] += 1
        if b["bounds"][1]<a["bounds"][0]:
            worse[k] = dict(outcome=row["root"],good=row["good"],prior=a["move"],next=b["move"],
                         prior_bounds=a["bounds"],bounds=b["bounds"],values=[a["score"],b["score"]])
    return dict(record,groups=marks,known_deteriorations=worse)


def verify_set(folder):
    seal = read(pool.ARCHIVE)
    compare(seal,read(folder/pool.ARCHIVE.name))
    h = seal["header"]
    compare([digest(pool.PLAN),digest(pool.four.DRIVER),digest(pool.four.TRADE),
             digest(Path(pool.__file__)),digest(pool.four.ORACLE)],
            [h["plan"],h["driver"],h["earlier"],h["script"],h["rules"]])
    compare(read(pool.four.TRADE)["inputs"]["driver"],digest(pool.DRIVER))
    records = read(folder/"boards.json")
    compare([len(records),sha(records)],[seal["sample"]["n"],seal["sample"]["decisions"]])
    signatures = [digest(folder/("cases-"+str(i)+".json")) for i in range(0,seal["sample"]["pool"],32)]
    compare(sha(signatures),seal["sample"]["transcripts"])
    counts = Counter()
    for k,meta in records.items():
        compare(meta["key"],pool.encode(meta["position"],meta["side"],meta["kind"],meta["file"]))
        counts[meta["group"]] += 1
        require(meta["bad"] and meta["good"] and not meta["immediate"],k)
    compare(seal["sample"]["kept"],dict(counts))
    return records


def compare_depths(boards,source,experiment):
    jobs = [request(k,r["position"],7) for k,r in boards.items()]
    rows = [run(d/"engine",jobs) for d in (source,experiment)]
    for q,l,r in zip(jobs,*rows):
        center.preferred(q["position"],l,r)
    return sha(rows)


def check(godot,book,source,trial,entry_build,candidate,inputs,out):
    version = center.layout(book,trial,entry_build,candidate)
    compare(read(center.ARCHIVE)["version"],version)
    pool.four.verified(book,source)
    boards = verify_set(inputs)
    cells = pool.four.table(source/"classic.bin")
    out.mkdir(exist_ok=True)
    players,measures,evidence = {},{},{}
    for label,location in (("previous",trial),("lookup",entry_build),("center",candidate)):
        model,stats = four.grade(godot,out,cells,boards,location/"engine",lookup=label!="previous")
        players[label],evidence[label] = model,stats
        measures[label] = four.summary(boards,model)
        print(label,measures[label]["status"],measures[label]["work"],flush=True)
    order = compare_depths(boards,entry_build,candidate)
    results = {}
    for a,b in (("previous","lookup"),("previous","center"),("lookup","center")):
        result = disposition(boards,players[a],players[b])
        results[a+"-"+b] = result
        print(a,b,result["swings"],len(result["known_deteriorations"]),flush=True)
    cases = {k:dict(group=r["group"],root=r["root"],good=r["good"],bad=r["bad"],
             players={a:v[k] for a,v in players.items()}) for k,r in boards.items()}
    save(out/ARCHIVE.name,dict(qualification=digest(center.ARCHIVE),inputs=digest(pool.ARCHIVE),
               script=digest(Path(__file__)),grade=digest(Path(four.__file__)),checks=order,
               summaries=measures,changes=results,cases=cases,evidence=evidence))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","trial","entry_build","candidate","inputs","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

"""Verify common-depth values, full move lists and tactical safety under reordered roots."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_engine_advance import advance
from dupre_lab_play import replay
from dupre_native_coverage import notation, route_key
from dupre_root_order import ARMS, CONDITIONS, CONTROL, PROTOCOL, ROOT, load, positions
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_timed import immediate
from run_dupre_wraith_targets import integers


def primary(m):
    return route_key(m)[:-1]


def inspect(rows,it):
    # A fail-low that returns the best score still cannot replace it.
    winner = None
    for row in rows:
        if row["bound"]=="exact":
            require(not winner or winner["value"]<row["value"],"Replaced without improving")
            winner = row
        else:
            require(row["bound"]=="upper" and winner and row["value"]<=winner["value"],"Invalid fail-low")
    require(winner,"Empty root list")
    compare([it["score"],it["line"][0]],[winner["value"],winner["action"]])
    return Counter(primary(r["action"]) for r in rows)


def audit(ref,r,start,name):
    if ref["status"]=="unsupported":
        compare({"status":"unsupported"},r,name)
        return
    compare(["completed","completed"],[ref["status"],r["status"]],name)
    for row in (ref,r):
        compare([row["depth"]]*3,[len(row["iterations"]),len(row["tables"]),row["attempted"]])
        compare([row["value"],row["line"]],[row["iterations"][-1]["score"],row["iterations"][-1]["line"]])
    before = min(start,r["depth"],ref["depth"])
    compare(ref["iterations"][:before],r["iterations"][:before],name)
    compare(ref["tables"][:before],r["tables"][:before],name)
    legal = inspect(ref["tables"][0],ref["iterations"][0])
    for i,t in enumerate(r["tables"]):
        require(legal==inspect(t,r["iterations"][i]),"Changed legal move list "+name)
        if i<len(ref["tables"]):
            require(legal==inspect(ref["tables"][i],ref["iterations"][i]),"Incomplete control "+name)
            compare(ref["iterations"][i]["score"],r["iterations"][i]["score"],name)
        if i>=start:
            previous = r["iterations"][i-1]["line"][0]
            if not any(v["root"]==previous for v in r["vetoes"]):
                compare(primary(previous),primary(t[0]["action"]),name)
    if ref["verification"] in ("won","retained_win","reply_win"):
        compare(ref["verification"],r["verification"],name)


def choice(r):
    return dict(depth=r["depth"],value=int(r["value"]),work=r["resolutions"],
                move=notation(r["line"][0]),line=[notation(a) for a in r["line"]])


def summary(ref,trial,start,source):
    compare(list(ref),list(trial))
    for k,r in trial.items(): audit(ref[k],r,start,source+"/"+k)
    keys = [k for k,r in trial.items() if "line" in r]
    eq = [k for k in keys if ref[k]["depth"]==trial[k]["depth"]]
    def costs(items):
        return [sum(rows[k]["resolutions"] for k in items) for rows in (ref,trial)]
    ratios = {k:trial[k]["resolutions"]/ref[k]["resolutions"] for k in eq}
    delta = {k:[choice(ref[k]),choice(trial[k])] for k in keys if k not in eq or ref[k]["line"][0]!=trial[k]["line"][0]}
    return dict(n=len(keys),compared=len(eq),cost=costs(keys),same_depth=costs(eq),
        iterations=sum(min(ref[k]["depth"],trial[k]["depth"]) for k in keys),
        fewer=sum(v<1 for v in ratios.values()),more=sum(v>1 for v in ratios.values()),
        median=round(median(ratios.values()),5),worst=max(ratios,key=ratios.get),
        revised=sum(ref[k]["line"][0]!=trial[k]["line"][0] for k in keys),
        variations=sum(ref[k]["line"]!=trial[k]["line"] for k in keys),changes=delta)


def collect(sweep,panels,groups):
    index = read(sweep/"index.json")
    compare([digest(PROTOCOL),digest(Path("tools/dupre_root_order.py")),sha(groups)],
            [index["protocol"],index["script"],index["groups"]])
    compare(index["cases"],{k:sha(v) for k,v in panels.items()})
    cases = {}
    lines,proofs,starts = {},{},{}
    for key in CONDITIONS:
        cases[key] = {}
        ref = load(sweep,key,CONTROL)
        for arm,start in zip(ARMS,(2,4)):
            rs = load(sweep,key,arm)
            data = summary(ref,rs,start,key)
            cases[key][arm] = data
            print(key,arm,data["cost"],data["revised"],data["compared"],flush=True)
            if key=="public":
                data["games"] = {g:[sum(r[k]["resolutions"] for k in ids) for r in (ref,rs)] for g,ids in groups.items()}
            for k,b in rs.items():
                a = ref[k]
                if b["status"]=="unsupported": continue
                p = panels[key][k]
                for r in (a,b):
                    if r["verification"]=="reply_win":
                        proof = sha([p,r["line"],r["proof"]])
                        proofs[proof] = (p,r)
                    for it in r["iterations"]:
                        tag = sha([p,it["line"],it["score"]])
                        lines[tag] = (p,it)
                    if k in data["changes"] or key=="rook":
                        action = r["line"][0]
                        ident = sha([p,action])
                        starts[ident] = (p,[action])
                if k in data["changes"]:
                    for d,r in zip(data["changes"][k],(a,b)): d["safety"] = sha([p,r["line"][0]])
    return cases,lines,proofs,starts


def safety(godot,out,starts):
    after = advance(godot,out/"played",starts)
    requests = {k:dict(id=k,position=row["position"],actor=starts[k][0]["current_turn"]) for k,row in after.items()}
    checks = immediate(godot,out,requests)
    for k,row in checks.items():
        own = requests[k]["actor"]
        row["lost"] = row["status"]=="exposed" or (row["status"]=="terminal" and row["winner"] not in (own,"draw"))
    return checks


def verdict(cases,checks):
    losses = []
    for key,trials in cases.items():
        for name,t in trials.items():
            for k,(a,b) in t["changes"].items():
                if not checks[a["safety"]]["lost"] and checks[b["safety"]]["lost"]: losses.append([key,name,k])
    return losses


def check(godot,baseline,corner,public,sweep,out):
    ps,groups = positions(baseline,corner,public)
    cases,lines,proofs,starts = collect(sweep,ps,groups)
    out.mkdir()
    checks = safety(godot,out,starts)
    record = dict(script=digest(Path(__file__)),index=read(sweep/"index.json"),cases=cases,
                  safety=checks,losses=verdict(cases,checks),verified=replay(godot,out,proofs,lines))
    save(out/"screen.json",record)
    print(record["verified"],"losses",record["losses"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","corner","public","sweep","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

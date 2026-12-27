"""Grade restricted seventh-ply ordering tests against independently scored primary actions."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import probe_dupre_advanced_order as probe
from check_dupre_native import compare
from dupre_advanced_replay import advance,inspect_search,play_lines
from dupre_grants import name,primary
from dupre_match_safety import risks
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha

ARCHIVE = probe.ROOT/"ordering-checked.json"


def truth(result):
    compare([7,"none","completed",7],[result[k] for k in ("depth","verification","status","attempted")])
    compare([7,7],[len(result["tables"]),len(result["iterations"])])
    tables = []
    for rows,it in zip(result["tables"],result["iterations"]):
        values = {}
        for r in rows:
            compare("exact",r["bound"])
            key = primary(r["action"])
            compare(r["value"],values.setdefault(key,r["value"]))
        compare([max(values.values()),exact_value(rows,it["line"][0])],[it["score"]]*2)
        tables.append((values,Counter(primary(r["action"]) for r in rows)))
    compare(result["iterations"][-1]["score"],result["value"])
    return tables


def exact_value(rows,move):
    """Do not credit a different grant or promotion with a primary action's best score."""
    matches = [r["value"] for r in rows if r["action"]==move and r["bound"]=="exact"]
    require(matches and len(set(matches))==1,"Missing or inconsistent score for "+name(move))
    return matches[0]


def bounds(tables,r):
    compare(7,len(r["tables"]))
    for i,(rows,(values,expected)) in enumerate(zip(r["tables"],tables)):
        counts = Counter(primary(v["action"]) for v in rows)
        require(not (counts-expected),"Unknown or duplicated route")
        if i<r["depth"]: require(counts==expected,"Lost legal option")
        for item in rows:
            actual = values[primary(item["action"])]
            claimed = item["value"]
            require(actual==claimed if item["bound"]=="exact" else
                    item["bound"]=="upper" and actual<=claimed,"Unsound bound")
        if i<r["depth"]: compare(max(values.values()),r["iterations"][i]["score"])


def replay(godot,folder,queries):
    """Try the real public commands and every legal immediate reply."""
    actual,links = {},{}
    with TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp)
        for row in advance(godot,root/"moves",list(queries.values())):
            h = row["id"]
            q = queries[h]
            t, = row["turns"]
            move, = q["moves"]
            choices = [{k:v for k,v in a.items() if k!="searched"} for a in t["answers"]]
            a = {k:v for k,v in move.items() if k not in ("promotion","grant")}
            a.update(color=t["actor"],choices=choices,winner=row["result"],next=row["position"]["current_turn"])
            actual[h] = q["position"],dict(played=a,settled=row["position"]),0
            links[h] = sha(a)
        facts,meta = risks(godot,root,actual)
    return links,facts,meta


def evaluate(p,obs,answers,lines,queries):
    oracle = answers["exact"]["full"]
    ref = answers["standard"]["full"]
    tables = truth(oracle)
    _,legal = tables[-1]
    pairs = {}
    def link(r):
        m = r["line"][0]
        h = sha([p,m])
        queries[h] = dict(id=h,position=p,moves=[m],cost=50)
        value = exact_value(oracle["tables"][-1],m)
        return dict(key=h,depth=r["depth"],move=name(m),value=int(value),
                    cost=int(oracle["value"]-value),status=r["status"],
                    visited=len(r["tables"][-1]),work=r["resolutions"])
    for arm,record in answers.items():
        r = record["full"]
        for it in r["iterations"]:
            h = sha([p,it["line"],it["score"]])
            lines[h] = p,it
        if arm=="exact": continue
        require(not r.get("variation"),"Additional post-search trial")
        inspect_search(request("",p,depth=7),r)
        bounds(tables,r)
        for f in ("iterations","tables"): compare(ref[f][:6],r[f][:6])
        if any(e["type"]=="wraith" for e in p["autonomous_entities"]):
            compare(ref,r)
        samples = {}
        for tag,limited in record["limited"].items():
            n = obs[tag]["work"]
            inspect_search(request("",p,depth=7,work=n),limited)
            compare(r["iterations"][:limited["depth"]],limited["iterations"])
            compare(r["tables"][:6],limited["tables"][:6])
            last = limited["tables"][-1]
            compare(r["tables"][-1][:len(last)],last)
            bounds(tables,limited)
            if limited["depth"]==7: compare(r,limited)
            else: compare([6,n],[limited["depth"],limited["resolutions"]])
            samples[tag] = link(limited)
        compare(list(obs),list(samples))
        pairs[arm] = dict(seven=link(r),cuts=samples)
    return dict(searched=sum(legal.values()),separate=oracle["resolutions"],players=pairs)


def comparison(rows,arm,risks):
    totals = Counter()
    for case in rows.values():
        control = case["players"]["standard"]
        candidate = case["players"][arm]
        totals["positions"] += 1
        a,b = control["seven"],candidate["seven"]
        totals["full_work"] += b["work"]
        totals["work_saved"] += a["work"]-b["work"]
        totals["different_at_seven"] += a["key"]!=b["key"]
        delta = 0
        for tag,x in control["cuts"].items():
            y = candidate["cuts"][tag]
            old,new = risks[x["key"]],risks[y["key"]]
            totals["observations"] += 1
            totals["complete"] += y["depth"]==7
            totals["partial"] += y["status"]=="partial_comparison"
            totals["correct"] += y["cost"]==0
            totals["missed_points"] += y["cost"]
            totals["improved"] += y["cost"]<x["cost"]
            totals["worse"] += y["cost"]>x["cost"]
            totals["lost_best"] += x["cost"]==0 and y["cost"]>0
            totals["unsafe"] += not new["safe"]
            totals["new_loss"] += old["safe"] and not new["safe"]
            totals["lost_depth"] += y["depth"]<x["depth"]
            totals["less_hp"] += new["hp"]<old["hp"]
            totals["changed"] += x["key"]!=y["key"]
            delta += x["cost"]-y["cost"]
        totals["better_boards"] += delta>0
        totals["worse_boards"] += delta<0
    return dict(totals)


def review(godot,base,folder):
    boards,cuts = probe.panels()
    known = set(read(probe.KNOWN)["positions"])
    require(known<set(boards),"Missing investigated positions")
    versions,answers,tests,queries,lines = {},{}, {},{},{}
    for arm in probe.TRIALS:
        versions[arm],answers[arm] = probe.trial(base,folder,arm,existing=True)
    for k,p in boards.items():
        tests[k] = evaluate(p,cuts[k],{v:q[k] for v,q in answers.items()},lines,queries)
    actions,facts,meta = replay(godot,folder,queries)
    for k,r in tests.items():
        standard = r["players"]["standard"]["cuts"]
        for tag,x in standard.items():
            submitted = cuts[k][tag]
            evidence = facts[x["key"]]
            compare([submitted[t] for t in ("action","safe","hp","status","work")],
                    [actions[x["key"]],evidence["safe"],evidence["hp"],x["status"],x["work"]],tag)
    with TemporaryDirectory(dir=folder) as tmp:
        _,trace = play_lines(godot,Path(tmp),lines,set())
    groups = {"all":tests,"known":{k:r for k,r in tests.items() if k in known},
              "additional":{k:r for k,r in tests.items() if k not in known}}
    summary = {label:{arm:comparison(g,arm,facts) for arm in probe.ARMS} for label,g in groups.items()}
    report = dict(probe=digest(Path(probe.__file__)),review=digest(Path(__file__)),known=digest(probe.KNOWN),
                  versions=versions,results=tests,safety=meta,replay=trace,risks=facts,summary=summary)
    save(folder/ARCHIVE.name,report)
    for k,s in summary["all"].items(): print(k,s)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","build","out"): cli.add_argument("--"+k,required=True,type=Path)
    args = cli.parse_args()
    review(args.godot.resolve(),args.build.resolve(),args.out.resolve())

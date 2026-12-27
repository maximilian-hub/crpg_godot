"""Play and audit seven-ply trades without confusing a solved leaf with a solved root."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_entry as entry
from build_dupre_entry import ROOT, layout
from check_dupre_ending_trial import identify
from check_dupre_entry_cases import ARCHIVE as RULES
from check_dupre_extended_depth import validate
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import advance, name
from dupre_lab_play import replay as certificates
from dupre_match_safety import first
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from solve_dupre_endings import table, verified

PLAN = ROOT/"exchanges.json"
ARCHIVE = ROOT/"exchanges-checked.json"


def confirm(cells,p,it,r,enabled):
    end = r["position"]
    n = len(it["line"])
    known = enabled and entry.encode(end) is not None
    if known:
        d = entry.value(cells,end)
        compare(d,it["ending_distance"])
        expected = entry.adjusted(d,end["current_turn"],p["current_turn"],n)
    else:
        require("ending_distance" not in it,"Unjustified ending")
        expected = r["score"]
    compare(expected,int(it["score"]),r["id"])
    require(n==it["depth"] or known or end["battle"]["over"],"Truncated unsolved forecast")
    return known


def inspect(p,arm,r,choices):
    brief = validate(p,r,7)
    require(r["status"]=="completed" and not r["stop"],"Unexpected cutoff")
    compare(r.get("ending_distance"),r["iterations"][-1].get("ending_distance"))
    move = r["line"][0]
    option, = [v for v in choices if v["action"]==move]
    if "terminal" in option:
        compare(option["terminal"],p["current_turn"])
        status = "immediate"
    elif "distance" in option: status = identify(option["distance"])
    else: status = "outside"
    if arm=="previous": require("ending_probes" not in r,"Unexpected transfer")
    if status=="win" and arm=="trial":
        # The second iteration includes a real defensive reply. Every
        # subsequent score for that route must keep the exact distance.
        compare(option["scores"][0],int(r["value"]))
    return dict(status=status,move=name(move),distance=option.get("distance"),value=r["value"],
                verified=r["verification"],depth=r["depth"],length=len(r["line"]),tail=r.get("ending_distance"),
                line=brief["forecast"],work=r["resolutions"],probes=r.get("ending_probes",0))


def summarize(cases):
    def arms(r):
        return [r["players"][arm] for arm in ("previous","trial")]
    changes = {k:v for k,v in cases.items() if len({r["move"] for r in arms(v)})>1}
    result = dict(n=len(cases),changed=len(changes),
        transitions=Counter(" to ".join(r["status"] for r in arms(v)) for v in changes.values()))
    for key in ("previous","trial"):
        rows = [c["players"][key] for c in cases.values()]
        wins = {k:c["players"][key] for k,c in cases.items() if c["can_win"] and not c["immediate"]}
        result[key] = dict(status=Counter(r["status"] for r in rows),work=sum(r["work"] for r in rows),
            probes=sum(r["probes"] for r in rows),used=sum(r["probes"]>0 for r in rows),
            tail=sum(r["tail"] is not None for r in rows),verified=Counter(r["verified"] for r in rows),
            available=len(wins),entered=sum(r["status"]=="win" for r in wins.values()),
            declined=[k for k,r in wins.items() if r["status"]!="win"],
            unsafe=[k for k,c in cases.items() if not c["players"][key]["risks"]["safe"]])
    return result


def search(godot,book,source,trial,entry_build,controls,out):
    verified(book,source)
    version = layout(book,trial,entry_build)
    cells = table(source/"classic.bin")
    boards = entry.cases()
    reference = read(controls/"reference.json")
    prior = read(RULES)
    compare(prior,read(controls/RULES.name))
    compare([prior["header"],prior["version"],prior["reference"]["answers"]],
            [reference["header"],version,sha(reference["answers"])])
    compare(prior["header"]["positions"],sha(boards))
    out.mkdir(exist_ok=True)
    questions = [request(k,p,7) for k,p in boards.items()]
    engines = dict(previous=trial/"engine",trial=entry_build/"engine")
    results = {a:run(folder,questions) for a,folder in engines.items()}
    jobs,lines,detail,trees,quick = {},{},{},{},{}
    cases = {}
    for i,q in enumerate(questions):
        k = q["id"]
        p = q["position"]
        choices = reference["answers"][k]
        models = {}
        for arm,answers in results.items():
            r = answers[i]
            model = models[arm] = inspect(p,arm,r,choices)
            key = k+"/"+arm
            if r["verification"]!="none": trees[key] = p,r
            if r["verification"]=="reply_win": quick[key] = p,r
            for it in r["iterations"]:
                h = sha([p,it["line"]])
                lines[h] = dict(id=h,position=p,moves=it["line"],cost=50)
                detail.setdefault(h,[]).append((p,it,arm=="trial"))
            code = sha([p,r["line"][0]])
            jobs[code] = dict(id=code,position=p,moves=r["line"][:1],cost=50)
            model["command"] = code
        cases[k] = dict(immediate=any("terminal" in r for r in choices),
                    can_win=any(r.get("distance",0)>0 for r in choices),players=models)
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        claims = prove(godot,folder/"claims",trees)
        short = certificates(godot,folder,quick,{})
        risks,coverage,settled = first(godot,folder,jobs)
        played = advance(godot,folder,list(lines.values()))
        hits = sum(confirm(cells,p,it,r,enabled) for r in played for p,it,enabled in detail[r["id"]])
    positions = {}
    for k,c in cases.items():
        for model in c["players"].values():
            key = model.pop("command")
            p = settled[key]
            code = model["board"] = sha(p)
            compare(p,positions.setdefault(code,p))
            model["risks"] = risks[key]
            if model["distance"] is not None:
                compare(model["distance"],entry.back(entry.value(cells,p)))
    summary = summarize(cases)
    sample = dict(distinct=len(played),lines=sum(map(len,detail.values())),commands=sum(r["work"] for r in played),
                  ending_scored=hits,results=sha(played),trees=sha(claims),short=short,coverage=coverage)
    save(out/"positions.json",positions)
    save(out/ARCHIVE.name,dict(confirmed=digest(RULES),script=digest(Path(__file__)),plan=digest(PLAN),
        inputs=sha(questions),results=sha(results),cases=cases,positions=sha(positions),summary=summary,replay=sample))
    print(summary,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","trial","entry_build","controls","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    search(*(getattr(args,k).resolve() for k in keys))

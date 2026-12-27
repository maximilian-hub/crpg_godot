"""Finish every observed partial comparison from the unaided clock and display panels."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path

from analyze_dupre_advanced_records import answer
from check_dupre_advanced import ARCHIVE as SEARCH
from check_dupre_native import compare
from dupre_advanced_arena import batch
from dupre_advanced_package import ROOT
from dupre_advanced_replay import play_lines,safety
import dupre_advanced_display as display
from dupre_grants import name,primary
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers

PANELS = ("clock","middles","display")
ARCHIVE = ROOT/"cutoffs-checked.json"


def samples(source):
    """Only submissions from the recorded, sealed builds can trigger a test."""
    positions,records,inputs = {},{},{}
    for panel in PANELS:
        path = ROOT/(panel+"-checked.json")
        data = read(path)
        inputs[panel] = digest(path)
        base = source/("play-"+panel)
        selected = defaultdict(list)
        for tag,row in data["rows"].items():
            if row.get("player","advanced")=="advanced" and row["status"]=="partial_comparison":
                selected[tag.split("/")[0]].append((tag,row))
        if panel!="display":
            log = read(base/"complete.json")
            compare(data["inputs"],sha(log))
        for label,items in selected.items():
            if panel=="display":
                scene = display.game(base/label,True)
                compare(data["groups"][label]["seal"]["results"],sha(scene))
                turns = {label+"/"+r["id"]+"/0":r for r in scene["results"]}
            else:
                sig,rows = batch(base,label,read(base/label/"in.json"))
                compare(log["marks"][label],sig)
                turns = {label+"/"+t["id"]:t for r in rows for t in r["turns"]}
            for tag,row in items:
                t = turns[tag]
                f = t["forecast"]
                k = row["case"]
                p = t["public"]
                compare(p,positions.setdefault(k,p))
                pair = f["pair"]
                compare([row["depth"],"partial_comparison",row["us"],row["work"],row["depth"]+1],
                        [f["depth"],f["status"],t["commit_us"],f["resolutions"],pair["depth"]])
                compare([pair["prior"]["action"],pair["alternative"]["action"]],
                        [f["iterations"][-1]["line"][0],f["line"][0]])
                compare([6,"exact","exact","maximum"],[row["depth"],pair["prior"]["bound"],
                                                       pair["alternative"]["bound"],row["pace"]])
                records[panel+"/"+tag] = dict(case=k,pair=pair,us=row["us"],work=row["work"])
    return inputs,positions,records


def verify(rows,full,scored):
    """The submitted move can beat the incumbent even if another move was still waiting."""
    values = scored["tables"][-1]
    order = full["tables"][-1]
    require(all(item["bound"]=="exact" for item in values),"Missing exact root score")
    require(Counter(primary(r["action"]) for r in order)==Counter(primary(r["action"]) for r in values),
            "Different legal moves in the two full searches")
    compare([7,full["value"],"none",full["iterations"][-1]["score"]],
            [scored["depth"],scored["value"],scored["verification"],scored["value"]])
    def rank(action):
        return next(i for i,r in enumerate(order,1) if r["action"]==action)
    def value(action):
        matching = {r["value"] for r in values if r["action"]==action}
        require(len(matching)==1,"Missing or ambiguous action")
        return next(iter(matching))
    for sample in rows.values():
        pair = sample["pair"]
        old,new = [pair[k] for k in ("prior","alternative")]
        compare([value(old["action"]),value(new["action"])],[old["value"],new["value"]])
        require(new["value"]>old["value"] and new["value"]<=full["value"],"Bad handoff")
        require(rank(new["action"])<=pair["completed_roots"],"Outside the completed prefix")
    before = full["iterations"][-3]["line"][0]
    best = full["line"][0]
    compare(full["value"],value(best))
    return dict(roots=len(order),best=name(best),score=value(best),rank=rank(best),
                five=name(before),five_at_seven=value(before),work=full["resolutions"],
                separate=scored["resolutions"],table=sha(values),order=sha(order),
                assessed=[dict(move=name(r["action"]),value=r["value"]) for r in values])


def run(godot,build,source,out):
    inputs,boards,rows = samples(source)
    header = read(SEARCH)["header"]
    exe = build/"engine/checks"
    compare(header["binary"],digest(exe))
    out.mkdir(exist_ok=True)
    checks,lines,starts = {},{},{}
    for k,p in sorted(boards.items()):
        q = request(k,p,depth=7)
        print("Completing",k,flush=True)
        # Match the integral Godot wire representation of the timed samples.
        completed = integers(answer(exe,header["binary"],q,out))
        print("Scoring each action",k,completed["resolutions"],flush=True)
        exact = integers(answer(exe,header["binary"],dict(q,exact=True),out))
        observed = {tag:r for tag,r in rows.items() if r["case"]==k}
        result = checks[k] = verify(observed,completed,exact)
        for tag,r in observed.items():
            pair = r["pair"]
            r["margin"] = pair["alternative"]["value"]-pair["prior"]["value"]
            r["missed"] = result["score"]-pair["alternative"]["value"]
        for table in (completed,exact):
            for it in table["iterations"]:
                lines[sha([p,it["line"],it["score"]])] = p,it
        tests = [("five",completed["iterations"][-3]["line"][0]),("best",completed["line"][0])]
        for r in observed.values():
            for field in ("prior","alternative"): tests.append((field,r["pair"][field]["action"]))
        result["moves"] = {}
        for field,a in tests:
            h = sha([p,a])
            starts[h] = dict(id=h,position=p,moves=[a],cost=50)
            result["moves"][name(a)] = h
        print(k,result["best"],result["score"],result["rank"],flush=True)
    replay,meta = play_lines(godot,out/"lines",lines,set())
    compare(set(lines),set(replay))
    risks,trace,_ = safety(godot,out,starts)
    result = dict(method=digest(Path(__file__)),version=header,inputs=inputs,samples=rows,positions=checks,
                  replay=meta,risks=risks,safety=trace)
    save(out/ARCHIVE.name,result)
    print(len(rows),len(boards),Counter(r["missed"] for r in rows.values()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","build","source","out"): cli.add_argument("--"+k,type=Path,required=True)
    opts = cli.parse_args()
    run(opts.godot.resolve(),opts.build.resolve(),opts.source.resolve(),opts.out.resolve())

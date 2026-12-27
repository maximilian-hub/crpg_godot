"""Resolve held and queued preview commands at their recorded interruption points."""
import argparse
from pathlib import Path

from build_dupre_book import players
from check_dupre_native import compare
from dupre_deeper_order import run
from dupre_grants import replay
from dupre_native_coverage import notation, request
from dupre_opening_package import ROOT
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_display import game, state

LIMITS = ROOT/"limits.json"
PROBES = (("controls","queued"),("controls","held"),("ownership","held"))


def inspect(engine,case,forecasts):
    r, = case["moves"]
    info = r["info"]
    compare(["worker","maximum",0,7,"",False,{}],
            [info["player"],info["pace"],info["target"],info["depth_cap"],info["fallback"],
             info["book"]["hit"],info["book"]["proposed"]])
    p = r["source"]
    clock = info["stop"]=="clock"
    q = dict(request("",p,7,info["work"] if clock else -1),target=0)
    q["id"] = sha(q)
    a, = run(engine,[q])
    compare(["work" if clock else "",info["depth"],info["work"],7,info["verification"]],
            [a["stop"],a["depth"],a["resolutions"],a["attempted"],a["verification"]])
    piece, = [v for v in p["pieces"] if v["id"]==a["line"][0]["piece_id"]]
    compare(r["action"],dict(a["line"][0],color=p["current_turn"],piece_type=piece["type"]))
    # A timed check can fire before entering one more node while the
    # work guard interrupts at the next command. Store both counters.
    require(0<=a["nodes"]-info["nodes"]<=int(clock),"Different search path")
    if a["status"]=="partial_comparison":
        pair = a["pair"]
        old,new = pair["prior"],pair["alternative"]
        compare([a["depth"]+1,"exact","exact",a["iterations"][-1]["line"][0],a["line"][0]],
                [pair["depth"],old["bound"],new["bound"],old["action"],new["action"]])
        require(old in a["tables"][-1] and new in a["tables"][-1] and new["value"]>old["value"],
                "Weak comparison")
    else:
        compare(["last_completed" if clock else "completed",a["line"]],[a["status"],a["iterations"][-1]["line"]])
    for it in a["iterations"]:
        forecasts[sha([p,it["line"],it["score"]])] = p,it,False
    return dict(depth=a["depth"],stop=info["stop"],selection=a["status"],work=a["resolutions"],
                nodes=info["nodes"],work_nodes=a["nodes"],elapsed_us=info["elapsed_us"],
                source=state(p),move=notation(r["action"]),settled=state(r["settled"]),input=q["id"],
                complete=[sha(it) for it in a["iterations"]],scores=[it["score"] for it in a["iterations"]],
                partial=a.get("pair"))


def checked(record,log,name,section,key):
    probe = log[name][section+"/"+key]
    group = record["batches"][section]
    r, = group["cases"][key]
    compare([group["raw"],r["depth"],r["move"],r["source"],r["settled"],"worker","maximum"],
            [probe[k] for k in ("raw","depth","move","source","settled")]+[r["player"],r["pace"]])
    d = r["depth"]
    clock = d<7
    compare("clock" if clock else "completed",probe["stop"])
    require(5<=d<=7 and 0<probe["elapsed_us"]<=7_000_000 and
            len(probe["complete"])==len(probe["scores"])==d,"Control lost depth or time")
    require((probe["selection"] in ("last_completed","partial_comparison") if clock
            else probe["selection"]=="completed"),"Inconsistent interruption")
    return probe


def compare_controls(headless,window,limits):
    compare(digest(Path(__file__)),limits["verifier"])
    observations = {}
    for section,key in PROBES:
        a,b = [checked(report,limits,name,section,key) for name,report in (("headless",headless),("window",window))]
        d = min(a["depth"],b["depth"])
        compare(a["scores"][:d],b["scores"][:d])
        compare(a["complete"][:d],b["complete"][:d])
        observations[section+"/"+key] = [a["depth"],b["depth"]]
    return observations


def check(godot,book,headless,window,out):
    engine,_,build = players(book)
    out.mkdir()
    review = dict(verifier=digest(Path(__file__)),worker=build["library"])
    forecasts = {}
    for name,folder in (("headless",headless),("window",window)):
        data = {}
        for section,key in PROBES:
            raw = game(folder/section,name=="window")
            case, = [r for r in raw["results"] if r["id"]==key]
            data[section+"/"+key] = dict(inspect(engine,case,forecasts),raw=sha(raw))
        review[name] = data
    review["replay"] = replay(godot,out,forecasts)
    return review


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","headless","window","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys))
    print(result["replay"])
    save(cli.out/LIMITS.name,result)

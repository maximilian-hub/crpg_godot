"""Reproduce desktop actions from held thoughts, manual play and prompt ownership tests."""
import argparse
from pathlib import Path

from check_dupre_advanced import calculate
from check_dupre_advanced_targets import engine
from check_dupre_native import compare
from check_dupre_opening_limits import PROBES
from dupre_advanced import ROOT
from dupre_advanced_budget import settings
from dupre_advanced_live import new_memory, profile
from dupre_advanced_replay import proofs
from dupre_loops import hinted
from dupre_native_coverage import notation, request
from dupre_opening_scene import MODES
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_display import game, state

LIMITS = ROOT/"limits.json"


def questions(records):
    for section,raw in records.items():
        for case in raw["results"]:
            stores = new_memory()
            for i,row in enumerate(case.get("moves",[])):
                info = row["info"]
                if not info: continue
                compare(["worker",""],[info["player"],info["fallback"]])
                p = row["source"]
                mode = info["pace"]
                limits = profile(info,{k:v["depth"] for k,v in settings().items()})
                q = dict(request("",p,work=info["work"] if info["stop"]=="clock" else -1),**limits)
                if info["book"].get("proposed"): q["opening"] = dict(action=info["book"]["proposed"])
                store = stores[p["current_turn"]]
                prior = store.earlier(p,"opening" in q)
                compare(prior,info.get("tried",[]))
                store.submit(dict(actual="worker",played=row["action"],public=p))
                q["id"] = sha(q)
                q = hinted(q,prior)
                label = section+"/"+case["id"]+"/"+str(i)
                if (section,case["id"]) in PROBES:
                    compare(["maximum",False,[],0],[mode,"opening" in q,prior,i])
                yield label,row,q


def inspect(row,q,r):
    info = row["info"]
    p = row["source"]
    clock = info["stop"]=="clock"
    expected = "work" if clock else "" if info["stop"]=="completed" else info["stop"]
    compare([expected,info["work"],info["verification"],info["depth"]],
            [r["stop"],r["resolutions"],r["verification"],0 if r["stop"]=="book" else r["depth"]])
    # Time can expire on entry to a node before the next billable resolution.
    require(0<=r["nodes"]-info["nodes"]<=int(clock),"Different node sequence")
    selected = dict(r["line"][0])
    piece, = [v for v in p["pieces"] if v["id"]==selected["piece_id"]]
    for field in ("promotion","grant"):
        if field in selected:
            option = selected.pop(field)
            if info.get("choice_owner")!="human":
                require(any(c["owner"]==p["current_turn"] and c["option"]==option
                            for c in row["choices"]),"Missing selected option")
    compare(row["action"],dict(selected,color=p["current_turn"],piece_type=piece["type"]))
    require(0<info["elapsed_us"]<=7_000_000,"Manual action exceeded the deadline")
    if clock:
        require(r["status"] in ("last_completed","partial_comparison"),"No verified interruption")
    else: compare("completed",r["status"])
    return dict(depth=info["depth"],stop=info["stop"],selection=r["status"],work=r["resolutions"],
                nodes=info["nodes"],work_nodes=r["nodes"],elapsed_us=info["elapsed_us"],
                source=state(p),move=notation(row["action"]),settled=state(row["settled"]),input=q["id"],
                pace=info["pace"],complete=[sha(it) for it in r["iterations"]],
                scores=[it["score"] for it in r["iterations"]],partial=r.get("pair"))


def compare_controls(headless,window,limits):
    compare(digest(Path(__file__)),limits["verifier"])
    for name,record in (("headless",headless),("window",window)):
        seen = []
        for section in MODES:
            batch = record["batches"][section]
            compare(batch["record"]["results"],limits["seals"][name][section])
            for label,rows in batch["cases"].items():
                for i,row in enumerate(rows):
                    if row["player"]!="worker": continue
                    key = section+"/"+label+"/"+str(i)
                    seen.append(key)
                    probe = limits[name][key]
                    fields = ("move","source","settled","pace","depth")
                    compare([row[k] for k in fields],[probe[k] for k in fields],key)
                    if (section,label) in PROBES:
                        d = probe["depth"]
                        require(5<=d<=9 and len(probe["complete"])==len(probe["scores"])==d,
                                "Insufficient search in "+key)
        compare(seen,list(limits[name]))
        compare(33,len(seen))
    observations = {}
    for k,a in limits["headless"].items():
        b = limits["window"][k]
        if a["source"]==b["source"]:
            d = min(len(a["complete"]),len(b["complete"]))
            compare(a["scores"][:d],b["scores"][:d],k)
            compare(a["complete"][:d],b["complete"][:d],k)
        if k.endswith("/0") and tuple(k.split("/")[:2]) in PROBES:
            compare(a["source"],b["source"])
            observations[k] = [a["depth"],b["depth"]]
    compare(len(PROBES),len(observations))
    return observations


def review(godot,book,table,build,headless,window,out):
    version = engine(book,table,build)
    out.mkdir(exist_ok=True)
    report = dict(verifier=digest(Path(__file__)),version=version,seals={})
    jobs,uses = {},{}
    for name,folder in (("headless",headless),("window",window)):
        raw = {s:game(folder/s,name=="window") for s in MODES}
        report["seals"][name] = {s:sha(v) for s,v in raw.items()}
        uses[name] = {}
        for label,row,q in questions(raw):
            compare(q,jobs.setdefault(q["id"],q))
            uses[name][label] = row,q
    answers = dict(zip(jobs,calculate(build/"engine/checks",list(jobs.values()),out,"work")))
    compare(len(jobs),len(answers))
    for name,rows in uses.items():
        report[name] = {k:inspect(r,q,answers[q["id"]]) for k,(r,q) in rows.items()}
        print(name,len(rows),flush=True)
    report["claims"] = proofs(godot,out,table,jobs,answers)
    save(out/LIMITS.name,report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("godot","book","table","build","headless","window","out")
    for name in names: parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    review(*(getattr(args,n).resolve() for n in names))

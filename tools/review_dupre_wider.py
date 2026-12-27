"""Revisit the disagreements after the wider test. No new timing credit."""
import argparse
from pathlib import Path

from build_dupre_combined import engines
from check_dupre_native import compare
from check_dupre_wider import HORIZONS, REPORT
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_engine_cases import group, resource
from dupre_gain_wide import ORACLE, compare_result
from dupre_grants import advance, extra, name, replay
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

ROOT = REPORT.parent
SCRIPT = ROOT/"response.gd"
PLAN = ROOT/"disputes.json"
ARCHIVE = ROOT/"disputes-results.json"
DEEP = HORIZONS[-2:]


def disputes(q):
    """If any candidate weakens the result include the whole position."""
    events = q["boards"]["events"]
    cases, selected = {},{}
    for k,r in q["boards"]["decisions"].items():
        played = r["events"]
        refs = [events[t] for a in ("historic","live") for t in played[a]]
        limit = min(t["exposure"] for t in refs)
        why = {}
        for a,tags in played.items():
            if a in ("historic","live"): continue
            for tag in tags:
                e = events[tag]
                flags = compare_result(k,e,refs)
                if e["exposure"]>limit: flags.append("exposure")
                if flags: why[e["name"]] = flags
        if not why and k!="fork14": continue
        cases[k] = dict(limit=limit,reasons=why)
        for ids in played.values():
            for tag in ids: selected[tag] = k
    return cases,selected


def minimax(node,actor):
    if "value" in node:
        require("settled" in node and "answers" not in node,"Incomplete response")
        return node["value"]
    require(node["owner"] in ("white","black") and node["answers"],"Unknown owner or empty prompt")
    choose = max if node["owner"]==actor else min
    options = [minimax(a["reply"],actor) for a in node["answers"]]
    return {k:choose(t[k] for t in options) for k in options[0]}


def facts(p,actor):
    weights = dict(bishop=3,knight=3,rook=5,queen=9)
    material,hp,majors = 0,0,{}
    for t in p["pieces"]:
        own = t["color"]==actor
        if t["type"].endswith("_king"):
            if own: hp = t["current_hp"]
            continue
        material += (1 if own else -1)*weights.get(t["type"],1)
        if own and t["type"] in ("rook","queen"): majors[t["id"]] = t["type"]
    return dict(material=material,hp=hp,majors=majors,winner=p["battle"]["result"])


def witnesses(godot,out,q,source,cases,selected):
    jobs = read(source/"live.forward/play.json")
    compare(q["inputs"]["games"]["live/forward"]["inputs"],sha(jobs))
    positions = {t["id"]:t["position"] for t in jobs}
    events = q["boards"]["events"]
    tasks = []
    for tag,k in selected.items():
        compare(q["inputs"]["positions"]["digest"][k],sha(positions[k]))
        e = events[tag]
        compare(tag,sha([k,e["move"]]))
        tasks.append(dict(id=tag,position=positions[k],played=e["move"],fork=k=="fork14",exposure=cases[k]["limit"]))
    rows = integers(group(godot,out/"replies",tasks,resource(SCRIPT)))
    compare(list(selected),[r["id"] for r in rows])
    after,proofs = {},{}
    for row in rows:
        tag = row["id"]
        e = events[tag]
        p = row["after"]
        compare([e["board"],e["replies"]],[sha(p),row["count"]])
        compare([e["after"][t] for t in ("material","hp")],[facts(p,e["actor"])[t] for t in ("material","hp")])
        k = selected[tag]
        gap = e["exposure"]>cases[k]["limit"] or (k=="fork14" and not e["worst"]["fork"])
        compare(bool(gap or not e["worst"]["safe"]),bool(row["examples"]))
        for example in row["examples"]:
            compare(example["grade"],minimax(example["choice_tree"],e["actor"]))
            compare(example["name"],name(example["move"]))
        after[tag] = p
        proofs[tag] = row["examples"]
    return after,proofs


def search(folder,boards):
    tasks,handles = {},{}
    for tag,p in boards.items():
        if p["battle"]["over"]: continue
        for cap in DEEP:
            t = request("",p,cap)
            key = sha(t)
            tasks[key] = dict(t,id=key)
            handles[tag,cap] = key
    results = dict(zip(tasks,run(folder,list(tasks.values()))))
    compare(len(tasks),len(results))
    for (_,cap),key in handles.items():
        r = results[key]
        extra(r)
        compare(["completed",""],[r["status"],r["stop"]])
        require(r["depth"]==cap or r["verification"] in ("won","retained_win","reply_win","strategy_win"),
                "Unverified early conclusion")
    return {h:results[k] for h,k in handles.items()},{k:(t["position"],results[k]) for k,t in tasks.items()}


def follow(godot,out,after,proofs,events,raw):
    """Issue the actual first reply and any separate, unambiguous counterexamples."""
    jobs,origins = {},{}
    def add(tag,m,label):
        key = sha([tag,m])
        jobs[key] = dict(id=key,position=after[tag],moves=[m],cost=50)
        origins.setdefault(key,dict(tag=tag,move=m,source=[]))["source"].append(label)
        return key
    for (tag,cap),r in raw.items():
        e = events[tag]
        forecast = e["replies_by_cap"][str(cap)]
        compare([forecast["value"],forecast["line"]],[-int(r["value"]),[name(m) for m in r["line"]]])
        add(tag,r["line"][0],str(cap))
    forced = {}
    for tag,examples in proofs.items():
        for t in examples:
            # Preserve a whole tree for a compound witness. For a single
            # forced settlement, demand the identical board on replay too.
            if "settled" in t["choice_tree"]:
                key = add(tag,t["move"],"witness")
                forced[key] = t["choice_tree"]["settled"]
    rows = advance(godot,out,list(jobs.values()))
    boards = {}
    for r in rows:
        key = r["id"]
        p = r["position"]
        if key in forced:
            compare(forced[key],dict(p,random_states=forced[key]["random_states"]))
        boards[key] = p
    return boards,origins

def certify(godot,out,results):
    lines,short = {},{}
    for key,(p,r) in results.items():
        if r.get("verification")=="reply_win": short[key] = p,r
        for it in r["iterations"]:
            lines[sha([p,it["line"],it["score"]])] = p,it,False
    wins = prove(godot,out/"trees",results)
    return dict(searched=len(results),stamp=sha(results),strategies=sha(wins),verified=len(wins),
                short=certificates(godot,out,short,{}),lines=replay(godot,out,lines))


def investigate(godot,folder,source,out):
    out.mkdir()
    q = read(REPORT)
    _,engine,_ = engines(folder)
    compare(q["inputs"]["build"],read(folder/"builds.json"))
    compare(q["boards"]["oracle"],digest(ORACLE))
    events = q["boards"]["events"]
    cases,selected = disputes(q)
    print("Review",cases,flush=True)
    after,proofs = witnesses(godot,out,q,source,cases,selected)
    raw,first = search(engine,after)
    boards,origins = follow(godot,out,after,proofs,events,raw)
    fresh,second = search(engine,boards)
    inspect = out/"check"
    inspect.mkdir()
    results = certify(godot,inspect,{**first,**second})
    responses,jobs = {},[]
    for k,p in boards.items():
        origin = origins[k]
        tag = origin["tag"]
        e = events[tag]
        actor = e["actor"]
        answers = {}
        for cap in DEEP:
            if p["battle"]["over"]: break
            r = fresh[k,cap]
            sign = 1 if p["current_turn"]==actor else -1
            old = raw[tag,cap]["line"]
            same = str(cap) in origin["source"] and len(old)>1
            line = [name(m) for m in r["line"]]
            answers[str(cap)] = dict(depth=r["depth"],value=sign*r["value"],forecast=name(old[1]) if same else None,
                                     followed=(old[1]==r["line"][0]) if same else None,line=line,
                                     verification=r["verification"])
            jobs.append(dict(id=k+str(cap),position=p,moves=r["line"][:1],cost=50))
        responses[k] = dict(**origin,case=selected[tag],action=e["name"],reply=name(origin["move"]),
                            position=sha(p),facts=facts(p,actor),answers=answers)
    final = out/"first"
    final.mkdir()
    for row in advance(godot,final,jobs):
        k,cap = row["id"][:-1],row["id"][-1]
        r = responses[k]
        r["answers"][cap]["facts"] = facts(row["position"],events[r["tag"]]["actor"])
    return dict(report=digest(REPORT),scripts={p.name:digest(p) for p in (Path(__file__),SCRIPT,PLAN)},
                cases=cases,examples=proofs,responses=responses,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("godot","folder","source","out"): parser.add_argument("--"+field,type=Path,required=True)
    args = parser.parse_args()
    report = investigate(args.godot.resolve(),args.folder.resolve(),args.source.resolve(),args.out.resolve())
    save(args.out/ARCHIVE.name,report)
    print(report["results"])

"""Check emergency ordering separately from the first fully searched result."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_engine import ROOT as ENGINE, SRC, checked
from check_dupre_minotaur import ARCHIVE as RULES
from check_dupre_native import compare
from dupre_engine_cases import group, primary, resource
from dupre_native_coverage import request, notation
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha

ROOT = ENGINE/"reserve"
LOCK = ROOT/"protocol.json"
ORACLE = ROOT/"escape.gd"
ARCHIVE = ROOT/"checks.json"


def panel(rules):
    """Bind the public inputs and Godot answers to the full conformance panel."""
    ref = read(RULES)
    compare(ref,read(rules/"rules.json"))
    roots = [r for i in range(0,ref["leaves"]["roots"]["boards"],12) for r in read(rules/str(i)/"grade.out")]
    compare(ref["optimized"]["report"]["transcripts"],sha(roots))
    main = [r["initial"]["position"] for r in roots]
    pos,truth = [],[]
    for i in range(0,ref["leaves"]["children"]["boards"],512):
        root = rules/("children"+str(i))
        pos.extend(t["position"] for t in read(root/"grade.json"))
        truth.extend(read(root/"grade.out"))
    data = dict(roots=(main,[primary(r) for r in roots]),children=(pos,truth))
    for name,(positions,answers) in data.items():
        record = ref["leaves"][name]
        compare(record["positions"],sha(positions))
        compare(record["truth"],sha(answers))
    return data


def risky(panels):
    result = {}
    for name,(positions,answers) in panels.items():
        ref = read(RULES)["leaves"][name]["ordering_risks"]
        for p,t in zip(positions,answers):
            if t["id"] in ref: result[t["id"]] = p
    compare(8,len(result))
    return result


def index(actions,move):
    actual = {k:v for k,v in move.items() if k not in ("color","promotion")}
    return next(i for i,v in enumerate(actions) if {k:t for k,t in v.items() if k!="color"}==actual)


def batch(exe,jobs):
    return [r for off in range(0,len(jobs),128) for r in run_search(exe,jobs[off:off+128])]


def all_zero(engines,positions,truth):
    requests = [request(t["id"],p,7,0) for t,p in zip(truth,positions)]
    report = {}
    for name,folder in engines.items():
        counts = Counter()
        indices = []
        for row,t in zip(batch(folder/"checks",requests),truth):
            compare(["unverified_fallback",0,0,[],"work",None],[row[k] for k in
                    ("status","depth","resolutions","iterations","stop","value")],t["id"])
            move, = row["line"]
            i = index(t["legal"],move)
            indices.append(i)
            for key in ("wins","losses","prompts"): counts[key] += i in t[key]
        report[name] = dict(counts,indices=sha(indices))
        if name=="before":
            old = indices
        else:
            changed = [t["id"] for t,a,b in zip(truth,old,indices) if a!=b]
            report[name]["changed"] = changed
            for t,a,b in zip(truth,old,indices):
                require(a not in t["wins"] or b in t["wins"],"Lost win "+t["id"])
                require(b not in t["losses"] or a in t["losses"],"New immediate loss "+t["id"])
    compare(report["after"],report["guard"])
    return report


def cuts(exe,positions,truth):
    requests = [request(k,p,2) for k,p in positions.items()]
    deep = batch(exe,requests)
    rows = {}
    for (k,p),full,t in zip(positions.items(),deep,truth):
        compare(k,t["id"])
        compare(2,full["depth"])
        moves = [r["action"] for r in t["actions"]]
        actor = p["current_turn"]
        d = full["iterations"][0]["resolutions"]
        tests = [request(k,p,2,work) for work in range(d+1)]
        status = Counter()
        interim = []
        for work,r in enumerate(batch(exe,tests)):
            compare(work,r["resolutions"])
            compare(int(work==d),r["depth"])
            if work<d: compare(["unverified_fallback",None],[r["status"],r["value"]])
            m = r["line"][0]
            outcome = t["actions"][index(moves,m)]
            group = "holds" if outcome["survives"] else (
                "immediate_loss" if outcome["winner"] not in ("","draw",actor) else "reply_loss")
            if work<d: status[group] += 1
            interim.append([notation(m),group])
        rows[k] = dict(legal=len(moves),holds=sum(a["survives"] for a in t["actions"]),
                       zero=interim[0],first=interim[-1],one_ply=d,interruptions=dict(status),
                       deep=notation(full["line"][0]),value=full["value"],cuts=sha(interim))
    return dict(positions=rows,complete=sha(deep))


def check(godot,rules,before,source,engine,sanitized,out):
    out.mkdir()
    compare(read(RULES)["source"],checked(before,source)["source"])
    active = checked(engine)["source"]
    compare(active,checked(sanitized)["source"])
    require("-fsanitize=address,undefined" in checked(sanitized)["drivers"]["checks"]["flags"],"Guard")
    versions = dict(before=before,after=engine,guard=sanitized)
    panels = panel(rules)
    risks = risky(panels)
    save(out/"positions.json",risks)
    rows = group(godot,out/"answers",[dict(id=k,position=p) for k,p in risks.items()],resource(ORACLE))
    report = dict(source=active,sources={resource(p):digest(p) for p in (LOCK,ORACLE,RULES,Path(__file__))},
                  boards=sha(risks),answers=sha(rows),replies=sum(r["replies"] for r in rows),
                  choices=sum(r["choices"] for r in rows))
    for name,(positions,answers) in panels.items():
        report[name] = all_zero(versions,positions,answers)
        print(name,report[name]["after"],flush=True)
    for name,folder in versions.items():
        report[name] = cuts(folder/"checks",risks,rows)
    compare(report["after"],report["guard"])
    compare(report["before"]["complete"],report["after"]["complete"])
    for k,v in report["after"]["positions"].items():
        compare("holds" if v["holds"] else "reply_loss",v["zero"][1],k)
        require("immediate_loss" not in v["interruptions"],"Self-defeat "+k)
        if v["holds"]: compare({"holds":v["one_ply"]},v["interruptions"])
    save(out/"checks.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","rules","before","source","engine","sanitized","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(check(*(getattr(args,k).resolve() for k in keys))["replies"],"replies")

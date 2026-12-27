"""Challenge earlier wins on both colors and compare all seven-ply controls."""
import argparse
from pathlib import Path

from build_dupre_book import players
from build_dupre_planned import ROOT, layout
from check_dupre_horizon import ARCHIVE as SEALED, inputs
from check_dupre_native import compare
from dupre_grants import OPTIONS, advance, extra, name
from dupre_native_coverage import request, route_key
from dupre_native_depth import run_search, stable
from dupre_proofs import goal, verified
from dupre_strategy import LABEL
from dupre_supplement import digest, read, require, save, sha
from guard_dupre_planned import GUARD, TICKS, controls
from run_dupre_native_settlement import native

PROMOTIONS = ["queen","rook","bishop","knight"]
REPORT = ROOT/"checked.json"
GUARDS = ROOT/"interruptions.json"


def selected(first):
    require(("grant" in first)!=("promotion" in first),"Missing or extra choice")
    if "grant" in first:
        require(first["kind"]==1 and first["grant"] in OPTIONS,"Unknown grant")
        return "movement_type_grant",first["grant"],OPTIONS.index(first["grant"])+1
    require(first["kind"]==0 and first["promotion"] in PROMOTIONS,"Unknown promotion")
    return "promotion",first["promotion"],PROMOTIONS.index(first["promotion"])+1


def claim(p,r):
    compare(["completed","",LABEL,2,2,2,2,2,999998,3,3],
            [r["status"],r["stop"],r["verification"],r["depth"],r["attempted"],len(r["iterations"]),
             len(r["tables"]),len(r["line"]),int(r["value"]),r["strategy_size"],r["strategy_work"]])
    compare(3,len(r["strategy"]))
    require(not r.get("proof") and not r.get("replay_work") and not r.get("pair"),"Conflicting certification")
    winner,finish = r["line"]
    require("grant" not in finish and "promotion" not in finish,"Unexpected second choice")
    _,_,token = selected(winner)
    compare(token,r["strategy"][1])
    require(all(type(n)==int and n>0 for n in r["strategy"]),"Non-player command")
    compare([r["value"],r["line"],r["resolutions"]-3],
            [r["iterations"][-1][k] for k in ("score","line","resolutions")])
    require(any(t["bound"]=="exact" and t["action"]==winner and t["value"]==r["value"]
                for t in r["tables"][-1]),"Unverified primary")
    require(not any(t["root"]==winner for t in r["vetoes"]),"Refuted strategy")
    extra(r)
    return goal(p,p["current_turn"],True,2,limit=3),dict(status="candidate",work=3,tokens=r["strategy"])


def confirm(p,r,tree,line):
    first,finish = r["line"]
    kind,option,token = selected(first)
    actor = p["current_turn"]
    s = tree["summary"]
    compare([actor,token,3,0,1,2,1,2,{actor:1},{actor+"/"+kind:1}],
            [tree["side"],tree["tokens"][1],s["selected"],s["all"],s["leaves"],s["actions"],
             s["prompts"],s["latest"],s["results"],s["answers"]])
    root, = s["roots"]
    reply, = root["replies"]
    compare(route_key(first)[:-1],route_key(root["action"])[:-1])
    compare(route_key(finish),route_key(reply))
    compare([actor,3,999998],[line["result"],line["work"],line["score"]])
    a,b = line["turns"]
    compare([actor,actor,1,0,[]],[a["actor"],b["actor"],a["passes"],b["passes"],b["answers"]])
    compare([dict(kind=kind,option=option,owner=actor,searched=True)],a["answers"])


def prefix(a,b):
    compare([a[k][:2] for k in ("iterations","tables")],[b[k] for k in ("iterations","tables")])
    compare(a["iterations"][1]["line"],b["line"])


def controls_off(exe,jobs):
    return stable(native(exe,"control",[{k:v for k,v in t.items() if k!="id"} for t in jobs]))


def detailed(godot,out,engines,boards):
    tasks = [request(k,p,7) for k,p in boards.items()]
    old,new,san = engines
    samples,checks,answers,records,lines = {},{},{},{},[]
    cuts = []
    for q in tasks:
        k,p = q["id"],q["position"]
        a, = run_search(old,[q])
        b, = run_search(new,[q])
        prefix(a,b)
        compare([a["line"],a["value"]],[b["line"],b["value"]])
        compare([b],run_search(san,[q]))
        checks[k],answers[k] = claim(p,b)
        records[k] = b
        lines.append(dict(id=k,position=p,moves=b["line"],cost=50))
        work = b["resolutions"]
        requests = [dict(q,work=n) for n in range(work-3,work+1)]
        results = run_search(new,requests)
        compare(results,run_search(san,requests))
        for n,r in enumerate(results[:-1]):
            compare([work-3+n,n,2,2,"work","last_completed","none",b["line"]],
                    [r["resolutions"],r.get("strategy_work",0),r["depth"],r["attempted"],r["stop"],r["status"],
                     r["verification"],r["line"]])
            require(not {"strategy","strategy_size"}.intersection(r),"Premature publication")
            prefix(a,r)
        compare(b,results[-1])
        cuts.append(sha(results))
        samples[k] = dict(moves=[name(m) for m in b["line"]],actor=p["current_turn"],commands=[a["resolutions"],work],
                          score=b["value"],tokens=b["strategy"],previous=sha(a),result=sha(b))
    exact = [dict(q,depth=3,exact=True) for q in tasks]
    compare(run_search(old,exact),run_search(new,exact))
    compare(controls_off(old,tasks),controls_off(new,tasks))
    proofs = verified(godot,out/"verification",checks,answers)
    transcript = advance(godot,out,lines)
    for v in transcript:
        k = v["id"]
        confirm(boards[k],records[k],proofs[k],v)
    save(out/"complete.json",records)
    return dict(tests=samples,inputs=sha(tasks),cuts=cuts,transcript=sha(transcript),proofs=sha(proofs))


def regression(old,new,baseline,direct,selected_cases):
    tasks = list(inputs(read(baseline/"boards.json"),direct))
    control = read(SEALED)["regression"]
    compare(control["inputs"],sha(tasks))
    refs,results,changes = [],[],{}
    for i in range(0,len(tasks),16):
        group = tasks[i:i+16]
        a,b = [run_search(exe,group) for exe in (old,new)]
        for q,x,y in zip(group,a,b):
            if x==y:
                compare(x,y)
                continue
            k = q["id"]
            key = k+"/"+str(q["work"])
            require(k in selected_cases,"Additional change "+key)
            item = selected_cases[k]
            want = item["commands"][1]
            prefix(x,y)
            compare(item["result"],sha(y))
            require(q["work"]>=want,"Unbudgeted proof")
            changes[key] = [x["resolutions"],y["resolutions"]]
        refs.append(sha(a))
        results.append(sha(b))
        print("Checked",i+len(group),len(tasks),flush=True)
    compare(control["decisions"],sha(refs))
    compare(sorted(k+"/"+str(n) for k in selected_cases for n in (840,150000)),sorted(changes))
    return dict(inputs=sha(tasks),previous=sha(refs),trial=sha(results),differences=changes,cases=len(tasks))


def check(godot,book,trial,baseline,direct,guard,out):
    version = layout(book,trial)
    info = read(guard/GUARDS.name)
    compare([version,digest(GUARD),digest(TICKS),digest(Path("tools/guard_dupre_planned.py"))],
            [info[k] for k in ("build","guard","tick","script")])
    boards = controls(baseline)
    compare(info["inputs"],sha(boards))
    out.mkdir()
    old = players(book)[0]/"checks"
    new = trial/"engine/checks"
    panel = detailed(godot,out,(old,new,trial/"guard/checks"),boards)
    same = regression(old,new,baseline,direct,panel["tests"])
    return dict(build=version,script=digest(Path(__file__)),safety=sha(info),baseline=digest(SEALED),
                regression=same,**panel)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","trial","baseline","direct","guard","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = check(*(getattr(args,k).resolve() for k in paths))
    save(args.out/REPORT.name,result)
    print(result["regression"]["differences"])

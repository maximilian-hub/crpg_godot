"""Verify Slime in an isolated native build. Never install or change the preview."""
import argparse
from collections import Counter
import os
from pathlib import Path
import shlex
import shutil
import subprocess

from check_dupre_native import compare, legal_panel, requests
from dupre_native_coverage import complete, early_win, notation, objective, request, route_key
from dupre_native_depth import (ORACLE, PROOF, canonical, check_counters, compare_bounds,
                                compile_checks, play_request, run_search)
from dupre_native_exchange import search_chunks
from dupre_native_quarterly import Q, reference_inputs, stage_sources
from dupre_native_slime import (ROOT, PACKED, branch_checks, check_execution, controls, handovers, invalid,
                                queen_controls, searches, worker_tasks)
from dupre_native_worker import CORE, W
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_native_generator import SOURCES, compile_driver, counts, inspect, output
from run_dupre_native_promotion import PATCH, validate
from run_dupre_native_search import group, judgment_counts
from run_dupre_native_settlement import SOURCES as STEPS, descendants, native
from run_dupre_native_worker import run

OPENING = PATCH.parent
LIB = "libdupre_worker.dylib"
ARCHIVE = ROOT/"checks.json"


def sources():
    files = [Path("tools")/n for n in ("run_dupre_native_slime.py","dupre_native_slime.py",
             "run_dupre_native_promotion.py","run_dupre_native_settlement.py","run_dupre_native_search.py",
             "dupre_native_depth.py","dupre_native_coverage.py","dupre_native_controls.py")]
    files += [Path("scripts/core/pure/slime_core_rules.gd"),Path("scripts/core/pure/classic_chess_core.gd"),
              Path("scripts/ai/slime_ai_policy.gd"),Path("scripts/ai/slime_split_policy.gd"),
              Path("scripts/ai/dupre_classic_core_backend.gd"),Q.parent/"rules.gd",
              Q.parent/"judgment_oracle.gd",W/"cpu.gd",W/"player.gd",W/"ticket.gd",
              PATCH,OPENING/"worker.json",Q/"checks.json",Path(ORACLE[6:]),Path(PROOF[6:])]
    files += sorted(p for p in ROOT.iterdir() if p.suffix in (".patch",".gd"))
    return {str(p):digest(p) for p in files}


def build(godot, verified, worker, out):
    validate(read(worker/"checks.json"))
    info = read(worker/"checks.json")["worker"]
    compare(info["library"],digest(worker/LIB))
    compare(info["config"],digest(worker/"worker.gdextension"))
    abi = verified/"ext/abi"
    compare(info["abi"],digest(abi/"gdextension_interface.h"))
    compare(info["godot"],output(godot,"--version"))
    src = stage_sources(out)

    def apply(patch):
        subprocess.run(["patch","-f","-F","0","-p1","-i",patch.resolve()],cwd=src,check=True,timeout=20)

    apply(W/"engine.patch")
    apply(PATCH)
    driver = src/"search_checks.cpp"
    driver.write_text(driver.read_text().replace("think(print(request),true)",
                                               "think(print(request),true,Clock::now(),nullptr,nullptr)"))
    inputs = {}
    for p in sorted(src.iterdir()):
        inputs[p.name] = digest(p)
        compare(inputs[p.name],digest(worker/"src"/Q.parent/p.name),p.name)
    apply(ROOT/"slime.patch")
    for name, files in (("generator",SOURCES),("replay",STEPS)):
        compile_driver(out,False,sources=[src/p.name for p in files],name=name)
    compile_checks(out,src)
    compile_checks(out,src,True)
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    compare(info["archive"],digest(archive))
    flags = shlex.split(output("pkg-config","--cflags","libcjson"))
    subprocess.run([os.environ.get("CXX","clang++"),*info["flags"],"-I",abi,"-I",src,"-I",W,
                    *flags,src/"bridge.cpp",W/"worker.cpp",*(src/f.name for f in CORE),
                    archive,"-o",out/LIB],check=True,timeout=180)
    compare(info["deps"],[s.strip() for s in output("otool","-L",out/LIB).splitlines()[2:]])
    shutil.copyfile(worker/"worker.gdextension",out/"worker.gdextension")
    return dict(original=sha(inputs),staged=sha({p.name:digest(p) for p in src.iterdir()}),
                godot=info["godot"],compiler=output(os.environ.get("CXX","clang++"),"--version").splitlines()[0])


def oracle(godot, out, inventory):
    tasks = [dict(id=r["id"],position=r["position"],lines={}) for r in inventory if r["id"] in PACKED]+controls()
    rows = group(godot,out/"rules",tasks,"res://"+str(ROOT/"oracle.gd"))
    compare(list(PACKED),[r["id"] for r in rows[:2]])
    for r in rows[:2]:
        prior = next(t for t in inventory if t["id"] == r["id"])
        compare(prior["position"],r["initial"]["position"])
        compare(prior["actions"],r["initial"]["legal"])
    return rows


def check_rules(out, rows, states, legal, judgments):
    tasks = requests(rows)
    actual = native(out/"replay","replay",tasks)
    compare(rows,actual,"transitions")
    _,sizes = inspect(out/"generator",states,legal)
    public = [r["initial"] for r in rows]
    inspect(out/"generator",[s["position"] for s in public],[s["legal"] for s in public],"public")
    judges = [dict(id=str(i),state=s) for i,s in enumerate(states)]
    compare(judgments,native(out/"checks","judgment",judges),"judgment")
    compare(judgments,native(out/"sanitized","judgment",judges),"sanitized")
    steps = [v for r in rows for step in r["roots"] for v in descendants(step)]
    events = Counter(e["kind"] for step in steps for e in step["events"])
    prompts = Counter(s["choice"]["kind"] for s in states if s["choice"])
    require(set(prompts)=={"split","engulf_release","promotion"},"Missing Slime choice")
    pending = [dict(state=s,commands=[dict(option=[-1,-1]),dict(option="pawn")])
               for s in states if s["choice"]]
    for answers in native(out/"replay","samples",pending):
        require(len(answers)==2 and all(a.get("unchanged") and a["status"]=="rejected" and
                                       not a["events"] for a in answers),"Invalid option accepted")
    # Validate serialized pending choices independently of the original path.
    resume = []
    answers = []
    for step in steps:
        if step["status"]!="pending": continue
        state = dict(step["state"])
        del state["legal"]
        resume.append(dict(state=state,commands=[r["command"] for r in step["answers"]]))
        answers.append(step["answers"])
    compare(answers,native(out/"replay","samples",resume),"resumed")
    return dict(authored=sha(controls()),branches=branch_checks(rows),inputs=sha(tasks),transcript=sha(rows),boards=len(rows),roots=sum(len(r["roots"]) for r in rows),
                transitions=len(steps),events=dict(events),pending=dict(prompts),rejected=2*len(pending),
                resumed=len(resume),sizes=sizes,generator=counts(states,legal),judgment=judgment_counts(judgments))


def search_checks(out, rows, references):
    tasks = searches(rows)
    actual = run_search(out/"checks",tasks)
    compare(actual,run_search(out/"sanitized",tasks),"sanitizers")
    compare([stable(r["search"]) for r in references],[canonical(r) for r in actual],"searches")
    bad = [request(k,p) for k,p in invalid(rows).items()]
    compare([{"status":"unsupported"}]*len(bad),run_search(out/"checks",bad),"invalid")
    # White can complete one ply. The next turn counter overflow must
    # discard the entire result, including that completed prefix.
    edge = dict(rows[0]["initial"]["position"],global_turn_number=2147483647)
    one,two = run_search(out/"checks",[request("edge",edge,d) for d in (1,2)])
    require(complete(one,1) and two==dict(status="unsupported"), "Partial result escaped")
    full = [request(r["id"],r["initial"]["position"]) for r in rows[:2]]
    normal = run_search(out/"checks",full)
    compare(normal,run_search(out/"sanitized",full),"full sanitizer")
    opened = run_search(out/"checks",[dict(t,exact=True) for t in full])
    details = {}
    for t,r,e in zip(full,normal,opened):
        check_counters(r,True)
        details[t["id"]] = dict(legal=len(r["tables"][0]),ties=compare_bounds(r,e),work=r["resolutions"],
                               assumptions=r["assumptions"]["choices"],result=sha(r),exact=sha(e),
                               lines=[dict(score=i["score"],moves=[notation(a) for a in i["line"]])
                                      for i in r["iterations"]])
    return dict(oracles=len(tasks),inputs=sha(tasks),results=sha(actual),rejected=len(bad),
                overflow=[one["depth"],two["status"]],full=details)


def horizon(out, references):
    tasks = queen_controls()
    observed = run_search(out/"checks",tasks)
    compare([stable(r["search"]) for r in references],[canonical(r) for r in observed],"queen control")
    compare(observed,run_search(out/"sanitized",tasks),"queen sanitizer")
    report = {}
    for task,result in zip(tasks,observed):
        check_counters(result,True)
        choices = []
        for table,iteration in zip(result["tables"],result["iterations"]):
            hit,engulf = table[:2]
            a,b = hit["action"],engulf["action"]
            require(all(x["bound"]=="exact" for x in table) and a["kind"]==0 and b["kind"]==1
                    and a["piece_id"]==b["piece_id"] and a["target"]==b["target"],"Expected same target")
            choices.append(dict(contact=hit["value"],engulf=engulf["value"],
                                played=notation(iteration["line"][0])))
        report[task["id"]] = dict(depths=choices,work=result["resolutions"],output=sha(result))
    return report


def regression(out,inventory,worker,public):
    tasks = [request(r["id"],r["position"]) for r in inventory]
    before = run_search(worker/"checks",tasks)
    after = run_search(out/"checks",tasks)
    old = read(Q/"checks.json")["prior"]["accepted"]
    accepted = []
    for t,prior,current in zip(tasks,before,after):
        name = t["id"]
        if name in PACKED:
            compare(dict(status="unsupported"),prior)
            require(complete(current,5),"Unfinished Slime position")
        else:
            compare(prior,current,name)
        if complete(current,5) or early_win(current):
            accepted.append(name)
        else:
            compare(dict(status="unsupported"),current,name)
    compare(sorted(old+list(PACKED)),sorted(accepted))
    summary = dict(inventory=len(tasks),prior=len(old),accepted=sorted(accepted),results=sha(after))
    if public:
        protocol = read(OPENING/"protocol.json")
        roots = read(public)
        compare(protocol["public_roots"],sha(roots))
        replay = [request(k,p,work=protocol["search_work"]) for k,p in roots.items()]
        result = sha(dict(zip(roots,search_chunks(out/"checks",replay))))
        compare(read(OPENING/"review.json")["fixed"],result,"prior development searches")
        summary["playtests"] = dict(count=len(roots),results=result)
    return summary


def execution(godot, verified, out, rows, proofs):
    hand = handovers(rows)
    handoff,_ = run(godot,verified,out,"handover","res://"+str(ROOT/"handover.gd"),hand)
    batches = []
    tasks = worker_tasks(rows)
    for arm in ("first","repeat"):
        results,_ = run(godot,verified,out,arm,"res://"+str(ROOT/"player.gd"),list(map(play_request,tasks)))
        answers = run_search(out/"checks",[dict(t,ms=-1,position=r["public"]) for t,r in zip(tasks,results)])
        batch = {}
        for t,r,e in zip(tasks,results,answers):
            check_execution(t,r,e)
            batch[t["id"]] = dict(move=notation(r["played"]),us=r["elapsed_us"],work=e["resolutions"],
                                  choices=r["played"]["choices"],decision=sha(e))
        batches.append(batch)
    compare(*[{name:dict(v,us=0) for name,v in batch.items()} for batch in batches])
    safety = {}
    for proof in proofs:
        name = proof["id"]
        selected = [r for r in results if r["id"].startswith(name+".")]
        survivors = [p["action"] for p in proof["rows"] if p["proofs"]==[True]]
        require(len(selected)==3 and all(any(route_key(a)==route_key(r["played"]) for a in survivors)
                                         for r in selected),"Failed short defense "+name)
        safety[name] = dict(roots=len(proof["rows"]),safe=len(survivors),proof=sha(proof))
    return dict(handovers=handoff,batches=batches,survival=safety)


def measure(godot, coverage, verified, worker, out, public=None):
    require(out!=Path.cwd() and Path.cwd() not in out.parents,"Use a new temporary directory")
    out.mkdir(parents=True)
    files = sources()
    inventory,_ = reference_inputs(coverage)
    builds = build(godot,verified,worker,out)
    rows = oracle(godot,out,inventory)
    states,legal = legal_panel(rows)
    judges = [dict(id=str(i),state=s) for i,s in enumerate(states)]
    judgments = group(godot,out/"judgment",judges,"res://"+str(ROOT/"judgment.gd"))
    rules = check_rules(out,rows,states,legal,judgments)
    print("Rules and judgment matched on",len(states),"states",flush=True)
    refs = group(godot,out/"search",searches(rows),ORACLE)
    trials = search_checks(out,rows,refs)
    trials["queen"] = horizon(out,group(godot,out/"queens",queen_controls(),ORACLE))
    prior = regression(out,inventory,worker,public)
    print("Verified",trials["oracles"],"searches and",len(prior["accepted"]),"packed positions",flush=True)
    proofs = group(godot,out/"proofs",[objective(r["id"],r["initial"]["position"]) for r in rows[:2]],PROOF)
    cpu = execution(godot,verified,out,rows,proofs)
    compare(files,sources(),"inputs changed")
    report = dict(sources=files,build=builds,rules=rules,search=trials,regression=prior,cpu=cpu)
    save(out/"checks.json",report)
    frozen = read(ARCHIVE)
    for k in ("sources","rules","search"):
        compare(frozen[k],report[k],k)
    if not public:
        frozen["regression"].pop("playtests",None)
    compare(frozen["regression"],prior)
    compare(frozen["build"]["staged"],builds["staged"])
    for first,second in zip(frozen["cpu"]["batches"],cpu["batches"]):
        compare({k:dict(v,us=0) for k,v in first.items()},{k:dict(v,us=0) for k,v in second.items()})
    compare(frozen["cpu"]["survival"],cpu["survival"])
    compare(frozen["cpu"]["handovers"],cpu["handovers"])
    print("Slime checks passed. Headless only.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    for field in ("coverage","verified","worker","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    parser.add_argument("--public",type=Path,help="Optional hash-locked December public snapshots")
    args = parser.parse_args()
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),args.worker.resolve(),
            args.out.resolve(),args.public)

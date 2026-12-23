"""Test simultaneous native reactions offline against the authoritative core."""
import argparse
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

import run_dupre_handoff as prior
from check_dupre_native import compare
from dupre_handoff import SLIME, chains, delayed, lifecycle
from dupre_mixed import HANDOFF, ROOT, boundaries, immediate, overlapping, overflow, pinned, positions
from dupre_native_coverage import complete, request
from dupre_native_depth import check_counters, compare_bounds, compile_checks, play_request, run_search
from dupre_native_quarterly import Q, reference_inputs
from dupre_native_slime import check_execution
from dupre_native_worker import CORE, W, stress
from dupre_supplement import digest, read, require, save, sha
from run_dupre_cargo import fingerprint
from run_dupre_challenger import stable
from run_dupre_native_generator import compile_driver, output
from run_dupre_native_search import group, judgment_counts
from run_dupre_native_settlement import SOURCES as STEPS, descendants, native
from run_dupre_native_worker import batch, run

ARCHIVE = ROOT/"checks.json"
PATCH = ROOT/"reactions.patch"
CHAINS = "res://"+str(HANDOFF/"chains.gd")


def sources():
    paths = [Path("tools")/name for name in ("dupre_mixed.py","run_dupre_mixed.py","run_dupre_cargo.py",
             "dupre_native_worker.py","run_dupre_native_worker.py","check_dupre_native.py",
             "dupre_challenger.gd","dupre_supplement.gd","run_dupre_challenger.py")]
    paths += [PATCH,ROOT/"ticket.patch",Path("scripts/state/chess_position_codec.gd"), ROOT/"player.gd", ROOT/"walk.gd", prior.ARCHIVE, SLIME/"checks.json",
              W/"worker.cpp", Q.parent/"depth/player.gd", Path("scripts/state/chess_position_presets.gd")]
    return {str(p):digest(p) for p in paths}


def build(godot,verified,handoff,out):
    lock = read(prior.ARCHIVE)
    compare(lock,read(handoff/"checks.json"))
    compare(lock["sources"],prior.sources())
    compare(read(SLIME/"checks.json")["sources"],prior.slime_sources())
    control = read(prior.MATERIAL)["build"]["control"]
    info = read(prior.OPENING/"worker.json")["worker"]
    abi = verified/"ext/abi"
    compare(info["godot"],output(godot,"--version"))
    compare(info["abi"],digest(abi/"gdextension_interface.h"))
    compare(info["config"],digest(handoff/prior.CONFIG))
    compare(control["compiler"]["binary"],digest(handoff/"checks"))
    compare(control["library"],digest(handoff/prior.LIB))
    src = out/"src"/Q.parent
    shutil.copytree(handoff/"src"/Q.parent,src)
    compare(control["source"],fingerprint(src))
    subprocess.run(["patch","-f","-F","0","-p1","-i",PATCH.resolve()],cwd=src,check=True,timeout=20)
    _,compiler = compile_checks(out,src)
    compile_driver(out,True,sources=[src/f.name for f in STEPS],name="replay")
    archive = Path(output("pkg-config","--variable=libdir","libcjson"))/"libcjson.a"
    compare(info["archive"],digest(archive))
    flags = shlex.split(output("pkg-config","--cflags","libcjson"))
    subprocess.run([os.environ.get("CXX","clang++"),*info["flags"],"-I",abi,"-I",src,"-I",W,
                    *flags,src/"bridge.cpp",W/"worker.cpp",*(src/f.name for f in CORE),
                    archive,"-o",out/prior.LIB],check=True,timeout=180)
    compare(info["deps"],[s.strip() for s in output("otool","-L",out/prior.LIB).splitlines()[2:]])
    shutil.copyfile(handoff/prior.CONFIG,out/prior.CONFIG)
    return dict(source=fingerprint(src),compiler=compiler,library=digest(out/prior.LIB))


def probe(state,steps):
    return dict(state={k:v for k,v in state.items() if k!="legal"},commands=[s["command"] for s in steps])


def replay(out,roots):
    """Compare all answers, including invalid replies, events and ordered legal lists."""
    tasks = [probe(state,[step]) for state,step in roots]
    answers = native(out/"replay","samples",tasks)
    compare([[step] for _,step in roots],answers)
    steps = [s for _,step in roots for s in descendants(step)]
    pending = [s for s in steps if s["status"]=="pending"]
    require(all(s["status"] in ("pending","completed") for s in steps),"Unresolved step")
    return dict(commands=len(tasks),transitions=len(steps),events=sum(len(s["events"]) for s in steps),
                prompts=dict(Counter(s["state"]["choice"]["kind"] for s in pending)),
                rejections=sum("rejected" in s for s in steps),inputs=sha(tasks),outputs=sha(answers))


def regression(godot,verified,slime,coverage,out):
    expected = read(prior.ARCHIVE)["checks"]
    boards = read(verified/"boards.json")
    inventory,_ = reference_inputs(coverage)
    tasks,missing = lifecycle(boards,inventory,out/"checks")
    # These eight now belong to the positive worker tests below.
    recovered = set(expected["proof"]["unsupported"]) | set(delayed())
    compare(sorted(recovered),sorted(r["id"] for r in tasks if r["id"] in recovered))
    script = "res://"+str(HANDOFF/"lifecycle.gd")
    rows,_ = run(godot,verified,out,"interrupt",script,[t for t in tasks if t["id"] not in recovered])
    absent,_ = run(godot,verified,out,"missing",script,missing,"missing")
    checked = prior.review_interrupts(rows+absent)
    original = expected["interrupt"]
    compare({k:v for k,v in original["fallbacks"].items() if k not in recovered},checked["fallbacks"])
    compare(original["stale"],checked["stale"])
    compare(original["count"]-len(recovered),checked["count"])
    data = dict(repair=prior.guards(godot,out,verified),auto=prior.reactions(godot,out),
                release=prior.handover(godot,out,verified,slime),load=prior.preview(godot,out))
    def previous(name,tasks):
        rows,_ = run(godot,verified,out,name,str(out/"ordered/player.gd"),list(map(play_request,tasks)))
        return rows
    tasks = prior.positions(slime)
    data["play"] = prior.decisions(out,tasks,previous("combined",tasks))
    data["prior"] = prior.prior(out,boards,previous("prior",batch(boards)))
    for k,v in data.items():
        compare(expected[k],v,k)
    return dict(interrupt=checked,unchanged={k:sha(v) for k,v in data.items()})


def ordered_player(out):
    # Stage the existing CPU chain with only the private request changed.
    stage = out/"ordered"
    stage.mkdir()
    shutil.copy(W/"ticket.gd",stage/"ticket.gd")
    subprocess.run(["patch","-f","-F","0","-p1","-i",(ROOT/"ticket.patch").resolve()],
                   cwd=stage,check=True,timeout=20)
    source,dest = W/"ticket.gd",stage/"ticket.gd"
    for path,filename in ((W/"cpu.gd","base.gd"),(SLIME/"cpu.gd","slime.gd"),
                          (HANDOFF/"cpu.gd","guard.gd"),(HANDOFF/"player.gd","player.gd"),
                          (ROOT/"player.gd","mixed.gd")):
        prior.substitute(path,stage/filename,[("res://"+str(source),str(dest))])
        source,dest = path,stage/filename
    return str(dest)


def play(godot,verified,out):
    script = ordered_player(out)
    def execute(name,tasks):
        rows,_ = run(godot,verified,out,name,script,list(map(play_request,tasks)))
        actual = run_search(out/"checks",[request(r["id"],r["public"]) for r in rows])
        for t,r,s in zip(tasks,rows,actual):
            check_execution(t,r,s)
            require(complete(r["search"],5) and r["search"]["execution_matches"],t["id"])
        return rows

    rows = execute("worker",[request(k,p,ms=7000) for k,p in positions().items()])
    replies = execute("reply",[request("reply."+r["id"],r["settled"],ms=7000)
                               for r in rows if r["id"].startswith("delayed.")])
    both = execute("overlap",[request(k,p,ms=7000) for k,p in overlapping().items()])
    require(both[0]["search"]["value"]!=both[1]["search"]["value"] and
            both[0]["settled"]!=both[1]["settled"],"Lost impact order control")
    return rows+replies+both


def prompts(step):
    return [e["data"]["action_type"] for e in step["events"] if e["kind"]=="reaction_queued"]


def selected(step,choices):
    for c in choices:
        choice = step["state"]["choice"]
        compare([c["kind"],c["owner"]],[choice["kind"],choice["owner"]])
        step, = [a for a in step["answers"] if a["command"]["option"]==c["option"]]
    compare("completed",step["status"])
    return step["state"]["position"]


def order(step):
    kinds = prompts(step)
    compare(["raise_dead","split"],sorted(kinds))
    compare("split",step["state"]["choice"]["kind"])
    compare(["raise_dead"],[q[1] for q in step["state"]["queue"]])
    return kinds[0]


def played(godot,out,rows):
    boards = {**positions(),**overlapping()}
    by_id = {r["id"]:r for r in rows}
    inputs = []
    for k,r in by_id.items():
        if k.startswith("reply."):
            continue
        action = r["played"]
        inputs.append(dict(id=k,position=boards[k],moves=[action]))
        if k.startswith("delayed."):
            # Test the forecast and a fresh five-ply decision. They can differ.
            reply = by_id["reply."+k]
            # The search sees the public RNG sample for this turn. The model retains
            # its actual streams, including across the separately loaded reply.
            compare(dict(r["settled"],random_states=reply["public"]["random_states"]),reply["public"])
            inputs.append(dict(id="reply."+k,position=boards[k],moves=[action,reply["played"]]))
            inputs.append(dict(id="forecast."+k,position=boards[k],moves=[action,r["search"]["line"][1]]))
            side = k.split(".")[-1]
            pawn, = [u for u in r["public"]["pieces"] if u["type"]=="pawn" and u["coordinate"][1]==0]
            target = [5 if side=="white" else 2,0]
            fixed = dict(piece_id=pawn["id"],kind=0,color=side,target=target,path=[target])
            fixed["from"] = pawn["coordinate"]
            inputs.append(dict(id="fixed."+k,position=boards[k],moves=[action,fixed]))
    cases = group(godot,out/"played",inputs,"res://"+str(ROOT/"walk.gd"))
    compare([r["id"] for r in inputs],[r["id"] for r in cases])
    roots,orders = [],{}
    for case,t in zip(cases,inputs):
        state = case["state"]
        if case["id"].startswith("impact."):
            state = dict(state,position=t["position"])
        for step in case["steps"]:
            roots.append((state,step))
            state = step["state"]
        k = case["id"]
        if k.startswith("fixed."):
            orders[k] = order(step)
            continue
        choices = t["moves"][-1]["choices"]
        if k.startswith("pinned."):
            orders[k] = order(step)
        if k.startswith(("pinned.","reply.","forecast.")):
            side = k.split(".")[-1]
            other = "black" if side=="white" else "white"
            compare([("split",side)]*2+[("raise_dead",other)],[(c["kind"],c["owner"]) for c in choices],k)
        final = selected(step,choices)
        if k in by_id:
            compare(by_id[k]["settled"],final,k)
    for label in ("pinned.","fixed."):
        for side in ("white","black"):
            compare(["raise_dead","split"],sorted(set(v for k,v in orders.items()
                                                       if k.startswith(label) and k.endswith(side))))
    decisions = {k:dict(depth=r["search"]["depth"],move=r["played"],resolutions=r["search"]["resolutions"],value=r["search"]["value"])
                 for k,r in by_id.items()}
    return dict(decisions=decisions,first_queued=orders,worker=sha(stable(rows)),rules=replay(out,roots)),cases


def resume(godot,out,roots):
    pending = [step for root in roots for step in descendants(root) if step["status"]=="pending"]
    tasks = [probe(s["state"],s["answers"]) for s in pending]
    # Limit peak sanitizer allocation when many paths share a long suffix.
    for i in range(0,len(tasks),64):
        actual = native(out/"replay","samples",tasks[i:i+64])
        compare([s["answers"] for s in pending[i:i+64]],actual,"resumed")
    judges = [dict(id=str(i),state=t["state"]) for i,t in enumerate(tasks)]
    expected = group(godot,out/"judgment",judges,"res://"+str(SLIME/"judgment.gd"))
    compare(expected,native(out/"checks","judgment",judges),"policies")
    return dict(inputs=sha(tasks),pending=len(tasks),answers=sum(len(t["commands"]) for t in tasks),
                switched=sum(bool(t["state"]["context"].get("turn_switched")) for t in tasks),
                judgment=judgment_counts(expected))


def exclusions(out,rows):
    first = next(r for r in rows if r["id"]=="mixed_first.white")
    triplet = next(r for r in rows if r["id"]=="triple.white")
    source = first["step"]["state"]
    bad = {}
    def corrupt(name,ref=source):
        bad[name] = deepcopy(ref)
        return bad[name]

    corrupt("priority")["queue"][0][2] = 0
    corrupt("duplicate")["queue"][0][3] = source["choice"]["sequence"]
    corrupt("order",triplet["step"]["state"])["queue"].reverse()
    corrupt("caller")["queue"][0][0] = "missing"
    corrupt("turn")["context"]["turn_switched"] = False
    corrupt("owner")["choice"]["owner"] = "black"
    corrupt("options")["choice"]["options"].pop()
    corrupt("capacity")["queue"] *= 8
    for name,state in bad.items():
        r = subprocess.run([out/"replay","samples"],input=json.dumps([probe(state,[])]),
                           capture_output=True,text=True,timeout=30)
        require(r.returncode==1 and r.stderr.startswith(("invalid ","wrong ","too many ")),name+" "+r.stderr)

    # A ninth entry, or a sequence wrap after the first event, must roll
    # back the entire primary and leave no events, hints or scores behind.
    command = first["step"]["command"]
    tasks = [probe(dict(first["state"],position=overflow()["position"]),[first["step"]]),
             probe(dict(first["state"],sequence=2147483646),[first["step"]])]
    expected = [[dict(command=command,status="unsupported",events=[],unchanged=True)]]*2
    compare(expected,native(out/"replay","samples",tasks))
    compare([dict(status="unsupported")],run_search(out/"checks",[request("overflow",overflow()["position"])]))
    return dict(malformed=sorted(bad),overflow=sha(tasks))


def proof(godot,out,rows):
    old = read(prior.ARCHIVE)["checks"]["proof"]
    data = group(godot,out/"walk",chains(),CHAINS)
    compare(old["rules"],sha(data))
    tests = immediate()[4:]+pinned()+boundaries()
    extra = group(godot,out/"extra",tests,CHAINS)
    compare([r["id"] for r in tests],[r["id"] for r in extra])
    roots = [(r["state"],r["step"]) for r in data]
    for t,r in zip(tests,extra):
        # The position codec sorts entity IDs. Restore the input order for
        # this private replay just as inspect_state preserves piece order.
        entities = t["position"]["autonomous_entities"]
        compare(sorted(entities,key=lambda e:e["id"]),r["state"]["position"]["autonomous_entities"])
        state = dict(r["state"],position=dict(r["state"]["position"],autonomous_entities=entities))
        roots.append((state,r["step"]))
    by_id = {r["id"]:r["step"] for r in data+extra}
    for side in ("white","black"):
        first = {order(by_id[t["id"]]) for t in immediate() if t["id"].endswith(side)}
        compare(["raise_dead","split"],sorted(first))
        terminal = by_id["terminal."+side]
        compare(["raise_dead","split"],sorted(prompts(terminal)))
        require(terminal["state"]["position"]["battle"]["over"] and not terminal["state"]["queue"]
                and terminal["status"]=="completed","Prompt after king death")
        blocked = list(descendants(by_id["blocked."+side]))
        missed = [e for s in blocked for e in s["events"] if e["kind"]=="reaction_finished" and
                  not e["data"]["resolved"]]
        compare(["raise_dead"]*2,[e["data"]["action_type"] for e in missed])
    tested = replay(out,roots)
    workers,walk = played(godot,out,rows)
    # Keep the ordinary pre-switch release cases. Test re-import at surviving
    # primary moves separately from uninterrupted promotion and dual raises.
    selected_roots = [r["step"] for r in data if r["id"].startswith(("mixed","ally","hostile","impact"))]
    selected_roots += [r["step"] for r in extra if not r["id"].startswith("promote")]
    selected_roots += [r["steps"][-1] for r in walk if r["id"].startswith("fixed.")]
    return dict(boards=len(roots),inputs=sha(tests),rules=tested,play=workers,
                resume=resume(godot,out,selected_roots),guards=exclusions(out,data+extra))


def search(out,handoff):
    cases = {**positions(),**overlapping()}
    original = {t["id"]:t["position"] for t in chains() if t["id"].startswith("mixed")}
    controls = [request(k,p,d) for k,p in {**original,**delayed()}.items() for d in (1,2,5)]
    old = run_search(handoff/"checks",controls)
    new = run_search(out/"checks",controls)
    for t,a,b in zip(controls,old,new):
        if t["id"].startswith("delayed.") and t["depth"]==1:
            compare(a,b)
        else:
            compare(dict(status="unsupported"),a)
        require(complete(b,t["depth"]),t["id"])
    tasks = [request(k,p) for k,p in cases.items()]
    normal = run_search(out/"checks",tasks)
    exact = run_search(out/"checks",[dict(t,exact=True) for t in tasks])
    for result,full in zip(normal,exact):
        check_counters(result,True)
        check_counters(full,True)
        compare_bounds(result,full)
    # One legal primary followed by two Split placements and one Raise.
    work = [request(t["id"],t["position"],1,work=n) for t in pinned() for n in range(1,5)]
    short = run_search(out/"checks",work)
    for t,s in zip(work,short):
        n = t["work"]
        compare([n,n-1],[s["resolutions"],s["policy_choices"]])
        if n<4:
            require(s["stop"]=="work" and s["depth"]==0 and not s["iterations"],"Partial ply")
        else:
            require(complete(s,1) and len(s["line"])==1 and len(s["tables"][0])==1,"Wrong ply count")
    return dict(previous=sha(old),candidate=sha(new),exact=sha(exact),ordered=sha(normal),limits=sha(short),
                comparisons=len(tasks),root_scores=sum(len(table) for s in exact for table in s["tables"]))


def measure(godot,coverage,verified,handoff,slime,out):
    require(out!=Path.cwd() and Path.cwd() not in out.parents,"Use a fresh temporary directory")
    out.mkdir(parents=True)
    files = sources()
    builds = build(godot,verified,handoff,out)
    print("Built isolated worker and sanitized replay",flush=True)
    data = dict(search=search(out,handoff))
    rows = play(godot,verified,out)
    timing = {r["id"]:r["elapsed_us"] for r in rows}
    print(len(rows),"decisions. Slowest Think",max(timing.values()),"us",flush=True)
    data["proof"] = proof(godot,out,rows)
    print("Compared full trees, partial states and worker execution",flush=True)
    save(out/"partial.json",dict(build=builds,checks=data,think_us=timing))
    data["regression"] = regression(godot,verified,slime,coverage,out)
    print("Preserved earlier decisions and fallback checks",flush=True)
    inventory,_ = reference_inputs(coverage)
    slow, = [r["position"] for r in inventory if r["id"]=="slime27"]
    boards = dict(mortar119=slow,race=read(verified/"boards.json")["race"])
    data["stress"] = [stress(out,boards,k) for k in ("address,undefined","thread")]
    compare(read(prior.ARCHIVE)["checks"]["stress"],data["stress"])
    compare(files,sources(),"inputs changed")
    result = dict(sources=files,build=builds,checks=data,think_us=timing)
    save(out/"checks.json",result)
    if ARCHIVE.exists():
        expected = read(ARCHIVE)
        compare(dict(expected,think_us=timing),result)
    print("Mixed reactions passed. Installed preview untouched.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    for field in ("coverage","verified","handoff","slime","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),args.handoff.resolve(),
            args.slime.resolve(),args.out.resolve())

"""Find consecutive wins in the unchanged five-ply search before testing early stops."""
from collections import Counter

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_cost import prior
from dupre_wraith_horizon import cases, earlier, expensive_bait
from run_dupre_native_search import group
from run_dupre_wraith_cost import ARCHIVE as COST, ordinary_jobs
from run_dupre_wraith_horizon import LINES
from run_dupre_wraith_timed import ROOT as CLOCK

ROOT = CLOCK.parent/"wins"
OPENING = prior.OPENING/"protocol.json"


def panels(worker,public):
    _,panel,_ = earlier(worker)
    boards = {t["id"].split("/")[0]:t["position"] for t in ordinary_jobs(worker) if t["work"]==-1}
    compare(["impact.insertion","impact.sorted"],sorted(set(panel)&set(boards)))
    for k in set(panel)&set(boards): compare(panel[k],boards.pop(k))
    sets = dict(earlier=boards,wraith=panel,traps={**cases(),**expensive_bait()})
    if public:
        roots = read(public)
        compare(read(OPENING)["public_roots"],sha(roots))
        # Never copy playtest names or human annotations into the record.
        sets["development"] = {"dev."+str(i):p for i,p in enumerate(roots.values())}
    return sets


def searches(exe,boards,work=-1):
    keys = list(boards)
    data = {}
    for i in range(0,len(keys),24):
        part = keys[i:i+24]
        answers = run_search(exe,[request(k,boards[k],work=work) for k in part])
        compare(len(part),len(answers))
        data.update(zip(part,answers))
    return data


def scan(godot,folder,boards,results):
    """Ask the pure core about actors, prompts and terminal status on every
    selected winning line, without changing search or supplying a continuation."""
    lines = []
    indexes = {}
    direct = 0
    for k,p in boards.items():
        r = results[k]
        require(r["status"]=="completed" and not r["stop"],"Incomplete reference "+k)
        if r["verification"]=="won":
            direct += 1
            continue
        for i,it in enumerate(r["iterations"]):
            if it["score"] < 999994: continue
            tag = k+"/"+str(i+1)
            lines.append(dict(id=tag,position=p,moves=it["line"],cost=50))
            indexes[tag] = (k,i)
    rows = group(godot,folder,lines,LINES) if lines else []
    compare([t["id"] for t in lines],[r["id"] for r in rows])
    reasons,first = {},{}
    for row in rows:
        k,i = indexes[row["id"]]
        r = results[k]
        it = r["iterations"][i]
        line = it["line"]
        side = boards[k]["current_turn"]
        compare([side,1000000-len(line),len(line)],[row["result"],row["score"],len(row["turns"])])
        compare(row["score"],int(it["score"]))
        require(any(a["bound"]=="exact" and a["value"]==it["score"] and a["action"]==line[0]
                    for a in r["tables"][i]),"Missing exact root "+k)
        reason = "eligible"
        if any(t["actor"]!=side for t in row["turns"]): reason = "opposing_turn"
        elif any(t["answers"] for t in row["turns"]): reason = "prompt"
        elif len(line)<2: reason = "single"
        elif i==4: reason = "at_cap"
        if reason=="eligible" and k not in first:
            last = r["iterations"][-1]
            first[k] = dict(depth=i+1,work=it["resolutions"],moves=[notation(m) for m in line],
                            passes=[t["passes"] for t in row["turns"]],full=r["resolutions"],
                            final=[notation(m) for m in last["line"]],
                            faster=any(v["score"]>it["score"] for v in r["iterations"][i+1:]))
        reasons.setdefault(k,[]).append(reason)
    verdict = {k:"eligible" if k in first else v[0] for k,v in reasons.items()}
    return dict(boards=len(boards),inputs=sha(boards),results=sha(results),direct=direct,
                winning_lines=len(rows),replay=sha(rows),verdicts=dict(Counter(verdict.values())),first=first)


def diagnostic(godot,worker,cost,public,out):
    exe = cost/"risk/checks"
    compare(read(COST)["builds"]["risk"]["search"],digest(exe))
    out.mkdir()
    report = {}
    for name,boards in panels(worker,public).items():
        results = searches(exe,boards)
        save(out/(name+".json"),results)
        report[name] = scan(godot,out/name,boards,results)
        save(out/"scan.json",report)
        print(name,report[name]["boards"],report[name]["direct"],report[name]["verdicts"],
              list(report[name]["first"])[:20],flush=True)
    return report


def build(godot,worker,cost,folder):
    """Build only in the external trial directory. Default callers stay off."""
    import shutil
    from dupre_native_depth import compile_checks
    from dupre_wraith_cost import W, WORKER_LOCK, apply, fingerprint, library
    src = folder/"src"/W.parent
    shutil.copytree(cost/"risk/src"/W.parent,src)
    compare(read(COST)["builds"]["risk"]["source"],fingerprint(src))
    apply(src,ROOT/"retained.patch")
    base = worker/"pair"
    compare(read(WORKER_LOCK)["arms"]["pair"]["build"]["worker"],digest(base/"worker.cpp"))
    shutil.copytree(base/"abi",folder/"abi")
    prior.substitute(base/"worker.cpp",folder/"worker.cpp",[
        ("&job->searched, true);","&job->searched, true, true);")])
    compare(read(prior.OPENING/"worker.json")["worker"]["config"],digest(base/prior.CONFIG))
    shutil.copyfile(base/prior.CONFIG,folder/prior.CONFIG)
    lib = library(godot,folder,folder,src,[])
    _,compiler = compile_checks(folder,src)
    return dict(worker=digest(folder/"worker.cpp"),library=digest(lib),compiler=compiler,source=fingerprint(src))


def compare_search(old,new,proof):
    """Only replay work and the suffix after a proof may differ."""
    from copy import deepcopy
    r = deepcopy(new)
    cost = r.pop("replay_work",0)
    r["resolutions"] -= cost
    before = 0
    for i,(a,b) in enumerate(zip(old["iterations"],r["iterations"])):
        work = b["resolutions"] - a["resolutions"]
        require(before<=work<=cost and work-before<=6,"Replay work out of range")
        if work>before:
            require(i>0,"Replay before the first completed search")
            prev = old["iterations"][i-1]
            require(prev["score"]==1000000-len(prev["line"]) and work-before<=len(prev["line"]),
                    "Replay billed without a winning line")
        before = work
        b["resolutions"] -= work
    if not proof:
        compare(cost,before)
        compare(old,r)
        return cost

    d = proof["depth"]
    it = old["iterations"][d-1]
    compare(["completed","","retained_win",d,d,len(it["line"])],
            [r["status"],r["stop"],r["verification"],r["depth"],r["attempted"],cost-before])
    compare(old["iterations"][:d],r["iterations"])
    compare(old["tables"][:d],r["tables"])
    compare(old["tables"][d-1],r["root_rows"])
    compare([it["score"],it["line"]],[r["value"],r["line"]])
    for k in ("resolutions","nodes","leaves","cutoffs"): compare(it[k],r[k])
    return cost


def differential(out,sets,report):
    from run_dupre_challenger import stable
    from run_dupre_native_settlement import native
    evidence = {}
    for name,boards in sets.items():
        ref = read(out/"diagnostic"/(name+".json"))
        info = report[name]
        compare([sha(boards),sha(ref)],[info["inputs"],info["results"]])
        new = searches(out/"fast/checks",boards)
        save(out/"fast"/(name+".json"),new)
        costs = Counter()
        for key,r in new.items():
            n = compare_search(ref[key],r,info["first"].get(key))
            if n: costs["proven" if key in info["first"] else "declined"] += n
        # Exercise the switch in the same executable on every eligible root.
        tasks = [request(k,boards[k]) for k in info["first"]]
        for t in tasks: del t["id"]
        control = stable(native(out/"fast/checks","control",tasks)) if tasks else []
        compare([ref[k] for k in info["first"]],control)
        evidence[name] = dict(boards=len(new),results=sha(new),charged=dict(costs),
                              probes=sum("replay_work" in r for r in new.values()),
                              disabled=len(control),unchanged=sum(r==ref[k] for k,r in new.items()))
        save(out/"comparison.json",evidence)
        print(name,evidence[name],flush=True)
    return evidence


def guards(out):
    import json
    import shutil
    import subprocess
    from dupre_wraith_cost import CORE, W, apply, compile_driver
    folder = out/"guards"
    src = folder/"src"
    shutil.copytree(out/"fast/src"/W.parent,src)
    apply(src,ROOT.parent/"limits/tick.patch")
    shutil.copyfile(ROOT/"guards.cpp",src/"guards.cpp")
    units = [src/p.name for p in CORE if p.name!="search.cpp"]
    exe,compiler = compile_driver(folder,True,sources=[*units,src/"guards.cpp"],name="guard")
    boards = [g["turns"][3]["public"] for g in read(out/"fast/forward/out.json")]
    proc = subprocess.run([exe],text=True,input=json.dumps(boards),capture_output=True,timeout=60)
    require(not proc.returncode and not proc.stderr and proc.stdout.startswith("Verified two colors"),
            str((proc.returncode,proc.stdout,proc.stderr[-1300:])))
    return dict(flags=compiler["flags"],inputs=sha(boards),result=proc.stdout.strip())


def followups(godot,out):
    """Would a complete fifth ply improve any of the subsequent moves?"""
    games = read(out/"fast/forward/out.json")
    boards = {r["id"]:r["public"] for g in games for r in g["turns"][1:]}
    # A single batch of these unconstrained searches can exceed the
    # subprocess timeout. Keep the normal timeout on each individual root.
    old = {}
    for k,p in boards.items():
        old.update(searches(out/"risk/checks",{k:p}))
        print("follow",k,old[k]["resolutions"],flush=True)
    save(out/"followups.json",old)
    info = scan(godot,out/"followups",boards,old)
    new = searches(out/"fast/checks",boards)
    for k,r in new.items(): compare_search(old[k],r,info["first"].get(k))
    return info


def cutoffs(out):
    """Stop one unit before publication and at each command of the proof."""
    from run_dupre_challenger import stable
    from run_dupre_wraith_targets import integers
    games = integers(read(out/"fast/forward/out.json"))
    cases = []
    for g in games:
        for r in g["turns"][:-1]:
            f = stable(r["forecast"])
            work = f["iterations"][-1]["resolutions"]
            for delta in range(-1,len(f["line"])+1):
                cases.append((request(r["id"],r["public"],work=work+delta),f,delta))
    rows = integers(run_search(out/"fast/checks",[t for t,_,_ in cases]))
    compare(len(cases),len(rows))
    counts = Counter()
    for (t,f,delta),r in zip(cases,rows):
        compare(t["work"],r["resolutions"])
        d = f["depth"]-int(delta<0)
        compare(f["iterations"][:d],r["iterations"])
        if delta==len(f["line"]):
            compare(["completed","","retained_win"],[r["status"],r["stop"],r["verification"]])
            counts["verified"] += 1
        else:
            compare(["work","none"],[r["stop"],r["verification"]])
            counts["interrupted" if delta>=0 else "before"] += 1
        compare(max(0,delta),r.get("replay_work",0))
        if delta>=0:
            compare([f["depth"],f["depth"],f["value"],f["line"],f["root_rows"]],
                    [r["depth"],r["attempted"],r["value"],r["line"],r["root_rows"]])
            if delta<len(f["line"]): compare("last_completed",r["status"])
    return dict(counts=dict(counts),inputs=sha([t for t,_,_ in cases]),results=sha(rows))


def recoveries(godot,out):
    """Release the defender just before what used to be the final attack."""
    from copy import deepcopy
    from dupre_wraith_limits import boundaries
    tasks = []
    for game in read(out/"fast/forward/out.json"):
        p = deepcopy(game["turns"][3]["public"])
        king, = [u for u in p["pieces"] if u["type"]=="wraith_king"]
        king["stun_timer"] = 1
        tasks.append(request(game["id"],p))
    original = run_search(out/"risk/checks",tasks)
    fast = run_search(out/"fast/checks",tasks)
    lines = []
    for t,a,b in zip(tasks,original,fast):
        compare_search(a,b,None)
        require(b["depth"]==5 and len(b["line"])>=2,"Recovery without reply")
        lines.append(dict(id=t["id"],position=t["position"],moves=b["line"],cost=50))
    rows = group(godot,out/"recoveries",lines,LINES)
    proof = {}
    for t,b,row in zip(tasks,fast,rows):
        actors = [u["actor"] for u in row["turns"]]
        compare([t["id"],0,int(b["value"])],[row["id"],row["turns"][0]["passes"],row["score"]])
        require(actors[0]!=actors[1],"Expected a defending move")
        proof[t["id"]] = dict(actors=actors,line=[notation(m) for m in b["line"]],score=b["value"],
                              depth=b["depth"],verification=b["verification"])
    refused = searches(out/"fast/checks",boundaries())
    compare({k:{"status":"unsupported"} for k in boundaries()},refused)
    return dict(proof=proof,replay=sha(rows),results=sha(fast),refused=sorted(refused))


def public_checks(out,sets):
    """Compare the earlier 840-unit limit and change all hidden streams."""
    from run_dupre_wraith import changed_seed
    from run_dupre_challenger import stable
    from run_dupre_wraith_targets import integers
    reports = {}
    for name,boards in sets.items():
        a,b = [searches(out/arm/"checks",boards,work=840) for arm in ("risk","fast")]
        fields = ("line","value","status","stop","depth","verification")
        changes = [k for k in a if any(a[k][f]!=b[k][f] for f in fields)]
        reports[name] = dict(old=sha(a),new=sha(b),boards=len(a),changed=changes)
    turns = [r for g in read(out/"fast/forward/out.json") for r in g["turns"][:-1]]
    tasks = [request(r["id"],r["public"]) for r in turns]
    alternate = changed_seed(tasks)
    results = integers(run_search(out/"fast/checks",alternate))
    compare(len(tasks),len(results))
    for r,answer in zip(turns,results):
        expected = integers(stable(r["forecast"]))
        del expected["legal"]
        compare(expected,{k:v for k,v in answer.items() if k!="tables"})
    return dict(fixed=reports,seeds=dict(count=len(results),inputs=sha(alternate),results=sha(results)))


def lifecycle(out,sets):
    """Exercise the opt-in worker using the earlier replacement harness."""
    import shutil
    from dupre_wraith_cost import stress
    pair = out/"lifecycle/pair"
    pair.mkdir(parents=True)
    shutil.copyfile(out/"fast/worker.cpp",pair/"worker.cpp")
    boards = {k:dict(position=p) for k,p in sets["earlier"].items()}
    return stress(out/"fast",pair.parent,boards,sets["wraith"])

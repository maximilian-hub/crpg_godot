"""Can one bounded search certify the move, including the exact movement grant?"""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_guided_grants as build
import check_dupre_guided as previous
import check_dupre_packets as packets
from check_dupre_native import compare
from dupre_advanced_arena import batch
from dupre_forcing import ROOT,clean
from dupre_grants import OPTIONS,primary
from dupre_proofs import goal,question,resource
from dupre_supplement import digest,invoke,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

TRACE = ROOT/"grants.gd"
check = previous.check


def request(board,path):
    q = previous.query(board,path)
    q["movements"] = []
    for cmd in path:
        require("grant" not in cmd or ("promotion" not in cmd and cmd["kind"]==1),"Mixed prompt")
        q["movements"].append(1+OPTIONS.index(cmd["grant"]) if "grant" in cmd else 0)
    return q


def inputs(root,part):
    manifest = ROOT/("guided-"+part+".json")
    index = read(manifest)
    compare(index.pop("check"),sha(index))
    study = root/"fresh" if part.startswith("reset-") else root
    tag = part.removeprefix("reset-")
    folder = study/("play-"+tag)
    log = read(folder/"complete.json")
    report = previous.ADV/(part+"-checked.json")
    compare([part,index["study"],read(report)["inputs"],index["review"]],
            [index["series"],digest(report),sha(log),digest(Path(previous.__file__))])
    jobs,events = {},{}
    for name in sorted(set(k.split("/")[0] for k in index["events"])):
        mark,(game,) = batch(folder,name,read(folder/name/"in.json"))
        compare(log["marks"][name],mark)
        for t in game["turns"]:
            key = name+"/"+t["id"]
            if key not in index["events"]: continue
            prior = index["events"][key]
            board = clean(t["public"])
            path = t["forecast"]["line"]
            compare([prior["board"],prior["line"],prior["depth"],"excluded" in prior],
                    [sha(board),sha(path),len(path),"grant" in path[0]])
            if "case" in prior: compare(prior["case"],sha(previous.query(board,path)))
            submitted = t["selected"]
            compare([primary(submitted),submitted.get("grant"),submitted.get("promotion")],
                    [primary(path[0]),path[0].get("grant"),path[0].get("promotion")])
            job = request(board,path)
            token = sha(job)
            compare(job,jobs.setdefault(token,job))
            events[key] = dict(group=prior["group"],first=prior["first"],depth=prior["depth"],case=token)
    compare(set(index["events"]),set(events))
    return jobs,events,digest(manifest)


def submitted(q,answer):
    node = q["forecast"][0]
    idx = q["movements"][0]
    return primary(node["action"])==primary(answer) and (
        (OPTIONS[idx-1] if idx else None)==answer.get("grant") and
        (previous.OPTIONS[q["promotion"]-1] if q["promotion"] else None)==answer.get("promotion"))


def refusals(out,jobs):
    controls = previous.controls(out,jobs)
    # A missing grant on the exact same activation, and a claimed grant
    # on an unrelated move, must both be refused even on a winning board.
    cases = []
    for q in jobs.values():
        g = q["forecast"][0]
        if q["movements"][0] or (len(cases)<4 and g["action"]["kind"]==0):
            mark = deepcopy(q)
            mark["movements"][0] = 0 if q["movements"][0] else 2
            cases.append(mark)
    if cases:
        rows = check.run(out,"confirm",cases)
        require(all(x["status"]=="open" and "line" not in x for x in rows),"Changed primary choice accepted")
    controls["mismatch"] = len(cases)
    return controls


def trace(godot,out,jobs,rows):
    tasks = []
    for k,r in rows.items():
        b = jobs[k]["position"]
        p = r["extension_win"]
        tasks.append(question(k,goal(b,b["current_turn"],True,p["depth"]),p["tokens"]))
    with TemporaryDirectory(dir=out) as t:
        answers = integers(invoke(godot,Path(t),"grade",tasks,script=resource(TRACE)))
    return dict(zip(rows,answers))


def alternative(q,answer,allowed,portable):
    """A different continuation may still win. Check its membership and deadline."""
    p = answer["extension_win"]
    diagram = check.diagram(q["position"])
    require(0<p["latest"]<=p["depth"]<=allowed,"Changed plan lost the promised deadline")
    require(any(diagram in g["board"] and p["depth"]==g["left"] and portable==g["route"]
                for g in q["carry"]),"Unadvertised alternative")
    return check.hint(q["position"],p["depth"],portable)


def reconcile(row,ref):
    require(not ref["error"],ref["error"])
    s = ref["summary"]
    p = row["extension_win"]
    compare([p["latest"],p["placed"],p["granted"],p["promoted"],p["audit"],primary(row["line"][0])],
            [s["latest"],len(ref["placements"]),len(ref["grants"]),len(ref["promotions"]),
             s["actions"]+s["prompts"],primary(s["roots"][0]["action"])])
    return s


def audit(godot,out,rows,traces,renewal=False):
    """Replay the entire grouped envelope for every later acting board."""
    pending = []
    different = {}
    reordered = {}
    results = {}
    for key,first in rows.items():
        ref = traces[key]
        s = reconcile(first,ref)
        p = first["extension_win"]
        nodes = ref["restarts"]
        ref["children"] = [[] for _ in nodes]
        for i,n in enumerate(nodes):
            if i:
                require(0<=n["parent"]<i,"Invalid restart")
                ref["children"][n["parent"]].append(i)
        results[key] = dict(actions=s["actions"],prompts=s["prompts"],leaves=s["leaves"],
                            latest=s["latest"],grants=p["granted"],placed=p["placed"],promoted=p["promoted"],
                            proof=sha(p["tokens"]),line=sha(ref["longest"]),restarts=0,rerun=0)
    def accept(key,j,r,q=None,allowed=None):
        ref = traces[key]
        ns = ref["restarts"]
        tokens = rows[key]["extension_win"]["tokens"]
        n = ns[j]
        require(r["status"]=="completed","Continuation lost")
        info = r["extension_win"]
        path = tokens[n["first"]:n["last"]]
        if j:
            if info["tokens"]!=path or info["depth"]!=allowed:
                # A fresh export can renumber a grant. A shared diagram
                # can also support two different winning strategies. Recover
                # the original plan in isolation and distinguish these cases.
                extra = packets.inspect_resume(out,q,r,info["tokens"])
                separate = dict(r,resolutions=r["resolutions"]-extra,
                                extension_win=dict(info,audit=info["audit"]-extra))
                envelope = q
                q = check.hint(q["position"],allowed,n["portable"])
                r, = check.run(out,"verify",[q])
                require(r["status"]=="completed","Lost original suffix")
                info = r["extension_win"]
                result = results[key]
                if separate!=r:
                    token = sha([key,envelope,separate])
                    variant = dict(origin=key,request=envelope,allowed=allowed,answer=separate)
                    compare(variant,different.setdefault(token,variant))
                    result["switches"] = result.get("switches",0)+1
                if info["tokens"]!=path:
                    # Replay the actual local ordinals on the newly exported
                    # board. Its independently re-encoded tree must agree.
                    token = sha(q)
                    compare((q,r),reordered.setdefault(token,(q,r)))
                    result["reindexed"] = result.get("reindexed",0)+1
            compare(allowed,info["depth"])
            packets.inspect_resume(out,q,r,info["tokens"])
        else:
            check.review.inspect(r,path,info["latest"],renewal)
        cmd, = r["line"]
        compare([ref["grants"].get(str(j)),ref["promotions"].get(str(j))],
                [cmd.get("grant"),cmd.get("promotion")])
        if "grant" in cmd:
            target = ref["recipients"][str(j)]
            unit, = [a for a in n["position"]["pieces"] if a["coordinate"]==cmd["target"]]
            compare(target,dict(id=unit["id"],square=cmd["target"]))
        if j:
            results[key]["restarts"] += 1
            results[key]["rerun"] += info["audit"]
        original = []
        for idx in ref["children"][j]:
            child = ns[idx]
            b = clean(child["position"])
            allowed = info["latest"]-(child["ply"]-n["ply"])
            original.append(dict(board=check.diagram(b),left=allowed,route=child["portable"]))
            pending.append((key,idx,dict(position=b,carry=info["continuations"]),allowed))
        packets.compare_routes(original,info["continuations"])
    for k,r in rows.items(): accept(k,0,r)
    start = 0
    while start<len(pending):
        group = pending[start:start+32]
        answers = check.run(out,"verify",[x[2] for x in group])
        for (k,index,q,left),r in zip(group,answers): accept(k,index,r,q,left)
        start += len(group)
    for k,item in results.items():
        compare(len(traces[k]["restarts"])-1,item["restarts"])
    for i in range(0,len(reordered),16):
        keys = list(reordered)[i:i+16]
        jobs = {k:reordered[k][0] for k in keys}
        certs = {k:reordered[k][1] for k in keys}
        grades = trace(godot,out,jobs,certs)
        for k,g in grades.items():
            reconcile(certs[k],g)
            compare(jobs[k]["carry"][0]["route"],g["restarts"][0]["portable"])
    # Each alternate starts at least one primary action closer to the
    # deadline. Check the complete subtree and every later submission.
    for i in range(0,len(different),16):
        keys = list(different)[i:i+16]
        jobs = {k:different[k]["request"] for k in keys}
        certs = {k:different[k]["answer"] for k in keys}
        grades = trace(godot,out,jobs,certs)
        for k,g in grades.items():
            reconcile(certs[k],g)
            jobs[k] = alternative(jobs[k],certs[k],different[k]["allowed"],g["restarts"][0]["portable"])
        compare(list(certs.values()),check.run(out,"verify",list(jobs.values())))
        for k,x in audit(godot,out,certs,grades,True).items():
            item = results[different[k]["origin"]]
            item.setdefault("alternatives",{})[k] = x
    return results


def evaluate(godot,out,jobs,header):
    results = {}
    group = {}
    work = 0
    cache = out/"batches"
    cache.mkdir(exist_ok=True)
    def replay():
        if group:
            key = sha([header,group])
            path = cache/(key+".json")
            if not path.exists():
                grades = trace(godot,out,jobs,group)
                tests = audit(godot,out,group,grades)
                stamp(path,dict(key=key,tests=tests,check=sha(tests)),True)
            record = read(path)
            tests = record["tests"]
            compare([key,sha(tests),set(group)],[record["key"],record["check"],set(tests)])
            for k,x in tests.items(): results[k].update(x)
            print("Checked",len(results),"of",len(jobs),"with",len(group),"proofs",flush=True)
            group.clear()
    for start in range(0,len(jobs),24):
        keys = list(jobs)[start:start+24]
        for k,r in zip(keys,check.run(out,"confirm",[jobs[x] for x in keys])):
            if r["status"]=="open":
                require(0<=r["work"]<=63488 and 0<=r["audit"]<=63488 and "line" not in r,"Improper failure")
                results[k] = dict(search=r["work"],spent=r["audit"])
                continue
            info = r["extension_win"]
            compare([len(jobs[k]["forecast"]),True],[info["depth"],submitted(jobs[k],r["line"][0])])
            if work+info["audit"]>9000 or len(group)>=32:
                replay()
                work = 0
            results[k] = dict(search=info["search"],spent=info["audit"])
            work += info["audit"]
            group[k] = r
    replay()
    return results


def counts(events,results):
    totals = {}
    compare(set(x["case"] for x in events.values()),set(results))
    for e in events.values():
        r = results[e["case"]]
        count = totals.setdefault(e["group"],Counter())
        count["turns"] += 1
        if "proof" in r:
            require(e["group"]!="negative" and r["latest"]<=e["depth"],"Contradicted loss or missed deadline")
            count["verified"] += 1
            count["with_grants"] += int(r["grants"]>0)
            count["wide"] += int(r["search"]>16384)
    return {k:dict(x) for k,x in totals.items()}


def test(godot,root,out,series):
    version = build.build(godot,out)
    for part in series:
        jobs,events,source = inputs(root,part)
        header = dict(version,series=part,source=source,queries=sha(jobs),trace=digest(TRACE),
                      review=digest(Path(__file__)),packet=digest(Path(packets.__file__)),
                      parent_trace=digest(check.TRACE),verifier=digest(check.forcing.general.JUDGE),
                      restart=digest(check.review.TRACE))
        path = out/f"grants-{part}.json"
        if not path.exists():
            print(part,len(jobs),"queries",len(events),"decisions",flush=True)
            controls = refusals(out,jobs)
            results = evaluate(godot,out,jobs,header)
            doc = dict(header,events=events,controls=controls,results=results,summary=counts(events,results))
            stamp(path,dict(doc,check=sha(doc)),True)
        found = read(path)
        checksum = found.pop("check")
        compare([header,events,checksum],[{k:found[k] for k in header},found["events"],sha(found)])
        compare(found["summary"],counts(events,found["results"]))
        print(part,found["summary"],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","root","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--series",nargs="+",required=True)
    args = cli.parse_args()
    test(args.godot,args.root,args.out,args.series)

"""Check missing, invalid, interrupted and tactically wrong opening advice."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from build_dupre_combined import engines
from check_dupre_book import hint, proposal
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import extra, replay
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_repertoire import REPORT, ROOT, unique
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_coverage import inventory
from run_dupre_wraith_targets import integers
from time_dupre_transfer import panels

ARCHIVE = ROOT/"safety.json"


def run_both(engine,guard,rows):
    results = []
    for start in range(0,len(rows),16):
        q = rows[start:start+16]
        r = run_search(engine/"checks",q)
        compare(r,run_search(guard/"checks",q))
        results.extend(r)
    return results


def faulty(test):
    action = test["opening"]["action"]
    for name,value in (("color","black"),("kind",1),("piece_id","not_present"),
                       ("from",[2,2]),("target",[6,4]),("path",[]),("path",[[5,4],[4,4]]),
                       ("path",[[4,4],[4,4],[4,4]]),("kind",False),("piece_type","pawn")):
        yield dict(test,opening=dict(action={**action,name:value}))
    for k in action:
        yield dict(test,opening=dict(action={n:v for n,v in action.items() if n!=k}))
    for t in (None,[],0,dict(option="queen"),dict(action=action,option=None)):
        yield dict(test,opening=t)
    yield dict(test,witness=False)
    yield dict(test,exact=True)


def check_stop(full,row,limit):
    if limit>=full["resolutions"]: return compare(full,row)
    compare(["work",limit],[row["stop"],row["resolutions"]])
    compare(full["iterations"][:row["depth"]],row["iterations"])
    require(row["depth"]<full["depth"] and row["status"] in
            ("last_completed","partial_comparison","unverified_fallback","all_refuted"),"Unexpected opening stop")
    if row["status"]=="last_completed": compare(row["iterations"][-1]["line"],row["line"])
    if row["status"]=="partial_comparison":
        require(row["value"] is None and row["pair"],"Unsupported score on interruption")


def boundaries(engine,guard,rows):
    r, = [r for r in rows if r["id"]=="classic.classic.start"]
    proposals = [proposal(r["position"],unique(r)[u],7) for u in ("e2e4","d2d4")]
    invalid = list(faulty(proposals[0]))
    compare([dict(status="unsupported")]*len(invalid),run_both(engine,guard,invalid))
    counts = Counter()
    labels = []
    for x,t in enumerate(run_both(engine,guard,proposals)):
        compare([5+x,"book"],[t["depth"],t["stop"]])
        limits = {0,1,t["resolutions"]+1}
        for it in t["iterations"]:
            cost = it["resolutions"]
            limits.update([cost-1,cost,cost+1])
        limits = sorted(limits)
        trials = [dict(proposals[x],work=n) for n in limits]
        results = run_both(engine,guard,trials)
        for limit,v in zip(limits,results):
            check_stop(t,v,limit)
            counts[v["status"]] += 1
        labels.append(sha([trials,results]))
    return dict(invalid=len(invalid),invalid_inputs=sha(invalid),stops=dict(counts),interruptions=labels)


def preserve(godot,out,reference,engine):
    packed,_ = inventory(godot,out)
    compare(27,len(packed))
    plans = panels()
    checks = [request(r["id"],r["position"],5) for r in packed]
    checks.extend(request(k,v["position"],7) for k,v in plans.items())
    original = run(reference,checks)
    fresh = run(engine,checks)
    compare(original,fresh)
    unsupported = []
    for t,r in zip(checks,fresh):
        if r["status"]=="unsupported": unsupported.append(t["id"])
        if t["id"] in plans: require(r["value"]>=999990,"Lost original plan")
    compare(3,len(unsupported))
    return dict(queries=len(checks),unsupported=unsupported,plans=len(plans),answers=sha(fresh)),checks,fresh


def challenges(godot,out,engine,checks,fresh):
    """Inject the worst ordinary advice we see at two, even on boards
    that would never qualify for the live opening repertoire."""
    active = [(q,r) for q,r in zip(checks,fresh) if r["status"]=="completed"]
    probes = [dict(request("",q["position"],2),exact=True) for q,_ in active]
    scores = run(engine,probes)
    trials,lookup,missing = [],{},[]
    for (q,r),s in zip(active,scores):
        p = q["position"]
        label = q["id"]
        simple = [t for t in s["root_rows"] if not t["action"]["kind"] and len(t["action"]["path"])==1]
        if not simple:
            missing.append(label)
            continue
        t = min(simple,key=lambda x:(x["value"],x["action"]==r["line"][0]))
        m = dict(t["action"],color=p["current_turn"])
        a = proposal(p,m,q["depth"])
        trials.append(a)
        lookup[a["id"]] = label,r,t
    result = run(engine,trials)
    compare(len(trials),len(result))
    lines,trees,short,samples = {},{},{},{}
    for q,r in zip(trials,result):
        key = q["id"]
        k,parent,t = lookup[key]
        p = q["position"]
        extra(r)
        compare("completed",r["status"])
        for x,y in zip(parent["iterations"],r["iterations"]):
            compare(x["score"],y["score"])
        if parent["value"]>=999990:
            compare(parent["value"],r["value"])
            require(r["stop"]!="book","Premature exit instead of finding the win")
        if t["value"]<=-999990 and parent["value"]>-999990:
            require(t["action"]!=r["line"][0],"Accepted immediate loss")
        if r["stop"]=="book":
            require(t["value"]>-999990,"Book failed a tactical veto")
        for it in r["iterations"]: lines[sha([p,it["score"],it["line"]])] = p,it,False
        if r["verification"]=="reply_win": short[key] = p,r
        trees[key] = p,r
        samples[k] = dict(proposed=t["action"],early=t["value"],prior=parent["value"],actual=r["value"],
                          hit=r["stop"]=="book",played=r["line"][0],verified=r["verification"])
    proofs = prove(godot,out/"trees",trees)
    return dict(tested=len(trials),missing=missing,results=sha(result),examples=samples,
                strategies=len(proofs),proof=sha(proofs),short=certificates(godot,out,short,{}),
                replay=replay(godot,out,lines))


def check(godot,folder,combined,direct,out):
    out.mkdir()
    _,ref,_ = engines(combined)
    engine,guard,version = players(folder)
    frames = read(REPORT)
    compare(frames["build"],read(combined/"builds.json"))
    compare(frames["build"]["source"],version["parent"])
    rows = integers(read(direct/"players/grade.out"))
    compare(frames["starting"],sha(rows))
    faults = boundaries(engine,guard,rows)
    same,tests,base = preserve(godot,out,ref,engine)
    challenged = challenges(godot,out,engine,tests,base)
    return dict(build=version,script=digest(Path(__file__)),direct=digest(REPORT),
                faults=faults,same=same,challenges=challenged)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","combined","direct","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    r = check(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,r)
    print(r["faults"],r["same"],r["challenges"]["tested"],r["challenges"]["replay"])

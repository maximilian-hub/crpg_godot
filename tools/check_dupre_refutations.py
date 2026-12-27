"""Look for a forced loss starting with the reply predicted before submission."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_engine as native
import build_dupre_ordered_forecast as order
import check_dupre_guided_grants as grant
import check_dupre_last_point as panel
from check_dupre_native import compare
from dupre_advanced_package import TESTED,output,rules
import dupre_advanced_replay as game
from dupre_forcing import ROOT,clean
from dupre_grants import name,primary
from dupre_supplement import digest,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

PLAN = ROOT/"refutation.json"


def sources(dest):
    order.sources(dest)
    # Start at the projected position. Use exactly one predicted opposing
    # command. There are no later suggestions and no invented tail moves.
    order.previous.modify(dest/"guided.hpp",[
        ("allowance>budget","allowance>1000000"),
        ("forcing::Limits limits{line.count,", "forcing::Limits limits{9,"),
        ("plan.bound=line.count;", "plan.bound=9;"),
        ("for (bool wide : {false,true}) {","for (bool wide : {true}) {"),
        ("l.count<1 || l.count>continuation::depth","l.count!=1"),
        ('mode=="empty"?0:continuation::budget',
         'mode=="empty"?0:continuation::read_integer(field(item,"allowance"),1,1000000)')])
    return sha(native.files(dest))


def build(godot,out):
    spec = read(PLAN)
    compare([9,[63488,1000000]],[spec["depth"],spec["work"]])
    src = out/"src"
    out.mkdir(exist_ok=True)
    if not src.exists(): sources(src)
    lock = read(TESTED)
    with TemporaryDirectory(dir=out) as tmp:
        compare([sources(Path(tmp)/"restore"),lock["godot"],lock["rules"]],
                [sha(native.files(src)),output(godot,"--version"),rules()])
    compiled = {}
    for k in ("checks","sanitized"):
        folder = out/k
        if not folder.exists(): native.build(folder,src,sanitize=k=="sanitized")
        native.checked(folder,src)
        compiled[k] = digest(folder/"build.json")
    return dict(plan=digest(PLAN),source=sha(native.files(src)),compiled=compiled,release=digest(TESTED),
                method=digest(Path(__file__)),checks=digest(Path(grant.__file__)),order=digest(Path(order.__file__)),
                trace=digest(grant.TRACE),replay=digest(Path(game.__file__)),judge=digest(grant.check.forcing.general.JUDGE),
                sample=digest(Path(panel.__file__)),selection=digest(panel.PLAN))


def public(cases,root):
    # collect() already checked the unmodified match receipts. Return only
    # fields available at the time of the decision. Do not read the reply
    # from the game as an input to either proof search.
    raw,cache = {},{}
    for key,x in cases.items():
        tag = x["game"]
        if tag not in cache:
            log = read(root/("play-"+x["part"])/tag/"out.json")
            one, = integers(log)
            cache[tag] = {t["id"]:t for t in one["turns"]}
        t = cache[tag][key]
        f = t["forecast"]
        compare([x["board"],x["actual"],"target"],[sha(clean(t["public"])),name(t["selected"]),f["stop"]])
        require(len(f["line"])>=2,"Missing predicted reply")
        own,reply = f["line"][:2]
        compare([x["actual"],primary(t["selected"])],[name(own),primary(own)])
        raw[key] = dict(position=x["position"],moves=[own,reply],score=f["value"],part=x["part"])
    return raw


def project(godot,out,raw):
    starts = [dict(id=k,position=x["position"],moves=x["moves"][:1],cost=50) for k,x in raw.items()]
    jobs,events = {},{}
    with TemporaryDirectory(dir=out) as t:
        after = game.advance(godot,Path(t)/"replay",starts)
    for req,row in zip(starts,after):
        k = req["id"]
        x = raw[k]
        own,reply = x["moves"]
        b = clean(row["position"])
        r = events[k] = dict(board=sha(req["position"]),part=x["part"],move=name(own),answer=name(reply),
                             score=x["score"],choices=row["turns"][0]["answers"],after=sha(b))
        if b["battle"]["over"] or b["current_turn"]==req["position"]["current_turn"]:
            r["skipped"] = True
            continue
        job = grant.request(b,[reply])
        key = sha(job)
        compare(job,jobs.setdefault(key,job))
        r["case"] = key
    return jobs,events


def assess(q,r,n):
    if r["status"]=="open":
        require(0<r["work"]<=n and 0<=r["audit"]<=63488 and "line" not in r,"Invalid open search")
        return dict(search=r["work"],audit=r["audit"])
    info = r["extension_win"]
    compare(["completed",9,True],[r["status"],info["depth"],grant.submitted(q,r["line"][0])])
    require(0<info["search"]<=n,"Proposal over budget")
    require(0<info["latest"]<=9 and 0<info["audit"]<=63488,"Invalid proof limits")
    compare([info["audit"]+info["search"],"extended_win","extended_win",1000000-info["latest"],
             sum(max(1,-t) for t in info["tokens"])],
            [r["resolutions"],r["stop"],r["verification"],r["value"],info["audit"]])
    return dict(search=info["search"],audit=info["audit"],latest=info["latest"],
                first=name(r["line"][0]),proof=sha(info["tokens"]))


def check_one(godot,out,q):
    limits = read(PLAN)["work"]
    tests = [dict(q,allowance=n) for n in limits]
    rows = grant.check.run(out,"confirm",tests)
    first,second = rows
    if first["status"]=="completed" or first["work"]<limits[0]: compare(first,second)
    stats = {str(n):assess(q,r,n) for n,r in zip(limits,rows)}
    if second["status"]=="completed":
        record = grant.trace(godot,out,{"proof":q},{"proof":second})["proof"]
        s = grant.reconcile(second,record)
        cmd = second["line"][0]
        compare([cmd.get("grant"),cmd.get("promotion")],
                [record["grants"].get("0"),record["promotions"].get("0")])
        stats["verified"] = dict(actions=s["actions"],prompts=s["prompts"],leaves=s["leaves"],
                                 replies=len(record["restarts"]),line=record["longest"],receipt=sha(record))
    return stats


def run(args):
    out = args.out
    meta = build(args.godot,out)
    print("Built",meta["source"],flush=True)
    cases,refs,counts = panel.collect(args.root,args.reset)
    raw = public(cases,args.root/"fresh" if args.reset else args.root)
    jobs,events = project(args.godot,out,raw)
    identity = dict(meta,reset=args.reset,inputs=refs,population=counts,positions=sha(cases),
                    requests=sha(jobs),predictions=sha(raw))
    results = {}
    cache = out/"samples"
    cache.mkdir(exist_ok=True)
    order_keys = list(dict.fromkeys([events[k]["case"] for k in panel.QUARTERLY if k in events]+list(jobs)))
    require(set(order_keys)==set(jobs),"Lost a reply")
    for i,key in enumerate(order_keys):
        q = jobs[key]
        code = sha([identity,q])
        dest = cache/(code+".json")
        if not dest.exists():
            v = check_one(args.godot,out,q)
            stamp(dest,dict(key=code,value=v,check=sha(v)),True)
        saved = read(dest)
        v = results[key] = saved["value"]
        compare([code,sha(v)],[saved["key"],saved["check"]])
        print(i+1,"/",len(jobs),key[:10],v["63488"],v["1000000"],flush=True)
    totals = Counter()
    for event in events.values():
        if "case" not in event:
            totals["skipped"] += 1
            continue
        totals["questions"] += 1
        v = results[event["case"]]
        for n in ("63488","1000000"):
            totals[n] += int("proof" in v[n])
            totals["search_"+n] += v[n]["search"]
    doc = dict(identity,summary=dict(totals),events=events,results=results)
    tag = "reset" if args.reset else "original"
    stamp(out/f"refutations-{tag}.json",dict(doc,check=sha(doc)),True)
    print(totals)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--reset",action="store_true")
    for k in ("godot","root","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    run(cli.parse_args())

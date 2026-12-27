"""Measure optional tactical work and missed wins for a series of whole-stage cutoffs."""
import argparse
from collections import Counter,defaultdict
from math import ceil
from pathlib import Path

import build_dupre_reach as study
from check_dupre_continuation import driver
import check_dupre_guided_grants as grant
from check_dupre_native import compare
from dupre_advanced_arena import ROOT as ADV,batch
from dupre_forcing import clean
from dupre_grants import name,primary
from dupre_supplement import digest,read,require,sha
from run_dupre_challenger import stable
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

POLICIES = dict(all=11,forecast=0,one_hp=0,other_three=3,other_five=5,other_seven=7,other_nine=9)


def category(t,spec):
    f = t["forecast"]
    if t["actual"]!="worker": return "emergency"
    if f.get("stop")=="book" or t["details"]["book"].get("proposed"): return "book"
    if f["verification"]!="none": return "verified"
    if f["status"]!="completed" or f["stop"] not in ("","target"): return "partial"
    if t["commit_us"]>spec["usec"]: return "close"
    require(t["calls"]==1 and t["details"]["target"]>0 and t["details"]["depth_cap"]==9 and
            f["depth"]>0 and f["line"] and f["value"] is not None,"Invalid active request")
    return "eligible"


def collect(root,part,reset,spec):
    grade = ADV/(("reset-" if reset else "")+part+"-checked.json")
    base = root/"fresh" if reset else root
    source = base/("play-"+part)
    earlier = read(grade)
    full = read(source/"complete.json")
    compare([digest(grade),sha(full)],[digest(base/("grade-"+part)/(part+"-checked.json")),earlier["inputs"]])
    jobs,observed,counts = {},{},Counter()
    for tag,receipt in full["marks"].items():
        mark,(game,) = batch(source,tag,read(source/tag/"in.json"))
        turns = game["turns"]
        compare([receipt,earlier["results"]["games"][tag]["signal"]],[mark,sha([t["played"] for t in turns])])
        counts["games"] += 1
        for t in turns:
            if t["engine"]!="advanced": continue
            counts["turns"] += 1
            group = category(t,spec)
            counts[group] += 1
            counts["us"] += t["commit_us"]
            if group!="eligible": continue
            b = clean(t["public"])
            f = t["forecast"]
            cmd = f["line"][0]
            compare([primary(cmd),name(cmd)],[primary(t["selected"]),name(t["selected"])])
            flag = f["value"]==1000000-len(f["line"])
            task = grant.request(b,f["line"]) if flag else dict(position=b,forecast=[],movements=[],promotion=0)
            hp, = [p["current_hp"] for p in b["pieces"]
                   if p["color"]!=b["current_turn"] and p["type"].endswith("_king")]
            require(0<hp and t["id"] not in jobs,"Invalid enemy or repeated turn")
            jobs[t["id"]] = task
            observed[t["id"]] = dict(game=tag,hp=hp,first=cmd,forecast=flag,pace=t["details"]["pace"])
            counts["forecast"] += int(flag)
            counts["one"] += int(hp==1)
    return jobs,observed,dict(counts),digest(grade)


def inspect(v,x,spec):
    require(v["status"] in ("open","completed"),"Missing decision")
    before = v["before"]
    full = v["work"]+v["audit"]
    compare(spec["steps"][:len(before)],[a["depth"] for a in before])
    for field in ("work","audit","total_us"):
        values = [a[field] for a in before]+[v[field]]
        require(values==sorted(values) and values[0]>=0,"Invalid cumulative cost")
    require(max(v["work"],v["audit"])<=63488,"Exceeded allowance")
    if not x["forecast"]:
        require(before and before[0]["work"]==before[0]["audit"]==0,"Work before first stage")
    if v["status"]=="open":
        require("line" not in v and not v["confirmed"],"Incomplete proof")
        return None
    proof = v["extension_win"]
    compare([v["work"],v["audit"],full,1000000-proof["latest"]],
            [proof["search"],proof["audit"],v["resolutions"],v["value"]])
    require(0<proof["latest"]<=proof["depth"]<=11,"Unsound limit")
    first, = v["line"]
    if v["confirmed"]:
        compare([True,name(x["first"]),primary(x["first"]),[]],
                [x["forecast"],name(first),primary(first),before])
    else: compare(before[-1]["depth"],proof["depth"])
    return dict(first=name(first),before=name(x["first"]),latest=proof["latest"],depth=proof["depth"],
                status="confirmed" if v["confirmed"] else "discovered",hp=x["hp"],
                different=primary(x["first"])!=primary(first),choice=name(x["first"])!=name(first),
                role=x["pace"],strategy=sha(proof["tokens"]),over=v["total_us"]>=spec["window"])


def replay(godot,out,jobs,rows,observed,spec,smoke):
    # Include all positive answers, even if an equivalent query occurred
    # earlier. Negative checks are sampled without seeing their cost.
    picked,good = [],{}
    for i,key in enumerate(jobs):
        proposal = inspect(rows[key],observed[key],spec)
        if proposal:
            if proposal["status"]=="confirmed": require(grant.submitted(jobs[key],rows[key]["line"][0]),"Wrong claim")
            good[key] = proposal
        if proposal or i%50==0 or smoke: picked.append(key)
    for start in range(0,len(picked),8):
        ids = picked[start:start+8]
        actual = driver(out,"reach",[jobs[k] for k in ids],"sanitized")
        compare(stable([rows[k] for k in ids]),stable(actual))
    for start in range(0,len(good),8):
        ids = list(good)[start:start+8]
        reports = grant.trace(godot,out,{k:jobs[k] for k in ids},{k:rows[k] for k in ids})
        compare(ids,list(reports))
        for k,reference in reports.items():
            facts = grant.reconcile(rows[k],reference)
            cmd = rows[k]["line"][0]
            compare([cmd.get("grant"),cmd.get("promotion")],
                    [reference["grants"].get("0"),reference["promotions"].get("0")])
            good[k].update(actions=facts["actions"],prompts=facts["prompts"],leaves=facts["leaves"],
                           checked=sha(reference))
    return good,dict(instrumented=len(picked),answers=sha([stable(rows[k]) for k in picked]))


def cutoff(v,x,policy):
    depth = POLICIES[policy]
    if x["hp"]==1 and policy!="forecast": depth=11
    # No need to charge a sample of the timer if no search was started.
    if depth==0 and not x["forecast"]: return 0,0,False
    for stage in v["before"]:
        if stage["depth"]>depth:
            return stage["work"]+stage["audit"],stage["total_us"],False
    return v["work"]+v["audit"],v["total_us"],v["status"]=="completed"


def summarize(rows,observed,good,spec):
    policies,totals = {},defaultdict(Counter)
    for policy in spec["policies"]:
        times = []
        lost = []
        c = Counter()
        for k,v in rows.items():
            x = observed[k]
            n,us,win = cutoff(v,x,policy)
            c["transitions"] += n
            c["us"] += us
            c["over"] += int(us>=spec["window"])
            c["limited_us"] += min(us,spec["window"])
            c["proofs"] += int(win)
            if win:
                c["within"] += int(us<spec["window"])
                c["new_move"] += int(good[k]["different"])
                c["new_choice"] += int(not good[k]["different"] and good[k]["choice"])
            if k in good and not win: lost.append(k)
            times.append(us)
            totals[x["game"]][policy] += n
        compare(len(good),c["proofs"]+len(lost))
        times.sort()
        policies[policy] = dict(c,miss=lost,p95=times[ceil(.95*len(times))-1] if times else 0)
    return policies,{k:dict(v) for k,v in totals.items()}


def cases(args,part,build):
    spec = read(study.PLAN)
    compare(list(POLICIES),spec["policies"])
    jobs,observed,counts,ref = collect(args.root,part,args.reset,spec)
    label = ("reset-" if args.reset else "")+part
    print(label,counts,flush=True)
    smoke = args.mode=="smoke"
    if smoke:
        ids = list(dict.fromkeys(list(jobs)[:3]+[k for k,x in observed.items() if x["forecast"]][:3]))
        jobs = {k:jobs[k] for k in ids}
        observed = {k:observed[k] for k in ids}
    header = dict(build,series=label,sample=sha(jobs),observed=sha(observed),totals=counts,source=ref,
                  controls=digest(Path(grant.__file__)),judge=digest(grant.TRACE),reader=digest(Path(driver.__code__.co_filename)))
    order = list(jobs)
    dest = args.out/label
    if args.mode=="time": dest.mkdir(exist_ok=True)
    if not smoke: stamp(dest/"sample.json",dict(header,order=sha(order)),args.mode=="time")
    rows,receipts = {},{}
    for i in range(0,len(order),32):
        ids = order[i:i+32]
        tests = [jobs[k] for k in ids]
        file = dest/(str(i)+".json")
        if smoke or (args.mode=="time" and not file.exists()):
            answers = integers(driver(args.out,"reach",tests))
            record = dict(ids=ids,inputs=sha(tests),answers=answers)
            packet = dict(record,check=sha(record))
            if not smoke: stamp(file,packet,True)
        else: packet = read(file)
        compare(packet.pop("check"),sha(packet))
        compare([ids,sha(tests),len(ids)],[packet["ids"],packet["inputs"],len(packet["answers"])])
        rows.update(zip(ids,packet["answers"]))
        receipts[str(i)] = sha(packet)
        if args.mode=="time": print(label,len(rows),"/",len(jobs),flush=True)
    if args.mode=="time": return
    good,audit = replay(args.godot,args.out,jobs,rows,observed,spec,smoke)
    summary,by_game = summarize(rows,observed,good,spec)
    print(label,len(good),summary["all"],summary["one_hp"],flush=True)
    if not smoke:
        review = dict(header,packets=sha(receipts),results=good,audit=audit,policies=summary,games=by_game,
                      experiment=digest(Path(__file__)))
        stamp(args.out/("reach-"+label+".json"),dict(review,check=sha(review)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("time","grade","smoke"))
    for k in ("godot","out","root"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--series",nargs="+",required=True,choices=["regular","quiet","games","mirrors"])
    cli.add_argument("--reset",action="store_true")
    args = cli.parse_args()
    version = study.build(args.godot,args.out)
    for part in args.series: cases(args,part,version)

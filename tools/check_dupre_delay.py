"""Verify the forced loss, the selected defense and the decision delivered under cuts."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import CORE, compile_driver, files
from build_dupre_horizon import AFTER, BEFORE, replace
from check_dupre_book_play import question
from check_dupre_ending_stops import CLOCK
from check_dupre_ending_trial import batches
from check_dupre_horizon import inputs
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as GAMES
import dupre_cannon_games as cannon
from dupre_deeper import apply
from dupre_deeper_order import run
from dupre_delay import LABEL, ROOT, verified
from dupre_grants import name, replay
from dupre_native_coverage import route_key
from dupre_proofs import goal, verified as certify
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import restore, series

DRIVER = ROOT/"delay-cuts.cpp"
ARCHIVE = ROOT/"delay-checked.json"
LAST = ROOT/"last-checked.json"
KEYS = ("force","delay","force_size","delay_size","defeat_in")


def guard(out,src):
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        dest = folder/"src"
        shutil.copytree(src,dest)
        probe = folder/"ticks.patch"
        probe.write_text(replace(CLOCK.read_text(),BEFORE,AFTER))
        apply(dest,probe)
        sources = ["-I",dest,DRIVER,*(dest/k for k in CORE if k not in ("search_wire.cpp","codec.cpp"))]
        exe,info = compile_driver(folder,True,sources=sources,name="cuts")
        p = subprocess.run([exe],text=True,capture_output=True,timeout=120)
        require(not p.returncode and not p.stderr,p.stderr[-850:])
        values = list(map(int,p.stdout.split()))
        require(len(values)==4 and min(values)>0,"Missing interruptions")
        counts = dict(zip(("deadlines","work","during","last"),values))
        return dict(source=sha(files(dest)),clock=digest(probe),driver=digest(DRIVER),
                    compiler=info["compiler"],flags=info["flags"],cancel=counts["deadlines"],**counts)


def extract(q,r,*,last=False):
    used = r.get("defense_work",0)
    minimum = 64
    if used and last:
        require(r["depth"]>=2 and len(r["iterations"][1]["line"])==2 and
                r["iterations"][1]["score"]==-999998,"Defense attempted outside final reply")
        minimum = max(minimum,4*len(r["tables"][1])+1)
    allowance = min(65536,max(minimum,(r.get("resolutions",0)-used-r.get("strategy_work",0))//4))
    require(0<=used<=allowance,"Unbounded defense cost")
    if r.get("verification")!=LABEL:
        require(not set(KEYS).intersection(r),"Partial defense was published")
        return {}
    require(used and not q.get("exact") and r["status"]=="completed" and not r["stop"] and
            not any(k in r for k in ("proof","strategy","estimated_work")),"Unfinished defense")
    n = len(r["line"])
    d = r["depth"]
    if last: require(n==2,"Wrong loss for final-reply rule")
    require(2<=n<=6 and d<q["depth"] and n<=d+int(q["witness"]) and
            not {"grant","promotion"}.intersection(r["line"][0]),"Bad defense horizon")
    compare([n,n-1000000,d,d],[r["defeat_in"],int(r["value"]),len(r["iterations"]),r["attempted"]])
    compare([r["line"],r["value"]],[r["iterations"][-1]["line"],r["iterations"][-1]["score"]])
    compare(used,r["resolutions"]-r["iterations"][-1]["resolutions"])
    require(any(row["bound"]=="exact" and row["action"]==r["line"][0] and row["value"]==r["value"]
                for row in r["tables"][-1]),"Defense missing from root")
    side = q["position"]["current_turn"]
    enemy = "white" if side=="black" else "black"
    result = {}
    spent = 0
    for kind,color,win,horizon in (("force",enemy,True,n),("delay",side,False,n-1)):
        seq = r[kind]
        require(seq and len(seq)==r[kind+"_size"] and all(type(i) is int and i for i in seq),"Invalid strategy")
        require((seq[0]<0)==win,"Wrong first decision owner")
        cost = sum(max(1,-i) for i in seq)
        spent += cost
        result[kind] = goal(q["position"],color,win,horizon,limit=used),dict(
            tokens=seq,status="candidate",work=cost)
    require(spent<=used,"Uncharged strategies")
    return result


def bind(r,trees):
    force,delay = (trees[k]["summary"] for k in ("force","delay"))
    n = r["defeat_in"]
    compare([n,n-1],[force["latest"],delay["latest"]])
    require(delay["results"].get("live",0)>0,"Missing longest line")
    first, = delay["roots"]
    actor = route_key(r["line"][0])
    compare(actor,route_key(first["action"]))
    compare(-r["force"][0],len(force["roots"]))
    require(0<r["delay"][0]<=len(force["roots"]),"Selected defense outside legal roots")
    compare(actor,route_key(force["roots"][r["delay"][0]-1]["action"]))
    for key,v in trees.items():
        require(not any(k.startswith(v["side"]+"/") for k in v["summary"]["answers"]),
                "Proof depends on our answer")
        compare(r[key+"_size"],v["summary"]["all"]+v["summary"]["selected"])


def replay_certificates(godot,out,jobs,answers,*,last=False):
    tests,plans = {},{}
    for k,r in answers.items():
        for label,(q,a) in extract(jobs[k],r,last=last).items():
            tests[k+"/"+label],plans[k+"/"+label] = q,a
    if not tests: return dict(pairs=0,commands=0)
    solutions = certify(godot,out,tests,plans)
    commands = leaves = prompts = 0
    for k,r in answers.items():
        if r.get("verification")!=LABEL: continue
        pair = {label:solutions[k+"/"+label] for label in ("force","delay")}
        bind(r,pair)
        for t in pair.values():
            info = t["summary"]
            compare(t["work"],info["actions"]+info["prompts"])
            commands += t["work"]
            leaves += info["leaves"]
            prompts += info["prompts"]
    return dict(pairs=len(tests)//2,inputs=sha(tests),results=sha(solutions),commands=commands,leaves=leaves,prompts=prompts)


def samples(book,direct,source,previous,played):
    tested = read(cannon.ARCHIVE)
    info,children = cannon.setup(book,direct,source,previous,played)
    compare(tested["series"],info)
    collection = {}
    def add(label,turns):
        winner = turns[-1]["settled"]["battle"]["result"]
        for i,t in enumerate(turns):
            v = t["forecast"].get("value")
            lost = winner in ("black","white") and t["played"]["color"]!=winner
            if not ((lost and i>=len(turns)-10) or (v is not None and v< -990000)): continue
            require(not t["reason"] and t["actual"]=="worker","Unready turn "+label)
            q = question(t,t["details"]["target"],t["details"]["depth_cap"])
            collection[label+"/"+str(i+1)] = dict(query=q,us=t["commit_us"],n=len(turns)-i,
                color=t["played"]["color"],value=v,depth=t["forecast"]["depth"],winner=winner)
    for w,b,m in cannon.order():
        q = children[w,b]
        tag = m+"."+q["id"]
        start,turns = cannon.episode(played,q,m,w,b)
        compare(sha([info,tag,start]),tested["games"][tag]["header"])
        add("cannon/"+tag,turns)
    stamp,jobs = series(book,direct,source)
    compare(read(GAMES)["series"],stamp)
    for k,q in jobs.items(): add("original/"+k,restore(source,k,q)[1])
    return collection


def prefix(q,old,new):
    m = new["depth"]
    compare(old["iterations"][:m],new["iterations"])
    compare(old["tables"][:m],new["tables"])
    require(m<=old["depth"] and q["depth"]>m and not new["stop"],"Invalid cutoff")


def report(q,x,y):
    if y.get("verification")==LABEL: prefix(q,x,y)
    if not y.get("defense_work"): compare(x,y)
    def decision(r):
        return dict(move=name(r["line"][0]),depth=r["depth"],score=r["value"],stop=r["stop"],
                    work=r["resolutions"],verification=r["verification"])
    return dict(before=decision(x),after=decision(y),work=y.get("defense_work",0),
                proved=y.get("defeat_in"),changed=route_key(x["line"][0])!=route_key(y["line"][0]))


def guard_samples(folder,jobs,answers,trial,*,last=False):
    cuts = []
    for k,r in answers.items():
        if r.get("verification")!=LABEL: continue
        start,end = r["iterations"][-1]["resolutions"],r["resolutions"]
        for w in sorted({start-1,start,(start+end)//2,end-1,end}):
            cuts.append((k,dict(jobs[k],work=w)))
    require(cuts,"No proof cut cases")
    selected = [q for _,q in cuts]
    builds = [batches(trial/d/"checks",selected) for d in ("engine","guard")]
    compare(*builds)
    totals = Counter()
    for (k,q),r in zip(cuts,builds[0]):
        extract(q,r,last=last)
        ref = answers[k]
        if q["work"]<ref["resolutions"]:
            compare(["work",q["work"],"none"],[r["stop"],r["resolutions"],r["verification"]])
            if q["work"]>=ref["iterations"][-1]["resolutions"]:
                compare([ref["line"],ref["value"]],[r["line"],r["value"]])
        else: compare(ref,r)
        totals[r["status"]] += 1
    return dict(n=len(cuts),inputs=sha(cuts),outputs=sha(builds[0]),statuses=totals)


def check(godot,book,direct,source,baseline,previous,trial,played,out):
    out.mkdir(exist_ok=True)
    version = verified(book,previous,trial)
    last = bool(version["last"])
    clock = guard(out,trial/"src")
    print("Interruptions",clock,flush=True)
    cases = samples(book,direct,source,previous,played)
    controls = list(inputs(read(baseline/"boards.json"),direct))
    compare(587,len(controls))
    fixed = [batches(d/"engine/checks",controls) for d in (previous,trial)]
    jobs,proofs,changes,lines = {},{},{},{}
    for i,(q,x,y) in enumerate(zip(controls,*fixed)):
        if x==y: continue
        label = "control/"+str(i)
        jobs[label],proofs[label] = q,y
        changes[label] = report(q,x,y)
    print("Changed controls",len(changes),flush=True)
    distinct = {}
    for t in cases.values():
        q = t["query"]
        compare(q,distinct.setdefault(q["id"],q))
    packets = list(distinct.values())
    prior,current = [dict(zip(distinct,run(d/"engine",packets))) for d in (previous,trial)]
    reports = {}
    for k,q in distinct.items():
        before,after = prior[k],current[k]
        reports[k] = report(q,before,after)
        jobs[k],proofs[k] = q,after
    for k,r in proofs.items():
        if r["verification"]==LABEL or r.get("defense_work"):
            p = jobs[k]["position"]
            for it in r["iterations"]: lines[sha([p,it["line"]])] = p,it,False
    with TemporaryDirectory(dir=out) as tmp:
        checks = replay_certificates(godot,Path(tmp)/"proof",jobs,proofs,last=last)
        (Path(tmp)/"lines").mkdir()
        audit = replay(godot,Path(tmp)/"lines",lines)
    limits = guard_samples(out,jobs,proofs,trial,last=last)
    mapping = {k:dict(r,query=r["query"]["id"]) for k,r in cases.items()}
    report_data = dict(version=version,method=digest(Path(__file__)),games=digest(GAMES),
        cannon=digest(cannon.ARCHIVE),inputs=sha(cases),clock=clock,controls=dict(n=len(controls),
        inputs=sha(controls),changed=changes,outputs=[sha(v) for v in fixed]),attempts=mapping,
        distinct=reports,before=sha(prior),after=sha(current),certificates=checks,replay=audit,cuts=limits)
    save(out/"games.json",cases)
    save(out/(LAST if last else ARCHIVE).name,report_data)
    print("Verified",checks,limits["n"],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","baseline","previous","trial","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

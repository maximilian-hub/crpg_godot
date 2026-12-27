"""Separate an interrupted grant comparison from the later losses in the two Quarterly games."""
import argparse
from collections import Counter
from pathlib import Path

from analyze_dupre_advanced_records import answer
from build_dupre_resistance import layout
from check_dupre_advanced import ARCHIVE,calculate
from check_dupre_advanced_cutoffs import verify
from check_dupre_native import compare
from dupre_advanced_arena import ROOT,batch
from dupre_advanced_live import clean
from dupre_advanced_replay import play_lines,proofs,safety
from dupre_grants import name
from dupre_native_coverage import request
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from review_dupre_advanced_saves import prove
from run_dupre_wraith_targets import integers

PLAN = ROOT/"quarterly.json"


def sources(root):
    plan = read(PLAN)
    games = root/"play-quiet"
    log = read(games/"complete.json")
    receipt = root/"grade-quiet/quiet-checked.json"
    source = read(receipt)
    compare(digest(ROOT/receipt.name),digest(receipt))
    compare(sha(log),source["inputs"])
    samples = {}
    for tag,n in zip(plan["source"],plan["actions"]):
        mark,(item,) = batch(games,tag,read(games/tag/"in.json"))
        compare(log["marks"][tag],mark)
        turns = item["turns"]
        result = source["results"]["games"][tag]
        compare(["openings",n+9,sha([t["played"] for t in turns])],[result["result"],len(turns),result["signal"]])
        samples[tag] = turns
    a,b = samples.values()
    compare(8,next(i for i,(x,y) in enumerate(zip(a,b),1) if x["played"]!=y["played"]))
    compare(a[7]["public"],b[7]["public"])
    compare(a[7]["forecast"]["line"][0],b[7]["forecast"]["pair"]["prior"]["action"])
    return samples,dict(source=digest(receipt),plan=digest(PLAN),method=digest(Path(__file__)))


def partial(t):
    f = t["forecast"]
    pair = f["pair"]
    compare(["advanced",6,7,"clock","partial_comparison",[],False],
            [t["engine"],f["depth"],pair["depth"],f["stop"],f["status"],
             t["details"]["tried"],bool(t["details"]["book"].get("proposed"))])
    compare(["exact","exact"],[pair[branch]["bound"] for branch in ("prior","alternative")])
    compare([pair["prior"]["action"],pair["alternative"]["action"]],
            [f["iterations"][-1]["line"][0],f["line"][0]])
    return pair


def check_earlier(godot,origin,build,folder,samples):
    engine = build/"engine/checks"
    code = digest(engine)
    compare(read(ARCHIVE)["header"]["binary"],code)
    rows,lines,starts = {},{},{}
    for tag,turns in samples.items():
        for number,t in enumerate(turns,1):
            f = t["forecast"]
            if t["engine"]!="advanced" or f["status"]!="partial_comparison": continue
            key = tag+"."+str(number)
            p,pair = t["public"],partial(t)
            q = request(key,p,depth=7)
            print("Completing",key,flush=True)
            full = integers(answer(engine,code,q,folder/"cache"))
            print("Scoring all",key,full["resolutions"],flush=True)
            exact = integers(answer(engine,code,dict(q,exact=True),folder/"cache"))
            data = verify({key:dict(pair=pair)},full,exact)
            for trial in (full,exact):
                for it in trial["iterations"]:
                    lines[sha([p,it["line"],it["score"]])] = p,it
            ids = {}
            for role,m in (("six",pair["prior"]["action"]),("played",f["line"][0]),("best",full["line"][0])):
                h = sha([p,m])
                ids[role] = h
                starts[h] = dict(id=h,position=p,moves=[m],cost=50)
            margin = data["score"]-pair["alternative"]["value"]
            rows[key] = dict(data,actions=ids,pair=pair,gap=margin,actual=f["resolutions"])
            print("Gap",key,margin,flush=True)
    compare(8,len(rows))
    _,replay = play_lines(godot,folder/"earlier-lines",lines,set())
    facts,risks,_ = safety(godot,folder,starts)
    save(folder/"quarterly-earlier.json",dict(origin,engine=code,positions=rows,replay=replay,risks=risks,facts=facts))
    print("Seven-ply gaps",Counter(r["gap"] for r in rows.values()),flush=True)


def horizon(t,r):
    f = t["forecast"]
    compare(["advanced",7,"target","none",[],False],[t["engine"],f["depth"],f["stop"],f["verification"],
            t["details"]["tried"],bool(t["details"]["book"].get("proposed"))])
    require(len(r["iterations"])>=7 and r["depth"]==len(r["iterations"]),"Lost a completed iteration")
    compare([f["line"],f["value"],f["resolutions"]],
            [r["iterations"][6]["line"],r["iterations"][6]["score"],r["iterations"][6]["resolutions"]])
    result = {}
    for it in r["iterations"][6:]:
        d = it["depth"]
        result[str(d)] = dict(move=it["line"][0],score=it["score"],work=it["resolutions"])
    if r["status"]=="partial_comparison":
        result["partial"] = dict(move=r["line"][0],score=r["pair"]["alternative"]["value"],
                                 work=r["resolutions"])
    return result

def check_later(godot,origin,build,table,finder,resist,folder,samples):
    spec = read(PLAN)
    compare([56_000_000,10_000_000],[spec["search_limit"],spec["proof_limit"]])
    ref = layout(finder,resist)
    engine = build/"engine/checks"
    code = digest(engine)
    compare(read(ARCHIVE)["header"]["binary"],code)
    rows,jobs,results,probes = {},{},{},{}
    questions,verdicts = {},{}
    def test(p,who,n,guide=None):
        q = goal(p,who,True,n,limit=spec["proof_limit"],guide=guide)
        key = sha(q)
        questions[key] = q
        return key

    for tag,n in zip(spec["source"],spec["actions"]):
        turns = samples[tag]
        t = turns[n-1]
        p = t["public"]
        q = jobs[tag] = request(tag,p,depth=10,work=spec["search_limit"])
        print("Extending",tag,n,flush=True)
        trial, = calculate(engine,[q],folder/"cache","depth")
        results[tag] = trial
        r = integers(trial)
        choices = horizon(t,r)
        who = turns[-1]["settled"]["battle"]["result"]
        original = [v["played"] for v in turns[n-1:]]
        compare(10,len(original))
        compare(clean(p),clean(turns[n-2]["settled"]))
        before = test(p,who,len(original),original)
        rows[tag] = dict(action=n,choices=choices,prior=before,who=who,stop=r["stop"],status=r["status"],
                         prediction=t["forecast"]["estimated_work"],depth=r["depth"],us=t["commit_us"],
                         work=r["resolutions"],answer=sha(r))
        for depth,entry in choices.items():
            m = entry["move"]
            h = sha([p,m])
            probes[h] = dict(id=h,position=p,moves=[m],cost=50)
            entry["check"] = h
        print("Choices",tag,[(d,name(v["move"]),v["score"],v["work"]) for d,v in choices.items()],flush=True)
    checks = proofs(godot,folder,table,jobs,results)
    facts,risks,children = safety(godot,folder,probes)
    for tag,v in rows.items():
        turns = samples[tag]
        n = v["action"]
        initial = v["choices"]["7"]
        compare(clean(turns[n-1]["settled"]),clean(children[initial["check"]]))
        for entry in v["choices"].values():
            child = children[entry["check"]]
            require(not child["battle"]["over"],"Unexpected end at the fork")
            guide = [t["played"]for t in turns[n:]] if entry["check"]==initial["check"] else None
            entry["after"] = test(child,v["who"],9,guide)
    for key,q in questions.items():
        print("Checking",key[:12],q["depth"],flush=True)
        prove(godot,resist,folder/"goals",{key:q},verdicts)
        print(key[:12],verdicts[key]["status"],flush=True)
    save(folder/"quarterly-later.json",dict(origin,engine=code,referee=ref["version"],positions=rows,
        checks=checks,risks=risks,facts=facts,verdicts=verdicts))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("part",choices=("earlier","later"))
    for k in ("godot","root","build","table","finder","resist","out"):
        cli.add_argument("--"+k,required=True,type=Path)
    data = cli.parse_args()
    boards,source = sources(data.root.resolve())
    folder = data.out.resolve()/data.part
    (folder/"cache").mkdir(parents=True,exist_ok=True)
    paths = (data.godot.resolve(),source,data.build.resolve())
    if data.part=="earlier":
        check_earlier(*paths,folder,boards)
    else:
        check_later(*paths,data.table.resolve(),data.finder.resolve(),data.resist.resolve(),folder,boards)

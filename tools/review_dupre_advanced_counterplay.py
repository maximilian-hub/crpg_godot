"""Check the two actual Classic losses after leaving a loop, including very large survival trees."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_resistance import analyze, layout
from check_dupre_native import compare
from dupre_advanced_replay import advance
from dupre_grants import name
from dupre_proofs import goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from prove_dupre_pairs import opposite
import review_dupre_advanced_consequences as study
import review_dupre_advanced_forks as forks
from review_dupre_advanced_saves import prove
from time_dupre_advanced_regular import stamp

PLAN = study.ROOT/"counterplay.json"
SERIES = "mirrors"


def requests(godot,root,book,build):
    """Regenerate the exact questions, including original move ordering hints."""
    src = root/"consequences"
    report = read(study.ROOT/"forks-mirrors.json")
    base = study.ROOT/"consequences-mirrors.json"
    compare([digest(base),digest(Path(forks.__file__)),forks.LIMIT],
            [report["inputs"],report["script"],report["limit"]])
    original = read(base)
    starts,header = study.begin(root,SERIES)
    compare([header["inputs"],digest(Path(study.__file__)),digest(study.PLAN)],
            [original["inputs"],original["script"],original["plan"]])
    cases = {k:c for k,c in starts.items() if forks.deadlines(original["positions"][k])}
    exe = dict(advanced=build/"engine/checks",openings=players(book)[0]/"checks")
    hashes = {k:digest(p) for k,p in exe.items()}
    compare(hashes,original["drivers"])
    states,_,_,moves = study.play(godot,exe,hashes,src/SERIES,cases,read(study.PLAN)["limit"])
    jobs = {}
    for label,entry in report["rows"].items():
        key = label.split(".")[0]
        compare([cases[key]["game"],cases[key]["start"]],[entry["game"],entry["start"]])
        for arm in study.BRANCHES:
            job = forks.request(states[key,arm],moves,entry["target"],entry["finish"])
            code = entry["tests"][arm]
            compare(sha(job),code)
            compare(job,jobs.setdefault(code,job))
    compare(set(jobs),set(report["results"]))
    return report,jobs


def attack(godot,finder,out,q,limit):
    """A last-ply screen can propose a win. Its failure can never establish a defense."""
    test = dict(q,limit=limit)
    code = sha(test)
    qs = {code:test}
    candidate = propose(finder,qs)
    row = candidate[code]
    result = dict(case=code,work=row["work"],search=row["status"],status="open")
    if row["status"]=="candidate":
        with TemporaryDirectory(dir=out) as tmp:
            tree = verified(godot,Path(tmp)/"attack",qs,candidate)[code]
        summary = tree["summary"]
        first, = summary["roots"]
        result.update(status="won",first=name(first["action"]),tree=sha(tree),
                      **{field:summary[field] for field in ("actions","prompts","leaves","latest")})
    return result


def split(godot,finder,out,q,limit):
    """The first ply is an exhaustive Godot tree, not a list supplied by either player."""
    p,target = q["position"],q["side"]
    require(p["current_turn"]==target and q["depth"]>1,"Expected the attacking side to act")
    jobs = {"all":goal(p,opposite(target),False,1,limit=5000)}
    with TemporaryDirectory(dir=out) as tmp:
        tree = verified(godot,Path(tmp)/"one",jobs,propose(finder,jobs))["all"]
        summary = tree["summary"]
        n = len(summary["roots"])
        require(n>0,"Empty set of first actions")
        compare([[-n],n,n,{"live":n},0],
                [tree["tokens"],summary["actions"],summary["leaves"],summary["results"],summary["prompts"]])
        tasks = [dict(id=str(i),position=p,moves=[r["action"]],cost=50)
                 for i,r in enumerate(summary["roots"])]
        rows = advance(godot,Path(tmp)/"play",tasks)
    children,edges = {},[]
    for job,row in zip(tasks,rows):
        after = row["position"]
        require(not after["battle"]["over"] and not row["turns"][0]["answers"],"Unsettled root")
        child = goal(after,target,True,q["depth"]-1,limit=limit)
        code = sha(child)
        compare(child,children.setdefault(code,child))
        edges.append(dict(action=job["moves"][0],child=code))
    compare(n,len(edges))
    return dict(edges=edges,tree=sha(tree)),children


def needed(edges,screen):
    """One winning move refutes survival. Every legal move needs a defense to prove it."""
    keys = list(dict.fromkeys(r["child"] for r in edges))
    require(keys and all(k in screen for k in keys),"Incomplete proposals")
    winners = [k for k in keys if screen[k]["status"]=="won"]
    if winners:
        return [min(winners,key=lambda k:screen[k]["commands"])]
    if all(screen[k]["status"]=="survives" for k in keys):
        return keys
    return []


def outcome(edges,answers):
    keys = {r["child"] for r in edges}
    require(keys and set(answers)<=keys,"Unrelated proof")
    if any(row["status"]=="won" for row in answers.values()):
        return "won"
    if set(answers)==keys and all(row["status"]=="survives" for row in answers.values()):
        return "survives"
    return "open"


def method(godot,finder,resist):
    ref = layout(finder,resist)["version"]
    prior = study.ROOT/"forks-mirrors.json"
    compare(read(prior)["referee"],ref)
    return dict(source=digest(prior),plan=digest(PLAN),method=digest(Path(__file__)),referee=ref,
                godot=digest(godot),rules=read(study.ROOT/"release.json")["rules"])


def screen(godot,root,book,build,finder,resist,out):
    cfg = read(PLAN)
    version = method(godot,finder,resist)
    out.mkdir(exist_ok=True)
    original,jobs = requests(godot,root,book,build)
    attempts,panels,tests,observations = {},{},{},{}
    known = original["results"].copy()
    for k,q in jobs.items():
        if known[k]["status"]!="open": continue
        print("One-sided search",k[:12],flush=True)
        known[k] = attempts[k] = attack(godot,finder,out,q,cfg["attack_limit"])
        print(k[:12],known[k],flush=True)
    for entry in original["rows"].values():
        k,other = (entry["tests"][arm] for arm in ("control","departure"))
        if known[k]["status"]!="open" or known[other]["status"]!="won": continue
        panel,children = split(godot,finder,out,jobs[k],cfg["child_limit"])
        for key,q in children.items():
            compare(q,tests.setdefault(key,q))
            if key in observations: continue
            r = analyze(resist/"analysis",{key:q})[key]
            observations[key] = dict(status=r["status"],work=r["work"],
                                     commands=sum(max(1,-i) for i in r["tokens"]))
            print("Proposal",entry["game"],len(observations),key[:12],observations[key],flush=True)
        required = needed(panel["edges"],observations)
        panels[k] = dict(panel,game=entry["game"],required=required)
    stamp(out/"children.json",tests,True)
    stamp(out/"proposals.json",dict(version,tests=sha(tests),attempts=attempts,panels=panels,
                                    screen=observations),True)


def review(godot,finder,resist,out):
    report = read(out/"proposals.json")
    jobs = read(out/"children.json")
    for field,v in method(godot,finder,resist).items(): compare(v,report[field])
    compare([sha(jobs),set(jobs)],[report["tests"],set(report["screen"])])
    proofs,results = {},{}
    for k,panel in report["panels"].items():
        required = needed(panel["edges"],report["screen"])
        compare(required,panel["required"])
        for i,code in enumerate(required,1):
            compare(sha(jobs[code]),code)
            prove(godot,resist,out/"proofs",{code:jobs[code]},proofs)
            tree = proofs[code]
            proposed = report["screen"][code]
            compare([proposed["status"],proposed["work"],proposed["commands"]],
                    [tree["status"],tree["work"],tree["actions"]+tree["prompts"]])
            print(panel["game"],i,len(required),tree["status"],tree["actions"],flush=True)
        status = outcome(panel["edges"],{code:proofs[code] for code in required})
        counts = Counter(report["screen"][a["child"]]["status"] for a in panel["edges"])
        results[k] = dict(game=panel["game"],status=status,branches=len(panel["edges"]),
                          verified=len(required),candidates=dict(counts))
        print(results[k],flush=True)
    stamp(out/"counterplay-checked.json",dict(report,proofs=proofs,results=results),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("part",choices=("screen","review"))
    for key in ("godot","root","book","build","finder","resist"): cli.add_argument("--"+key,type=Path,required=True)
    args = cli.parse_args()
    out = args.root.resolve()/"divisions"
    paths = [getattr(args,k).resolve() for k in ("godot","root","book","build","finder","resist")]
    if args.part=="screen":
        screen(*paths,out)
    else:
        review(paths[0],paths[4],paths[5],out)

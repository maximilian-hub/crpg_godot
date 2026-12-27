"""Challenge actual outcomes under fresh opposition, including a second response policy."""
import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_grants as original
import compare_dupre_responses as response
import review_dupre_development as review
from build_dupre_book import players
from check_dupre_extended_clock import ARCHIVE as CLOCK
from check_dupre_native import compare
from dupre_combined import prove
from dupre_lab_play import replay as certificates
from dupre_supplement import digest,read,require,save,sha
from time_dupre_extended_depth import CAPS,MODES,positions

PLAN = CLOCK.parent/"clock-opposition.json"
DRIVER = Path(__file__)


def variants(block):
    result = {}
    for r in block:
        f = {k:r[k] for k in ("board","move","risks")}
        branch = result.setdefault(r["action"],dict(f,samples=[]))
        compare(f,{k:branch[k] for k in f})
        branch["samples"].append({k:r[k] for k in (
            "us","depth","attempted","work","value","verified","actual","error","stop","status")})
    return result


def distinct(tests,roots):
    sets = defaultdict(lambda:{arm:[] for arm in CAPS})
    for row in tests.values():
        sets[row["key"],row["pace"]][row["player"]].append(row)
    compare({(k,p) for k in roots for p in MODES},set(sets))
    unique,observed = {},{}
    for (k,mode),arms in sets.items():
        compare([3,3],[len(v) for v in arms.values()])
        left,right = (variants(rows) for rows in arms.values())
        common = sorted(set(left)&set(right))
        name = mode+"/"+k
        evidence = observed[name] = dict(common=common,pairs=[],counts=[len(left),len(right)])
        for a,x in left.items():
            for b,y in right.items():
                if a==b:
                    compare([x["board"],x["risks"]],[y["board"],y["risks"]])
                    continue
                tag = sha([k,a,b])
                prior = unique.setdefault(tag,dict(key=k,actor=roots[k]["current_turn"],samples=[],
                            players={review.CONTROL:dict(x,samples={}),"twenty":dict(y,samples={})}))
                prior["samples"].append(name)
                evidence["pairs"].append(tag)
                for arm,item in zip((review.CONTROL,"twenty"),(x,y)):
                    choice = prior["players"][arm]
                    for f in ("board","risks","move"): compare(choice[f],item[f])
                    choice["samples"][mode] = item["samples"]
    return unique,observed


def challenge(godot,engine,folder,cases,boards,policy,arm):
    wanted = {r["board"] for c in cases.values() for r in c["players"].values()}
    nodes = {k:v for k,v in boards.items() if k in wanted}
    compare(wanted,{sha(v) for v in nodes.values()})
    for c in cases.values():
        for row in c["players"].values():
            p = nodes[row["board"]]
            compare(row["board"],sha(p))
            compare(p["battle"]["result"],row["risks"]["winner"])
            if not p["battle"]["over"]:
                compare(row["risks"]["retained"],p["current_turn"]==c["actor"])
    print("Distinct comparisons",len(cases),"boards",len(nodes),flush=True)
    lines,claims,short = {},{},{}
    first = review.search(engine,nodes,(5,6,7),lines,claims,short)
    choices,steps = review.actions(nodes,first,(5,6,7))
    print("Distinct replies",len(steps),flush=True)
    with TemporaryDirectory(dir=folder) as tmp:
        out = Path(tmp)
        turns = policy.advance(godot,out,list(steps.values()))
        after = {r["id"]:r["position"] for r in turns}
        fresh = review.search(engine,after,(6,7),lines,claims,short)
        comparisons = review.differences(dict(changed=cases),nodes,choices,after,fresh)
        proofs = prove(godot,out/"trees",claims)
        direct = certificates(godot,out,short,{})
        (out/"lines").mkdir()
        evidence = policy.replay(godot,out/"lines",lines)
    detail = dict(choices=choices,after=after,fresh=fresh)
    save(folder/"continuations.json",detail)
    return dict(boards=len(nodes),replies=len(steps),forecasts=len(first)+len(fresh),defense=sha(first),
                results=sha(detail),steps=sha(turns),claims=sha(proofs),short=direct,replay=evidence,
                comparisons=comparisons,summary=review.count(comparisons,arm))


def identity(study,protocol):
    return dict(driver=digest(DRIVER),source=digest(study),plan=digest(protocol),review=digest(Path(review.__file__)))


def tested(archive,folder):
    record = read(archive)
    compare(record,read(folder/archive.name))
    nodes = read(folder/"positions.json")
    compare(record["positions"],sha(nodes))
    return record,nodes


def altered(godot,book,source,trial,out,arm):
    archive = response.archive(arm)
    study,nodes = tested(archive,source)
    cfg = response.RESPONSES[arm]
    version = cfg.checked(book,trial)
    compare(study["version"],version)
    out.mkdir(exist_ok=True)
    results = {}
    for label,engine,policy in (("prior",players(book)[0],original),(arm,trial/"engine",cfg.policy)):
        folder = out/label
        folder.mkdir(exist_ok=True)
        results[label] = challenge(godot,engine,folder,study["changed"],nodes,policy,arm)
        print(label,results[label]["summary"])
    record = dict(identity=identity(archive,response.plan(arm)),version=version,results=results)
    save(out/"opposition.json",record)


def timed(godot,book,source,baseline,direct,games,out):
    study,nodes = tested(CLOCK,source)
    groups,roots = positions(baseline,book,direct,games)
    tests = study["tests"]
    for t in tests.values():
        compare(groups[t["key"]],t["group"])
        require(t["board"] in nodes,"Unknown successor")
    pairs,observed = distinct(tests,roots)
    engine,_,version = players(book)
    out.mkdir(exist_ok=True)
    results = challenge(godot,engine,out,pairs,nodes,original,"twenty")
    subsets = {}
    for mode in MODES:
        selected = {key:results["comparisons"][key] for key,c in pairs.items()
                    if mode in c["players"]["twenty"]["samples"]}
        subsets[mode] = review.count(selected,"twenty")
    record = dict(identity=identity(CLOCK,PLAN),version=version,sample=observed,pairs=pairs,
                  groups=groups,subsets=subsets,**results)
    save(out/"clock-opposition-checked.json",record)
    print(results["summary"],subsets)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(required=True)
    arms = [(k,altered,("trial",)) for k in response.RESPONSES]
    for label,method,extra in arms+[("clock",timed,("baseline","direct","games"))]:
        case = sub.add_parser(label)
        paths = ("godot","book","source",*extra,"out")
        for k in paths: case.add_argument("--"+k,type=Path,required=True)
        case.set_defaults(method=method,paths=paths,arm=label)
    args = cli.parse_args()
    options = {} if args.arm=="clock" else dict(arm=args.arm)
    args.method(*(getattr(args,k).resolve() for k in args.paths),**options)

"""Compare the isolated early rook order again in the full Advanced engine."""
import argparse
import base64
import json
from pathlib import Path
import zlib

from build_dupre_book import players
from check_dupre_advanced import calculate,describe,key,performance,starts
from check_dupre_advanced_targets import engine
from check_dupre_native import compare
from check_dupre_rook_lead import ARCHIVE as ORIGINAL,ROOT,possible
from dupre_advanced_budget import settings
from dupre_advanced_replay import proofs,safety
from dupre_development_cases import cases
from dupre_pace import TARGETS
from dupre_supplement import digest,read,require,save,sha
from review_dupre_alternatives import challenge,original

PLAN = ROOT/"combined-plan.json"
PACK = ROOT/"combined-positions.json"
ARCHIVE = ROOT/"combined-checked.json"
ARMS = ("prior","leader")


def freeze(book,direct,source,public,history,out):
    links,jobs = cases(book,direct,source,public,history)
    encode(dict(links=links,jobs=jobs),out)


def encode(data,out):
    require(not out.exists(),"Choose a new fixture")
    raw = json.dumps(data,separators=(",",":")).encode()
    save(out,dict(source=digest(ORIGINAL),zlib=base64.b64encode(zlib.compress(raw,9)).decode()))
    requests(out)


def requests(path=PACK):
    pack = read(path)
    compare(digest(ORIGINAL),pack["source"])
    base = read(ORIGINAL)
    data = json.loads(zlib.decompress(base64.b64decode(pack["zlib"],validate=True)))
    links,samples = data["links"],data["jobs"]
    compare([False,692,802,base["inputs"],base["links"]],[base["quick"],len(samples),len(links),sha(samples),sha(links)])
    cap = read(PLAN)["work"]
    compare([6000000,24],[cap,sum(q["work"]>=0 for q in samples.values())])
    names = {TARGETS[k]:k for k in settings()}
    jobs = {}
    for k,q in samples.items():
        mode = names[q["target"]]
        work = cap if q["work"]<0 else q["work"]
        spec = dict(q,id="",work=work,**settings()[mode])
        spec["id"] = sha(spec)
        jobs[k] = spec
    return links,jobs


def arm(book,table,build,out,jobs,label,run):
    version = engine(book,table,build)
    compare(label=="leader","leader" in version["components"])
    rows = dict(zip(jobs,calculate(build/"engine/checks",list(jobs.values()),out,"work")))
    compare(len(jobs),len(rows))
    require(all(r.get("depth") for r in rows.values()),"Missing opening decision")
    result = dict(version=version,plan=digest(PLAN),pack=digest(PACK),cases=sha(jobs),results=sha(rows),
                  totals=performance(list(rows.values())))
    path = out/(label+".json")
    if run and not path.exists(): save(path,result)
    stored = read(path)
    compare(json.loads(json.dumps(result)),stored)
    print(label,stored["totals"],flush=True)
    return stored,rows


def compare_orders(jobs,a,b):
    reached,touched,changed,depths = [],[],[],{}
    for k,q in jobs.items():
        x,y = a[k],b[k]
        if possible(q,x): reached.append(k)
        else: compare(x,y,k)
        if x==y: continue
        touched.append(k)
        for f in ("tables","iterations"): compare(x[f][:6],y[f][:6],k)
        for i,j in zip(x["iterations"],y["iterations"]): compare(i["score"],j["score"],k)
        compare(x["stop"]=="book",y["stop"]=="book")
        require(x["stop"]!="book",k)
        if x["line"][0]!=y["line"][0]: changed.append(k)
        if x["depth"]!=y["depth"]: depths[k] = [x["depth"],y["depth"]]
    return reached,touched,changed,depths


def review(godot,book,table,prior,leader,out):
    links,jobs = requests()
    versions,answers = {},{}
    for label,build in zip(ARMS,(prior,leader)):
        versions[label],answers[label] = arm(book,table,build,out,jobs,label,False)
    before,after = (versions[k]["version"] for k in ARMS)
    compare(before["components"],[k for k in after["components"] if k!="leader"])
    reached,touched,changed,depths = compare_orders(jobs,*answers.values())
    print("Eligible",len(reached),"affected",len(touched),"changed",len(changed),"depth",len(depths),flush=True)
    queries = {label+"/"+k:jobs[k] for label in ARMS for k in touched}
    records = {label+"/"+k:answers[label][k] for label in ARMS for k in touched}
    replay = proofs(godot,out,table,queries,records)
    risk,checked,boards = safety(godot,out,starts(queries,records))
    changes,positions,rows = {},{},{}
    for k in touched:
        q = jobs[k]
        players_at_root = {}
        for label,items in answers.items():
            r = items[k]
            info = describe(q,r,risk,boards)
            info["risks"] = info.pop("safety")
            players_at_root[label] = info
            positions[info["board"]] = boards[key(q,r)]
        x,y = (v["risks"] for v in players_at_root.values())
        actor = q["position"]["current_turn"]
        require(x["safe"]<=y["safe"] and (x["winner"]!=actor or y["winner"]==actor),k)
        item = dict(actor=actor,players=players_at_root,samples=[s for s,v in links.items() if v==k])
        if k in changed: changes[k] = item
        else: rows[k] = item
    opposition = challenge(godot,players(book)[0],out,changes,positions,original,"leader") if changes else {}
    print(opposition.get("summary",{}),flush=True)
    save(out/ARCHIVE.name,dict(script=digest(Path(__file__)),arms=versions,eligible=reached,
         same_move=rows,changes=changes,depths=depths,checks=checked,replay=replay,opposition=opposition))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","table","prior","leader","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--arm",choices=(*ARMS,"review"),required=True)
    args = cli.parse_args()
    godot,book,table,prior,leader,out = (getattr(args,k).resolve() for k in keys)
    out.mkdir(exist_ok=True)
    if args.arm=="review": review(godot,book,table,prior,leader,out)
    else: arm(book,table,prior if args.arm=="prior" else leader,out,requests()[1],args.arm,True)

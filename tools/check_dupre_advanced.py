"""Common-work comparison against the last behavior-preserving optimization."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

from build_dupre_engine import checked,files
from check_dupre_ending_trial import batches
from check_dupre_native import compare
from dupre_advanced import ROOT,check
from dupre_advanced_cases import FIXTURE,load
from dupre_advanced_replay import proofs,safety
from dupre_grants import name
from dupre_match_safety import first
from dupre_native_coverage import route_key
from dupre_nodes import ARCHIVE as BEFORE
from dupre_supplement import digest,read,require,save,sha

ARCHIVE = ROOT/"search.json"


def verify(book,table,reference,build):
    reference = reference/"both"
    prior = read(BEFORE)["record"]["players"]["both"]
    compare(prior["source"],sha(files(reference/"src")))
    compare(prior["driver"]["binary"],digest(reference/"checks"))
    composition = read(build/"expected.json")
    options = list(composition["components"])[1:]
    compare(composition,check(book,table,options,build))
    trial = checked(build/"engine",build/"src")
    compare(composition["source"],trial["source"])
    return dict(control=prior["source"],inputs=digest(FIXTURE),algorithm=composition["source"],
                composition=digest(build/"expected.json"),options=options,binary=trial["drivers"]["checks"]["binary"])


def calculate(exe,questions,out,group):
    """Cache isolated chunks. Invalidate on any executable or question change."""
    signature = digest(exe)
    data = []
    width = 4 if group=="work" else 24
    for i in range(0,len(questions),width):
        batch = questions[i:i+width]
        key = sha([signature,batch])
        path = out/(key+".z")
        if not path.exists():
            records = batches(exe,batch)
            payload = dict(key=key,rows=records,answers=sha(records))
            raw = json.dumps(payload,separators=(",",":")).encode()
            tmp = path.with_suffix(".partial")
            tmp.write_bytes(zlib.compress(raw,1))
            tmp.replace(path)
        sealed = json.loads(zlib.decompress(path.read_bytes()))
        compare([key,len(batch),sealed["answers"]],[sealed["key"],len(sealed["rows"]),sha(sealed["rows"])])
        data.extend(sealed["rows"])
        if group=="work": print(exe.parent.name,len(data),flush=True)
    compare(len(questions),len(data))
    return data


def performance(rows):
    active = [r for r in rows if r["status"]!="unsupported"]
    return dict(answered=len(active),statuses=Counter(r["status"] for r in rows),
                work=sum(r["resolutions"] for r in active),nodes=sum(r["nodes"] for r in active),
                depths=Counter(str(r["depth"]) for r in active),proofs=Counter(r["verification"] for r in active),
                stops=Counter(r["stop"] for r in active))


def key(q,r):
    return sha([q["position"],r["line"][0]])


def starts(jobs,results):
    candidates = {}
    for k,q in jobs.items():
        r = results[k]
        if not r.get("depth") and r.get("verification")!="tablebase": continue
        h = key(q,r)
        value = dict(id=h,position=q["position"],moves=r["line"][:1],cost=50)
        compare(value,candidates.setdefault(h,value))
    return candidates


def describe(q,r,risks,children):
    h = key(q,r)
    return dict(work=r["resolutions"],depth=r["depth"],selection=r["status"],stop=r["stop"],
            score=r["value"],move=name(r["line"][0]),verified=r["verification"],
            safety=risks.get(h),board=sha(children[h]) if h in children else "")


def diff(queries,a,b,before,after):
    cases,changes,alerts = {},Counter(),{}
    for k,q in queries.items():
        x,y = a[k],b[k]
        if x["status"]=="unsupported" or y["status"]=="unsupported":
            compare(x,y,k)
            continue
        first_action = route_key(x["line"][0])!=route_key(y["line"][0]) or x["line"][0].get("grant")!=y["line"][0].get("grant")
        prior = describe(q,x,*before)
        result = describe(q,y,*after)
        certified = y["verification"] in ("tablebase","longest_defense","strategy_win","won","retained_win","reply_win")
        flags = []
        if x["depth"] and not y["depth"] and not certified: flags.append("no search")
        if x["depth"]>y["depth"] and not certified and y["stop"]!="book": flags.append("depth")
        one,two = prior["safety"],result["safety"]
        if one and two:
            actor = q["position"]["current_turn"]
            if one["safe"] and not two["safe"]: flags.append("unsafe")
            if one["winner"]==actor and two["winner"]!=actor: flags.append("win")
            if one["hp"]<two["hp"]: changes["less_damage"] += 1
            if one["hp"]>two["hp"]: changes["more_damage"] += 1
        if flags: alerts[k] = flags
        if x==y:
            changes["identical"] += 1
            if one and two and prior["board"]!=result["board"]: changes["reaction_only"] += 1
        if first_action: changes["move"] += 1
        if x["value"]!=y["value"]: changes["score"] += 1
        if prior["board"]!=result["board"]: changes["board"] += 1
        if x["depth"]!=y["depth"]: changes["depth"] += 1
        if x["verification"]!=y["verification"]: changes["proof"] += 1
        if prior!=result or first_action or flags:
            cases[k] = dict(position=q["id"],budget=q["work"],prior=prior,trial=result,move=first_action)
    return dict(changes=changes,alerts=alerts,differences=cases)


def study(godot,book,table,reference,build,out):
    out.mkdir(exist_ok=True,parents=True)
    version = verify(book,table,reference,build)
    sets = load()
    jobs,a,b,counts = {},{},{},{}
    for group,questions in sets.items():
        results = [calculate(exe,questions,out,group) for exe in (reference/"both/checks",build/"engine/checks")]
        before,after = results
        compare(read(BEFORE)["results"]["both"][group]["results"],sha(before))
        for i,(q,x,y) in enumerate(zip(questions,before,after)):
            k = group+"/"+str(i)
            jobs[k],a[k],b[k] = q,x,y
        counts[group] = dict(n=len(questions),prior=performance(before),trial=performance(after),
                             original=sha(before),current=sha(after))
        print(group,counts[group],flush=True)
    evidence = proofs(godot,out,table,jobs,b)
    print("Public replay",evidence["lines"],flush=True)
    with TemporaryDirectory(dir=out) as tmp:
        risk_a,old,children_a = first(godot,Path(tmp),starts(jobs,a))
    risk_b,new,children_b = safety(godot,out,starts(jobs,b))
    record = {}
    for group in sets:
        subset = {k:q for k,q in jobs.items() if k.startswith(group+"/")}
        result = diff(subset,a,b,(risk_a,children_a),(risk_b,children_b))
        print(group,result["changes"],result["alerts"],flush=True)
        record[group] = result
    save(out/ARCHIVE.name,dict(header=version,method=digest(Path(__file__)),counts=counts,
              replay=evidence,original=old,current=new,review=record))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","table","reference","build","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    study(*(getattr(args,k).resolve() for k in keys))

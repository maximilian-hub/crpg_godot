"""Use the king-distance preference in an ordinary search, and verify it at the handoff."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import dupre_four as four
from build_dupre_engine import build, checked, files
from build_dupre_entry import ROOT, layout as previous
from build_dupre_horizon import replace
from check_dupre_ending_trial import batches, inputs
from check_dupre_entry_limits import cut
from check_dupre_entry_search import (ARCHIVE as CONTACTS, RULES, confirm, entry, inspect as contact,
                                      validate)
from check_dupre_four import ARCHIVE as SAMPLE, assess, changes, summary
from check_dupre_native import compare
from check_dupre_root_order import primary
from check_dupre_ties import ARCHIVE as TIES, central
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import advance, name
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"center.json"
CODE = ROOT/"center.inc"
ARCHIVE = ROOT/"center-checked.json"


def include(src):
    path = src/"search.cpp"
    text = path.read_text()
    signature = "    void compare_escape("
    text = replace(text,signature,CODE.read_text()+"\n"+signature)
    key = "        for (const Ranked &r : ordered) {\n            poll();"
    path.write_text(replace(text,key,"        if (!ply && left>=7) prefer_center(ordered);\n"+key))


def prepare(parent,dest):
    shutil.copytree(parent,dest,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    include(dest)
    return sha(files(dest))


def layout(book,trial,entry_build,out,*,create=False):
    parent = previous(book,trial,entry_build)
    compare(parent,read(RULES)["version"])
    compare(digest(SAMPLE),read(TIES)["study"])
    src = out/"src"
    if create:
        out.mkdir(exist_ok=True)
        if not src.exists(): prepare(entry_build/"src",src)
        for variant in ("engine","guard"):
            if not (out/variant).exists(): build(out/variant,src,sanitize=variant=="guard")
    with TemporaryDirectory() as tmp:
        desired = prepare(entry_build/"src",Path(tmp)/"src")
    compare(desired,sha(files(src)))
    drivers = {}
    for variant in ("engine","guard"):
        info = checked(out/variant,src)
        compare(desired,info["source"])
        drivers[variant] = info["drivers"]["checks"]
    record = dict(parent=sha(parent),source=desired,method=digest(CODE),trial=digest(TIES),
                plan=digest(PLAN),script=digest(Path(__file__)),drivers=drivers)
    if create and not (out/"trial.json").exists(): save(out/"trial.json",record)
    compare(record,read(out/"trial.json"))
    return record


def preferred(p,old,new):
    compare(old["tables"][:6],new["tables"][:6])
    compare(old["iterations"][:6],new["iterations"][:6])
    if old["depth"]<7:
        compare(old,new)
        return
    compare([old["depth"],old["value"],old["stop"]],[new["depth"],new["value"],new["stop"]])
    king, = [m for m in p["pieces"] if m["type"]=="classic_king" and m["color"]==p["current_turn"]]
    def priority(row):
        m = row["action"]
        return central(m["target"] if m["piece_id"]==king["id"] else king["coordinate"])
    order = sorted(old["tables"][6],key=priority)
    compare([primary(v["action"]) for v in order],[primary(v["action"]) for v in new["tables"][6]])


def eligible(meta,v):
    # Outcome uncertainty and search correctness are independent.
    top = max(v["leaders"],key=lambda r:r["features"]["center"])
    compare(top["result"]=="kept",top["move"] in meta["good"])
    return top


def boundaries(cases,rows,engine,guard):
    jobs = []
    for p,row in zip(cases.values(),rows):
        if row["depth"]<7: continue
        q = request("interrupted",p,7)
        n = row["iterations"][5]["resolutions"]
        end = row["resolutions"]
        for work in (n-1,n,n+(end-n)//2,end-1,end):
            jobs.append(dict(q,work=work))
    a,b = [batches(d/"checks",jobs) for d in (engine,guard)]
    compare(a,b)
    status = Counter()
    for q,r in zip(jobs,a):
        require(r["resolutions"]<=q["work"],"Limit overrun")
        if r["value"] is None: require("ending_distance" not in r,"Unscored ending")
        else: compare(r.get("ending_distance"),r["iterations"][-1].get("ending_distance"))
        validate(q["position"],r,7)
        status[r["status"]] += 1
    return dict(tests=len(jobs),inputs=sha(jobs),outputs=sha(a),status=status)


def compare_players(godot,cells,controls,boards,entry_build,center,out):
    contacts = entry.cases()
    exact = read(controls/"reference.json")
    compare(sha(exact["answers"]),read(RULES)["reference"]["answers"])
    known = read(CONTACTS)["cases"]
    sample = read(SAMPLE)["cases"]
    expected = read(TIES)["arms"]["trial"]["cases"]
    prior = {k:r["players"]["previous"] for k,r in sample.items()}
    baseline = {k:r["players"]["trial"] for k,r in sample.items()}
    both = dict(contacts,**{k:m["position"] for k,m in boards.items()})
    jobs = [request(k,p,7) for k,p in both.items()]
    a,b = [run(d/"engine",jobs) for d in (entry_build,center)]
    lines,detail,trees,short,results,other,contacts_checked = {},{},{},{},{},{},{}
    for q,r,v in zip(jobs,a,b):
        k,p = q["id"],q["position"]
        preferred(p,r,v)
        if k in contacts:
            old = known[k]["players"]["trial"]
            model = contact(p,"trial",v,exact["answers"][k])
            compare([old["move"],old["value"]],[name(r["line"][0]),r["value"]])
            compare(old["value"],model["value"])
            contacts_checked[k] = {key:model[key] for key in ("status","move","value","distance","work")}
        else:
            meta = boards[k]
            compare(baseline[k],assess(meta,r,7))
            results[k] = assess(meta,v,7)
            wanted = eligible(meta,expected[k])
            compare([wanted["move"],wanted["result"]],[results[k]["move"],results[k]["status"]])
        if v["verification"]!="none": trees[k] = p,v
        if v["verification"]=="reply_win": short[k] = p,v
        for it in v["iterations"]:
            h = sha([p,it["line"]])
            lines[h] = dict(id=h,position=p,moves=it["line"],cost=50)
            detail.setdefault(h,[]).append((p,it))
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        claims = prove(godot,folder/"claims",trees)
        proof = certificates(godot,folder,short,{})
        played = advance(godot,folder,list(lines.values()))
        hits = sum(confirm(cells,p,it,r,True) for r in played for p,it in detail[r["id"]])
    # Insist on exact seventh-depth scores for every ambiguous top set
    # in the original contacts. Extra work here is outside play.
    for k,old in known.items():
        model = contacts_checked[k]
        if model["move"]!=old["players"]["trial"]["move"]: other[k] = model
    subset = [dict(q,exact=True) for q in jobs if q["id"] in other]
    index = dict(zip(both,b))
    bounds = 0
    if subset:
        for q,w in zip(subset,run(center/"engine",subset)):
            bounds += compare_bounds(index[q["id"]],w)
    check = dict(input=sha(jobs),decisions=sha(b),lines=len(played),commands=sum(r["work"] for r in played),
                 hits=hits,replay=sha(played),strategies=sha(claims),proof=proof,
                 contacts=dict(n=len(contacts),different=other,bounds=bounds,
                    totals=Counter(c["status"] for c in contacts_checked.values()),
                    work=sum(c["work"] for c in contacts_checked.values()),cases=sha(contacts_checked)))
    data = dict(checks=check,cases=results,summary=summary(boards,results),
                ordinary=changes(prior,results),lookup=changes(baseline,results))
    print(data["summary"],data["ordinary"],len(other),flush=True)
    data["limits"] = boundaries(both,b,center/"engine",center/"guard")
    return data


def regress(baseline,direct,entry_build,center):
    jobs = list(inputs(read(baseline/"boards.json"),direct))
    compare(587,len(jobs))
    a,b = [batches(d/"engine/checks",jobs) for d in (entry_build,center)]
    changes = {}
    for i,(q,x,y) in enumerate(zip(jobs,a,b)):
        if x==y: continue
        require(len(q["position"]["pieces"])==4 and "opening" not in q,"Unexpected change")
        preferred(q["position"],x,y)
        changes[str(i)] = dict(label=q["id"],moves=[name(v["line"][0]) for v in (x,y)],
                                work=[v["resolutions"] for v in (x,y)])
    return dict(n=len(jobs),inputs=sha(jobs),before=sha(a),after=sha(b),changes=changes)


def check(godot,book,source,proof,trial,entry_build,panel,controls,baseline,direct,center,out):
    version = layout(book,trial,entry_build,center,create=True)
    data = four.build(godot,book,source,proof,panel)
    compare(read(SAMPLE)["sample"],data["sample"])
    out.mkdir(exist_ok=True)
    report = compare_players(godot,four.table(source/"classic.bin"),controls,data["boards"],entry_build,center,out)
    report.update(version=version,clock=cut(out,center),regression=regress(baseline,direct,entry_build,center))
    save(out/ARCHIVE.name,report)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","proof","trial","entry_build","panel","controls","baseline","direct","center","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

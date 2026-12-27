"""Recheck an opening rook at the completed horizon on both historical schedules."""
import argparse
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

from build_dupre_book import players
from build_dupre_engine import checked
from check_dupre_advanced import calculate,describe,key,performance,starts
import check_dupre_advanced_development as packed
from check_dupre_advanced_targets import engine
from check_dupre_advanced_ties import full
from check_dupre_native import compare
import dupre_after_rook as rule
from dupre_advanced_replay import proofs,safety
from dupre_supplement import digest,read,require,save,sha
from review_dupre_alternatives import challenge,original


def inputs(book,prior,combined):
    if combined:
        links,jobs = packed.requests()
        a = read(packed.ARCHIVE)["arms"]["prior"]
        compare(a["version"]["source"],checked(prior/"engine",prior/"src")["source"])
        exe = prior/"engine/checks"
        compare([a["cases"],a["version"]["binary"]],[sha(jobs),digest(exe)])
        return links,jobs,exe,a["results"],digest(packed.ARCHIVE)
    record = read(packed.ORIGINAL)
    pack = read(packed.PACK)
    data = json.loads(zlib.decompress(base64.b64decode(pack["zlib"],validate=True)))
    links,jobs = data["links"],data["jobs"]
    base = read(prior/"prior.json")
    exe = players(book)[0]/"checks"
    compare([pack["source"],record["control"],record["inputs"],record["links"],digest(exe)],
            [digest(packed.ORIGINAL),digest(prior/"prior.json"),sha(jobs),sha(links),base["binary"]])
    compare([base["links"],base["inputs"]],[links,sha(jobs)])
    return links,jobs,exe,base["answer"],digest(packed.ORIGINAL)


def interrupts(exe,out,jobs,before,results):
    tasks = {}
    for k,r in results.items():
        if not r.get("variation",{}).get("changed"): continue
        for offset in (0,-1):
            tasks[k,offset] = dict(jobs[k],work=r["resolutions"]+offset)
    rows = calculate(exe,list(tasks.values()),out,"work")
    for (k,offset),row in zip(tasks,rows):
        if offset==0:
            compare(results[k],row)
        else:
            rule.same(jobs[k],before[k],row)
            compare(["work","last_completed",before[k]["line"],results[k]["resolutions"]-1],
                    [row["stop"],row["status"],row["line"],row["resolutions"]])
    return dict(cuts=len(tasks),answers=sha(rows),tasks=sha(list(tasks.values())))


def study(godot,book,table,trial,prior,out,*,combined):
    out.mkdir(exist_ok=True)
    version = engine(book,table,trial) if combined else rule.setup(godot,book,trial)
    if combined: require("development" in version["components"],"Missing development rule")
    links,jobs,control,expected,reference = inputs(book,prior,combined)
    compare([802,692],[len(links),len(jobs)])
    exe = trial/"engine/checks"
    results = dict(zip(jobs,calculate(exe,list(jobs.values()),out,"work")))
    # Only the additional work can differ. Re-run those controls and
    # authenticate every field of all 692 original answers together.
    extra = {k:jobs[k] for k,r in results.items() if "variation" in r}
    before = dict(results)
    before.update(zip(extra,calculate(control,list(extra.values()),out,"work")))
    compare(expected,sha(before))
    for k,q in jobs.items(): rule.same(q,before[k],results[k])
    changed = [k for k in extra if results[k]["variation"]["changed"]]
    eligible = [k for k,q in jobs.items() if rule.eligible(q,before[k])]
    require(set(changed)<=set(extra)<=set(eligible),"Out of scope review")
    print("Candidates",len(eligible),"checked",len(extra),"changed",len(changed),flush=True)
    pairs = {k:(jobs[k],jobs[k]) for k in changed}
    exact = full(exe,out,pairs,{k:(before[k],results[k]) for k in changed})
    bounds = interrupts(exe,out,jobs,before,results)
    queries,answers = {},{}
    for arm,choices in (("prior",before),(rule.LABEL,results)):
        for k,q in extra.items():
            tag = arm+"/"+k
            queries[tag],answers[tag] = q,choices[k]
    replay = proofs(godot,out,table,queries,answers,control=not combined)
    if combined:
        risk,stats,positions = safety(godot,out,starts(queries,answers))
    else:
        from dupre_match_safety import first
        with TemporaryDirectory(dir=out) as tmp:
            risk,stats,positions = first(godot,Path(tmp),starts(queries,answers))
    changes,children = {},{}
    for k in changed:
        q = jobs[k]
        views = {}
        for arm in ("prior",rule.LABEL):
            r = answers[arm+"/"+k]
            item = describe(q,r,risk,positions)
            item["risks"] = item.pop("safety")
            views[arm] = item
            children[item["board"]] = positions[key(q,r)]
        test = views[rule.LABEL]["risks"]
        require(test["safe"] and test["hp"]>=0,"Opening king danger")
        changes[k] = dict(players=views,actor=q["position"]["current_turn"],
                          samples=[s for s,v in links.items() if v==k])
    play = challenge(godot,players(book)[0],out,changes,children,original,rule.LABEL)
    report = dict(version=version,prior=reference,plan=digest(rule.PLAN),quick=False,
                  inputs=sha(jobs),links=sha(links),control=expected,results=sha(results),
                  method=digest(Path(__file__)),order=digest(Path(rule.__file__)),
                  eligible=eligible,touched=list(extra),changes=changes,exact=exact,interruptions=bounds,
                  original=performance(list(before.values())),after=performance(list(results.values())),
                  replay=replay,safety=stats,opposition=play)
    save(out/(rule.COMBINED if combined else rule.ARCHIVE).name,report)
    print(play["summary"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("godot","book","table","trial","prior","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    parser.add_argument("--combined",action="store_true")
    args = parser.parse_args()
    study(**{k:v.resolve() if isinstance(v,Path) else v for k,v in vars(args).items()})

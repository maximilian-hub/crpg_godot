"""Replay every request eligible for remembered move order in the original game pairs."""
import argparse
from collections import defaultdict
from pathlib import Path

from build_dupre_book import players
from build_dupre_loops import ROOT, layout
from check_dupre_combined_clock import match
from check_dupre_loop_limits import ARCHIVE as LIMITS
from check_dupre_native import compare
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import replay
from dupre_lab_play import replay as certificates
from dupre_loops import SCRIPT, compare_decisions, counts, history, signature
from dupre_match_safety import first
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from play_dupre_pairs import PACE, restore, series

ARCHIVE = ROOT/"decisions.json"


def available(jobs,source,limit):
    for k,job in jobs.items():
        _,turns = restore(source,k,job)
        for i,row,q,probe in history(turns,limit,live=False):
            if q==probe: continue
            yield k,i+1,row,q,probe


def run_panel(book,trial,source,jobs,limit):
    base = players(book)[0]
    rows,lines,starts,trees,short = {},{},{},{},{}
    requests,answers,links,skipped = [],[],defaultdict(list),[]
    for k,n,row,q,probe in available(jobs,source,limit):
        lab = k+"/"+str(n)
        if row["actual"]!="worker":
            skipped.append(dict(id=lab,reason=row["reason"]))
            continue
        key = probe["id"]
        links[key].append(lab)
        if key in rows: continue
        p = row["public"]
        a, = run(base,[q])
        b, = run(trial/"engine",[probe])
        match(p,row,limit,a,short)
        summary = compare_decisions(probe,a,b,lines)
        for i,r in enumerate((a,b)):
            if r["verification"]!="none": trees[key+"/"+str(i)] = p,r
            if r["verification"]=="reply_win": short[sha([p,r["proof"]])] = p,r
        if summary["prior"]["board"]!=summary["experiment"]["board"]:
            for arm,r in zip(summary,(a,b)):
                h = summary[arm]["board"]
                starts[h] = dict(id=h,position=p,moves=[r["line"][0]],cost=50)
        rows[key] = dict(actor=p["current_turn"],position=signature(p),visits=len(probe["tried"]),
                         samples=links[key],players=summary)
        requests.append(sha([q,probe]))
        answers.append(sha([a,b]))
    for key,samples in links.items(): compare(samples,rows[key]["samples"])
    facts = dict(inputs=sha(requests),answers=sha(answers),skipped=skipped)
    return facts,rows,lines,starts,trees,short


def representatives(cases):
    # Global-turn changes are kept in the source searches. Count one
    # instance of the same board and two routes for renewed defense.
    picked = {}
    for k,v in cases.items():
        a,b = v["players"].values()
        if a["board"]==b["board"]: continue
        tag = sha([v["position"],a["move"],b["move"]])
        if tag not in picked:
            picked[tag] = dict(v,request=k,samples=[])
        picked[tag]["samples"].extend(v["samples"])
    return picked


def review(godot,book,direct,trial,source,out):
    info = layout(book,trial)
    compare(info,read(LIMITS)["version"])
    seal,jobs = series(book,direct,source)
    marks,cases,lines,starts,trees,short = run_panel(book,trial,source,jobs,TARGETS[PACE])
    out.mkdir()
    require(starts,"No departures. Investigate repeated search values.")
    facts,coverage,settled = first(godot,out,starts)
    for item in cases.values():
        a,b = item["players"].values()
        if a["board"]==b["board"]: continue
        for entry in (a,b): entry["risks"] = facts[entry["board"]]
    changes = representatives(cases)
    selected = {v["board"]:settled[v["board"]] for item in changes.values() for v in item["players"].values()}
    save(out/"positions.json",selected)
    (out/"replay").mkdir()
    verified = prove(godot,out/"verified",trees)
    fast = certificates(godot,out,short,{})
    tested = replay(godot,out/"replay",lines)
    split = {k:counts([v for v in cases.values() for label in v["samples"] if label.split("/")[0]==k]) for k in jobs}
    return dict(player=info,script=digest(Path(__file__)),history=digest(SCRIPT),limits=digest(LIMITS),
                series=sha(seal),cases=cases,summary=counts(cases.values()),games=split,changed=changes,
                safety=coverage,trees=sha(verified),short=fast,replay=tested,positions=sha(selected),**marks)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","book","direct","trial","source","out")
    for k in paths: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = review(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,result)
    print(result["summary"],"unique comparisons",len(result["changed"]))

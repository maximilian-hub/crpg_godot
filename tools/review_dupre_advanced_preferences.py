"""Test the choices that actually changed after a post-search tie check."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from check_dupre_advanced import ARCHIVE as SEARCH, key, starts
from check_dupre_advanced_ties import full
from check_dupre_native import compare
from dupre_advanced_arena import batch
from dupre_advanced_live import clean
from dupre_advanced_replay import safety
from dupre_advanced_ties import normal
from dupre_grants import name
from dupre_native_coverage import request
from dupre_supplement import digest,read,require,save,sha
from review_dupre_alternatives import challenge,original,review

SERIES = ("roster","returns","games","mirrors","regular")


def confirmed(t):
    """Only accept a completed change under the corresponding search rule."""
    f = t["forecast"]
    # search.cpp vary() allows early rook development one ply earlier
    # than a second visit. The duel review separately replays eligibility.
    repeat = bool(t["details"]["tried"])
    require(t["actual"]=="worker" and not t["reason"] and f["depth"]>=(7 if repeat else 6) and
            f["depth"]==f["attempted"] and f["stop"] in ("","target") and
            f["verification"]=="none" and f["status"]=="completed" and
            f["variation"]["changed"] and not f["variation"]["limited"] and
            f["variation"]["probes"]>0 and f["iterations"][-1]["line"][0]!=f["line"][0],
            "Incomplete tie on "+t["id"])
    return "repetition" if repeat else "development"


def observations(source,series):
    """Read all outcomes, including losses and unfinished games. Collapse only identical questions."""
    marks,seen,jobs,answers,played = {},{},{},{},{}
    for arm in series:
        base = source/("play-"+arm)
        log = read(base/"complete.json")
        marks[arm] = sha(log)
        for label,stamp in log["marks"].items():
            receipt,entries = batch(base,label,read(base/label/"in.json"))
            compare(stamp,receipt)
            for entry in entries:
                for t in entry["turns"]:
                    if t["engine"]!="advanced": continue
                    f = t["forecast"]
                    if not f.get("variation",{}).get("changed"): continue
                    reason = confirmed(t)
                    prior = normal(f)
                    p = t["public"]
                    k = sha([p,f["depth"],prior["line"][0],f["line"][0]])
                    compare(f["value"],f["iterations"][-1]["score"])
                    compare(name(f["line"][0]),name(t["selected"]))
                    # The native diagnostic driver serializes an exact score
                    # as a double even when the live record contains an int.
                    f = dict(f,value=float(f["value"]))
                    prior = dict(prior,value=f["value"])
                    q = request(k,p,depth=f["depth"])
                    compare([q,q],jobs.setdefault(k,[q,q]))
                    before,after = answers.setdefault(k,(prior,f))
                    for a,b in ((prior,before),(f,after)):
                        compare([a["value"],a["line"][0]],[b["value"],b["line"][0]])
                    tag = arm+"/"+label+"/"+t["id"]
                    require(tag not in seen,"Duplicate submission")
                    seen[tag] = dict(pair=k,pace=t["details"]["pace"],move=name(t["selected"]),
                            reason=reason,
                            work=f["variation"]["work"],action=sha(t["played"]))
                    played[tag] = clean(t["settled"])
    return marks,seen,jobs,answers,played


def review_changes(godot,book,build,source,out,series):
    require(series and len(set(series))==len(series),"Select each series only once")
    exe = build/"engine/checks"
    version = read(SEARCH)["header"]
    compare([version["binary"],version["algorithm"]],[digest(exe),read(build/"expected.json")["source"]])
    out.mkdir(exist_ok=True)
    inputs,seen,jobs,answers,played = observations(source,series)
    report = dict(inputs=inputs,changes=seen,version=version,script=digest(Path(__file__)),
                  kinds=dict(Counter(v["reason"] for v in seen.values())))
    print(len(seen),"submissions",len(jobs),"different pairs",flush=True)
    if jobs:
        # Each root option receives a new independent score, with no opening,
        # history, shared root window, soft target or deadline.
        exact = full(exe,out,jobs,answers)
        labels = (review.CONTROL,"selected")
        questions,results = {},{}
        for k,(q,_) in jobs.items():
            for label,r in zip(labels,answers[k]):
                questions[label+"/"+k] = q
                results[label+"/"+k] = r
        facts,trace,positions = safety(godot,out,starts(questions,results))
        nodes,changes = {},{}
        for k,(q,_) in jobs.items():
            views = {}
            for label,r in zip(labels,answers[k]):
                h = key(q,r)
                p = positions[h]
                code = sha(p)
                compare(p,nodes.setdefault(code,p))
                views[label] = dict(board=code,move=name(r["line"][0]),risks=facts[h])
            links = [tag for tag,row in seen.items() if row["pair"]==k]
            for tag in links:
                # In a duel the other controller can choose a different reply.
                seen[tag]["as_played"] = clean(nodes[views["selected"]["board"]])==played[tag]
            changes[k] = dict(actor=q["position"]["current_turn"],players=views,samples=links)
        engine,_,ref = players(book)
        study = challenge(godot,engine,out,changes,nodes,original,"selected")
        report.update(exact=exact,safety=trace,referee=ref["source"],pairs=changes,opposition=study)
        print(study["summary"],flush=True)
    save(out/"preferences-checked.json",report)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","build","source","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--series",nargs="+",choices=SERIES,required=True)
    opts = vars(cli.parse_args())
    review_changes(**{k:(p.resolve() if isinstance(p,Path) else p) for k,p in opts.items()})

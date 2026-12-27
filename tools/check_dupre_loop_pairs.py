"""Count loops, real departures, direct exposure and conversions in the visit trial."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_loops import ROOT, MEMORY
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as BASE, FIELDS, aggregate
from dupre_loops import SCRIPT, assess, history
from dupre_pace import TARGETS
from dupre_pair_trial import load
from dupre_supplement import digest, read, require, save, sha
from dupre_trial_records import TOOL, checked, divergence, summary
from play_dupre_loop_pairs import player
from play_dupre_pairs import PACE, restore, series

ARCHIVE = ROOT/"games-checked.json"


def reconstruct(turns):
    return {t["id"]:q for _,t,_,q in history(turns,TARGETS[PACE],live=True)}


def ordering(q,r):
    if "tried" in q: assess(q,r,{},verify_order=True)


def compare_game(job,initial,trial,old,new):
    before = [i+1 for i,_,a,b in history(initial,TARGETS[PACE],live=False) if a!=b]
    after = [i+1 for i,_,a,b in history(trial,TARGETS[PACE],live=True) if a!=b]
    change = divergence(initial,trial)
    n = change["turn"] if change else len(trial)
    compare([i for i in before if i<=n],[i for i in after if i<=n])
    compare(old["signal"]==new["signal"],change is None)
    compare([old["advice"],old["seeds"]],[new["advice"],new["seeds"]])
    if change:
        at = trial[n-1]["details"]["tried"]
        reason = "visits" if at else "unexplained"
        if any(change[k]["stop"]=="clock" or change[k]["actual"]!="worker" for k in ("prior","trial")):
            reason = "clock_or_fallback_with_visits" if at else "clock_or_fallback"
        require(reason!="unexplained","Diverged without intervention or timing difference "+job["id"])
        change.update(cause=reason,visits=len(at))
    effects = {}
    for key,values in (("winner",[old["winner"],new["winner"]]),("length",[len(initial),len(trial)]),
                       ("strict",[old["repeated"],new["repeated"]]),("placement",[old["placement"],new["placement"]])):
        effects[key] = values
    return dict(before=len(before),after=len(after),first_visit=after[0] if after else None,
                affected=after,difference=change,**effects)


def evaluate(godot,book,direct,trial,source,played,out):
    version = player(book,trial)
    control,jobs = series(book,direct,source)
    prior = read(BASE)
    compare(prior["series"],control)
    seal,again = load(book,direct,trial,source,played,[MEMORY],version)
    compare(jobs,again)
    header = dict(source=digest(BASE),series=sha(seal),grader=digest(Path(__file__)),
                  replay=digest(TOOL),history=digest(SCRIPT),version=version)
    matches,marks,raw = checked(godot,trial/"engine",out,played,header,seal,jobs,
                                build=reconstruct,inspect_search=ordering)
    differences = {}
    for k,t in jobs.items():
        _,initial = restore(source,k,t)
        _,new = restore(played,k,t)
        differences[k] = compare_game(t,initial,new,prior["matches"][k],matches[k])
    totals = dict(before=summary(prior["matches"]),after=summary(matches),
                  affected=[sum(g[k] for g in differences.values()) for k in ("before","after")],
                  changed=dict(Counter(g["difference"]["cause"] if g["difference"] else "same"
                                       for g in differences.values())))
    result = dict(header=header,series=seal,fields=FIELDS,matches=matches,evidence=marks,comparisons=differences,
                  totals=totals,summary=aggregate(matches,raw))
    save(out/ARCHIVE.name,result)
    return totals


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","trial","source","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(evaluate(*(getattr(args,k).resolve() for k in keys)))

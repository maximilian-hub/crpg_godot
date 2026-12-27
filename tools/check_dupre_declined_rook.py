"""Check all 692 decisions with the sole difference of a rejected opening."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
import check_dupre_after_rook as first
from check_dupre_advanced import calculate,describe,key,performance,starts
from check_dupre_advanced_ties import full
from check_dupre_advanced_targets import engine
from check_dupre_native import compare
from dupre_advanced_replay import proofs,safety
import dupre_after_rook as early
import dupre_declined_rook as rule
from dupre_match_safety import first as immediate
from dupre_supplement import digest,read,require,save,sha
from review_dupre_alternatives import challenge,original


def interrupts(exe,out,jobs,before,answers):
    tasks = {(k,n):dict(jobs[k],work=r["resolutions"]+n) for k,r in answers.items()
             if r["variation"]["changed"] for n in (-1,0)}
    rows = calculate(exe,list(tasks.values()),out,"work")
    for (k,n),row in zip(tasks,rows):
        if not n: compare(answers[k],row)
        else:
            rule.same(jobs[k],before[k],row)
            compare(["work","last_completed",before[k]["line"],answers[k]["resolutions"]-1],
                    [row["stop"],row["status"],row["line"],row["resolutions"]])
    return dict(cuts=len(rows),tasks=sha(list(tasks.values())),answers=sha(rows))


def inspect(godot,book,table,trial,prior,out,*,combined):
    out.mkdir(exist_ok=True)
    version = engine(book,table,trial) if combined else rule.setup(godot,book,trial)
    if combined: require("declined" in version["components"],"Missing book exception")
    source = early.COMBINED if combined else early.ARCHIVE
    parent = read(source)
    links,jobs,control,_,_ = first.inputs(book,prior,combined)
    compare([sha(links),sha(jobs),802,692],[parent["links"],parent["inputs"],len(links),len(jobs)])
    exe = trial/"engine/checks"
    rows = dict(zip(jobs,calculate(exe,list(jobs.values()),out,"work")))
    # No earlier development rule could run on a proposal. Restore these
    # few controls, then verify the complete prior output, including every
    # other variation and every field of each matched book answer.
    extra = {k:jobs[k] for k,r in rows.items() if "opening" in jobs[k] and "variation" in r}
    before = dict(rows)
    before.update(zip(extra,calculate(control,list(extra.values()),out,"work")))
    compare(parent["results"],sha(before))
    eligible = [k for k,q in jobs.items() if rule.eligible(q,before[k])]
    require(extra and set(extra)<=set(eligible),"Unexpected declined book decisions")
    for k,q in extra.items(): rule.same(q,before[k],rows[k])
    changed = [k for k in extra if rows[k]["variation"]["changed"]]
    print("Eligible",len(eligible),"reviewed",len(extra),"changed",len(changed),flush=True)
    exact = full(exe,out,{k:(jobs[k],jobs[k]) for k in changed},{k:(before[k],rows[k]) for k in changed})
    cuts = interrupts(exe,out,extra,before,{k:rows[k] for k in extra})
    players_by_key = {"prior":before,rule.LABEL:rows}
    pairs = {arm+"/"+k:(q,answers[k]) for k,q in extra.items() for arm,answers in players_by_key.items()}
    queries,replies = ({k:item[i] for k,item in pairs.items()} for i in (0,1))
    replay = proofs(godot,out,table,queries,replies,control=not combined)
    with TemporaryDirectory(dir=out) as tmp:
        risks,stats,boards = (safety if combined else immediate)(godot,Path(tmp),starts(queries,replies))
    changes,children = {},{}
    for k in changed:
        q = jobs[k]
        views = {}
        for arm,r in players_by_key.items():
            item = describe(q,r[k],risks,boards)
            item["risks"] = item.pop("safety")
            views[arm] = item
            children[item["board"]] = boards[key(q,r[k])]
        risk = views[rule.LABEL]["risks"]
        require(risk["safe"] and risk["hp"]>=0,"Unsafe move after book decline")
        changes[k] = dict(players=views,actor=q["position"]["current_turn"],proposal=q["opening"]["action"],
                          samples=[s for s,v in links.items() if v==k])
    defense = challenge(godot,players(book)[0],out,changes,children,original,rule.LABEL)
    result = dict(version=version,quick=False,prior=digest(source),plan=digest(rule.PLAN),patch=digest(rule.PATCH),
                  method=digest(Path(__file__)),order=digest(Path(rule.__file__)),inputs=sha(jobs),links=sha(links),
                  control=sha(before),results=sha(rows),eligible=eligible,touched=list(extra),changes=changes,
                  exact=exact,interruptions=cuts,replay=replay,safety=stats,opposition=defense,
                  proposals=sum("opening" in q for q in jobs.values()),
                  original=performance(list(before.values())),after=performance(list(rows.values())))
    save(out/(rule.COMBINED if combined else rule.ARCHIVE).name,result)
    print(defense["summary"],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    args = ("godot","book","table","trial","prior","out")
    for k in args: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--combined",action="store_true")
    opts = parser.parse_args()
    inspect(*(getattr(opts,k).resolve() for k in args),combined=opts.combined)

"""Match each rescue policy score and controller decision to the legal game."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_variant import RAISE, CONTROLLER, layout
from check_dupre_native import compare
from check_dupre_raise import (REPORT, examples, judgments, notation, options, choices, pending,
                               defense, pick, trace)
from dupre_book_play import args_of,arguments
from dupre_pair_trial import MODULE as STAGING, stage
from dupre_rescue import MODULE, PRIORITY, controls, line_source, randomized, reactions
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = RAISE/"rescue-checked.json"


def policy(trees):
    counts = Counter()
    choices(trees)
    for (k,path),node in pending(trees).items():
        report = node["rescue"]
        test = report["updated"]
        scores = test["scores"]
        compare(len(options(node)),len(scores))
        compare(test["best"],options(node)[scores.index(max(scores))])
        compare(test["best"],node["live"],k+" actual answer")
        for old,new in zip(report["scores"],scores):
            require(new-old in (0,PRIORITY),"Unknown score adjustment")
            counts["priority"] += int(new>old)
        counts["changed_search"] += int(node["live"]!=node["ordinary"])
        counts["changed_shield"] += int(node["live"]!=node["shield"])
        if not path:
            label = k.removesuffix("_flip")
            if label=="last_rank":
                compare([-10000000]*3,[v for v in scores if v< -100000])
                require(max(scores)<PRIORITY//2,"Doomed pawn given king credit")
            if label in ("granted","spike","two_1","two_2","king","king_rook","power","king_queen"):
                require(max(scores)>PRIORITY//2,"Missed shield "+k)
            elif label in ("unarmed","stunned","crossed","jump","tough"):
                require(max(scores)<PRIORITY//2,"False protection "+k)
    return dict(counts)


def guard(godot,folder,tasks,trees):
    results,stats = defense(godot,folder,tasks,trees)
    audit = {}
    for k,t in trees.items():
        if k.startswith("record"): continue
        preferred = pick(t,"live")[0]
        safe = [notation(q) for i,q in enumerate(options(t)) if not results[k,i]]
        losses = results[k,preferred]
        if safe: require(not losses,"Avoidable direct defeat "+k)
        audit[k] = dict(chosen=notation(options(t)[preferred]),safe=safe,defeats=losses)
        expected = k.removesuffix("_flip") in ("last_rank","crossed","jump")
        compare(expected,not safe,k+" unavoidable")
    return dict(safety=stats,summary=audit)


def test(godot,book,trial,controller,out,reference):
    tasks = examples()+controls()
    all_cases = tasks+randomized()
    trees,model = reactions(godot,out,controller,all_cases)
    tally = policy(trees)
    prior = judgments(players(book)[0]/"checks",trees)
    params = trees,"live","trial_values"
    for n in pending(trees).values():
        n["rescue"]["trial_values"] = n["rescue"]["updated"]["scores"]
    updated = judgments(trial/"engine/checks",*params)
    compare(updated,judgments(trial/"guard/checks",*params))
    compare(prior["inputs"],updated["inputs"])
    first = {t["id"]:trees[t["id"]] for t in examples()}
    # Verify unchanged rules, old scores and settled children independently
    # of the policy that now chooses among them.
    changes = []
    for (k,path),n in pending(first).items():
        updated_choice = n["live"]
        n["rescue"].pop("updated")
        n["rescue"].pop("trial_values")
        n["live"] = n["shield"]
        if n["live"]!=updated_choice: changes.append(dict(id=k,path=list(path),old=n["live"],new=updated_choice))
        n["candidate"] = updated_choice
    compare(sorted(["king_rook","king_queen","power","king_rook_flip","king_queen_flip","power_flip"]),
            sorted(t["id"] for t in changes))
    recorded = {}
    for k,t in first.items():
        if k.startswith("record"):
            recorded[k] = {v:trace(t,pick(t,v)) for v in ("ordinary","live","candidate")}
            compare(recorded[k]["live"],recorded[k]["candidate"])
    selected = {tag:n.pop("candidate") for tag,n in pending(first).items()}
    compare(reference["tree"],sha(first))
    for tag,n in pending(first).items(): n["live"] = selected[tag]
    checks = guard(godot,out,tasks,{q["id"]:trees[q["id"]] for q in tasks})
    return dict(inputs=sha(all_cases),model=model,prior=prior,updated=updated,changes=changes,
                observed=recorded,decisions=tally,**checks)


def check(godot,base,package,book,trial,out):
    info = layout("rescue",book,trial)
    ref = read(REPORT)
    compare(0,ref["reports"]["comparison"]["shield_differs"])
    compare(ref["source"],info["parent"])
    cfg = stage(godot,base,package,book,trial,out,[CONTROLLER])
    compare(cfg["maximum"]["controller"],cfg["balanced"]["controller"])
    with TemporaryDirectory(dir=out) as tmp:
        report = test(godot,book,trial,out/"balanced/ordered",Path(tmp),ref)
    data = dict(version=info,source=digest(REPORT),stage=cfg,tool=digest(Path(__file__)),module=digest(MODULE),
                staging=digest(STAGING),oracle=sha(line_source()),**report)
    save(out/ARCHIVE.name,data)
    print(data["updated"],data["safety"],data["decisions"])


if __name__=="__main__":
    cli = arguments(__doc__)
    cli.add_argument("--trial",type=Path,required=True)
    args = cli.parse_args()
    godot,base,package,book,_,out = args_of(args)
    check(godot,base,package,book,args.trial.resolve(),out)

"""Play and grade the full schedule with later tie variation."""
from collections import Counter
from pathlib import Path

from build_dupre_loops import ROOT, MEMORY
from check_dupre_late_memory import ARCHIVE as OFFLINE, setup
from check_dupre_late_opposition import ARCHIVE as OPPOSITION
from check_dupre_loop_pairs import ARCHIVE as FIRST, BASE, FIELDS, aggregate, compare_game, reconstruct
from check_dupre_native import compare
from dupre_book_play import args_of, arguments
from dupre_loops import SCRIPT, assess, frequency
from dupre_pair_trial import load, play
from dupre_supplement import digest, read, save, sha
from dupre_trial_records import TOOL, checked, summary
from play_dupre_pairs import restore, series

PLAN = ROOT/"late-games.json"
ARCHIVE = ROOT/"late-games-checked.json"


def version(godot,book,trial):
    variant = setup(godot,book,trial)
    compare(read(OFFLINE)["version"],variant)
    compare(read(OPPOSITION)["trial"],digest(OFFLINE))
    return dict(engine=variant,review=digest(OPPOSITION),plan=digest(PLAN),driver=digest(Path(__file__)))


def ordering(q,r):
    if "tried" in q:
        assess(q,r,{})
        for rows in r["tables"][6:]:
            frequencies = [frequency(q["tried"],x["action"]) for x in rows]
            compare(sorted(frequencies),frequencies)


def evaluate(godot,book,direct,trial,source,played,record,out):
    control,jobs = series(book,direct,source)
    prior,earlier = read(BASE),read(FIRST)
    compare(prior["series"],control)
    seal,again = load(book,direct,trial,source,played,[MEMORY],record)
    compare(jobs,again)
    header = dict(source=digest(BASE),early=digest(FIRST),series=sha(seal),replay=digest(TOOL),
                  history=digest(SCRIPT),version=record)
    matches,marks,raw = checked(godot,trial/"engine",out,played,header,seal,jobs,
                                build=reconstruct,inspect_search=ordering)
    differences = {}
    for k,t in jobs.items():
        _,initial = restore(source,k,t)
        _,new = restore(played,k,t)
        changes = compare_game(t,initial,new,prior["matches"][k],matches[k])
        differences[k] = dict(changes,same_as_early=earlier["matches"][k]["signal"]==matches[k]["signal"])
    totals = dict(before=summary(prior["matches"]),early=summary(earlier["matches"]),late=summary(matches),
                  affected=[sum(g[k] for g in differences.values()) for k in ("before","after")],
                  changed=Counter(g["difference"]["cause"] if g["difference"] else "same"
                                  for g in differences.values()),
                  same_as_early=sum(g["same_as_early"] for g in differences.values()))
    result = dict(header=header,series=seal,fields=FIELDS,matches=matches,evidence=marks,comparisons=differences,
                  totals=totals,summary=aggregate(matches,raw))
    save(out/ARCHIVE.name,result)
    return totals


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("trial","source"): cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--grade",type=Path,help="Grade these completed games instead of running the workers")
    args = cli.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    trial,source = args.trial.resolve(),args.source.resolve()
    record = version(godot,book,trial)
    if args.grade:
        print(evaluate(godot,book,direct,trial,source,args.grade.resolve(),record,out))
    else:
        print(sha(play(godot,base,package,book,direct,trial,source,out,[MEMORY],record)))

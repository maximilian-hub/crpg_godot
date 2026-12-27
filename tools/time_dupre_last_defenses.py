"""Apply the extended worker test to every unresolved or escaped finish."""
from pathlib import Path

from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as GAMES
from check_dupre_resistance import ARCHIVE as PRIOR
from dupre_book_play import args_of,arguments
from dupre_grants import name
from dupre_supplement import read,require
from play_dupre_pairs import restore
from time_dupre_extended_depth import ROOT,measure

PLAN = ROOT/"finishes.json"
ARCHIVE = ROOT/"last-defenses.json"
CANNON = "cannon-cannon-black"


def cases(source):
    played = read(GAMES)["series"]["games"]
    result = {}
    for k,v in read(PRIOR)["games"].items():
        for r in v["cases"]:
            if r["change"] not in ("unknown","exposed"): continue
            require(k not in result,"Two different decisions in one finish need distinct IDs")
            task, = read(source/k/"in.json")
            info,turns = restore(source,k,task)
            compare(played[k],info)
            start = r["n"]-1
            p = turns[start-1]["settled"]
            move = turns[start]["played"]
            compare(["black","white","won"],[p["current_turn"],info["last"]["result"],r["after"]])
            compare([len(turns)-start,name(move)],[r["depth"],r["played"]])
            result[k] = dict(position=p,question=r,played=move,after=turns[start]["settled"])
    compare(4,len(result))
    return result


def panel(study):
    return ({k:v["question"]["change"] for k,v in study.items()},
            {k:v["position"] for k,v in study.items()})


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("trial","source"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    source = args.source.resolve()
    print(measure(*args_of(args),args.trial.resolve(),source,panel(cases(source))[1],PLAN))

"""Play every original game affected by one isolated response or pursuit change."""
from pathlib import Path
from typing import NamedTuple

import dupre_flight as flight
import dupre_rescue as rescue
from build_dupre_variant import CONTROLLER, RESCUE, EXPERIMENTS, layout
from check_dupre_flight import ARCHIVE as SPLITS
from check_dupre_native import compare
from check_dupre_rescue import ARCHIVE as ANSWERS
from check_dupre_restarts import ARCHIVE as PURSUITS
from dupre_book_play import args_of,arguments
from dupre_pair_trial import load,play
from dupre_supplement import digest,read,sha
from play_dupre_pairs import PLAN,schedule

HERE = Path(__file__)


class Response(NamedTuple):
    king: str
    kind: str
    study: Path
    patch: Path
    script: Path
    policy: object

    def checked(self,book,trial):
        version = flight.verified(book,trial) if self.policy is flight else layout("rescue",book,trial)
        compare(read(self.study)["version"],version)
        return version


RESPONSES = {
    "rescue":Response("necromancer","raise_dead",ANSWERS,CONTROLLER,RESCUE,rescue),
    "flight":Response("slime","split",SPLITS,flight.PATCH,flight.POLICY,flight),
}
ARMS = tuple(dict.fromkeys((*EXPERIMENTS,*RESPONSES)))


def participants(arm):
    king = RESPONSES[arm].king if arm in RESPONSES else "wraith"
    selected = [k for k,a,b,_ in schedule(read(PLAN)) if king in (a,b)]
    compare(4,len(selected))
    return selected


def parameters(arm,book,direct,trial,source,out):
    patches,options = [],dict(include=participants(arm))
    if arm in RESPONSES:
        cfg = RESPONSES[arm]
        version = cfg.checked(book,trial)
        study = cfg.study
        # The observer builds a Godot res:// preload from this path.
        options["response"] = cfg.script.relative_to(Path.cwd())
        patches.append(cfg.patch)
    else:
        version = layout(arm,book,trial)
        study = PURSUITS
        compare(read(study)["versions"][arm],version)
    stamp = dict(version=version,study=digest(study),driver=digest(HERE))
    return (book,direct,trial,source,out,patches,stamp),options


def played(*args):
    params,options = parameters(*args)
    return load(*params,**options)


if __name__=="__main__":
    cli = arguments(__doc__)
    cli.add_argument("arm",choices=ARMS)
    for k in ("trial","source"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    params,options = parameters(args.arm,book,direct,args.trial.resolve(),args.source.resolve(),out)
    print(sha(play(godot,base,package,*params,**options)))

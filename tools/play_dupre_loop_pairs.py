"""Apply the same tested memory to both sides of every match in the original schedule."""
from pathlib import Path

from build_dupre_loops import MEMORY, ROOT, layout
from check_dupre_loop_memory import ARCHIVE as MEMORY_CHECK
from check_dupre_native import compare
from dupre_book_play import args_of, arguments
from dupre_pair_trial import play
from dupre_supplement import digest, read, sha

PLAN = ROOT/"games.json"


def player(book,trial):
    version = layout(book,trial)
    compare(read(MEMORY_CHECK)["version"],version)
    return dict(controller=digest(MEMORY_CHECK),protocol=digest(PLAN),
                trial=version,driver=digest(Path(__file__)))


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("trial","source"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    trial = args.trial.resolve()
    version = player(book,trial)
    print(sha(play(godot,base,package,book,direct,trial,args.source.resolve(),out,[MEMORY],version)))

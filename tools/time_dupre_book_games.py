"""Collect actual opening sequences with the book on, off and varied seeds."""
from pathlib import Path

from build_dupre_book import players
from check_dupre_native import compare
from dupre_book_play import ARCHIVE, args_of, arguments, configure, tasks
from dupre_repertoire import ROOT
from dupre_supplement import digest, read, require, sha
from time_dupre_book import identity, issue, seal

PLAN = ROOT/"mirrors.json"
CLOCK = ROOT/"mirrors-results.json"


def schedule(spec):
    for pace,ids in (("balanced",spec["mirrors"]),("maximum",spec["maximum"])):
        for i,king in enumerate(ids):
            for enabled in (False,True)[::1 if i%2==0 else -1]:
                label = pace+"-"+king+("-on" if enabled else "-off")
                yield label,pace,enabled,spec["seed"],king,king,"paired"
    for seed in spec["additional"]:
        for king in spec["maximum"]:
            yield "more-"+king+"-"+str(seed),"balanced",True,seed,king,king,"extra"
    for i,(a,b) in enumerate(spec["mixed"]):
        yield "mixed-"+a+"-"+b,"balanced",True,spec["additional"][i],a,b,"mixed"


def play(book,direct,out,*,prepare=None):
    spec = read(PLAN)
    engine,_,version = players(book)
    owners = read(ARCHIVE)
    compare(version,owners["player"])
    folder = out/"runtime"
    godot = None
    if prepare:
        godot,base,package = prepare
        out.mkdir()
        configure(godot,folder,base,package,engine)
    cfg = read(folder/"builds.json")
    compare(owners["staged"],cfg)
    info,rows = identity(folder,cfg,direct)
    games,checks = {},{}
    for label,pace,enabled,seed,a,b,group in schedule(spec):
        p = rows[a+"."+b+".start"]
        job, = tasks({label:p},cfg[pace])
        job.update(white=enabled,black=enabled,length=spec["length"],context=dict(seed=seed))
        game, = issue(godot,folder,pace,label,[job])
        count = len(game["turns"])
        require(0<count<=spec["length"] and (count==spec["length"] or game["turns"][-1]["settled"]["battle"]["over"]),
                "Incomplete opening")
        checks[label] = sha([job,game])
        games[label] = dict(group=group,pace=pace,enabled=enabled,seed=seed,white=a,black=b,
                            start=p,turns=game["turns"])
    compare(info,identity(folder,cfg,direct)[0])
    header = dict(shared=info,script=digest(Path(__file__)),study=digest(PLAN),games=checks)
    seal(out,"matches",header,bool(prepare))
    return header,games


if __name__=="__main__":
    godot,base,package,book,direct,out = args_of(arguments(__doc__).parse_args())
    header,games = play(book,direct,out,prepare=(godot,base,package))
    print("Sealed",len(games),sum(len(g["turns"]) for g in games.values()),sha(header))

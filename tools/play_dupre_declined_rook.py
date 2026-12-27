"""Replay 38 openings. Inspect development only after a verified book decline."""
from pathlib import Path

from build_dupre_book import players
from check_dupre_native import compare
from dupre_book_play import args_of, arguments
import dupre_declined_rook as study
from dupre_grants import primary
from dupre_supplement import digest, move, read, require, save, sha
import play_dupre_rook_lead as play
from play_dupre_rook_lead import grade, schedule


def declines(games):
    records = {}
    for k,g in games.items():
        for i,t in enumerate(g["turns"],1):
            book = t["details"]["book"]
            f = t["forecast"]
            if "variation" not in f or not book.get("proposed"): continue
            compare([False,False,"search_preferred_other"],[book[key] for key in ("hit","matched","reason")])
            suggestion = book["proposed"]
            old,new = f["iterations"][-1]["line"][0],t["played"]
            require(primary(suggestion) not in (primary(old),primary(new)),"Changed a book match")
            compare(primary(f["line"][0]),primary(new))
            compare(f["variation"]["changed"],primary(old)!=primary(new))
            records[k+"/"+str(i)] = dict(proposal=move(suggestion),original=move(old),selected=move(new))
    return records


def review(godot,book,direct,trial,trials,control,previous,out,sealed,games):
    stamp,records = schedule.series(book,direct,trials,control)
    earlier = read(schedule.ARCHIVE)
    compare(earlier,read(previous/schedule.ARCHIVE.name))
    compare(earlier["series"],sha(stamp))
    out.mkdir(exist_ok=True)
    book_changes = declines(games)
    require(any(v["original"]!=v["selected"] for v in book_changes.values()),"Did not change a declined turn")
    player = players(book)[0]
    prior = grade.saved_panel(godot,player,records["prior"],previous,"prior")
    compare(earlier["arms"]["prior"]["prefixes"],prior["prefixes"])
    result = play.post_search(godot,trial/"engine",out,games)
    paired = {k:grade.paired(prior["games"][k],result["games"][k]) for k in games}
    renewal = grade.renew(godot,player,dict(prior=records["prior"],bishop=games),paired,out)
    for v in paired.values(): v["ends"][study.LABEL] = v["ends"].pop("bishop")
    details = dict(inputs=sha(sealed),series=sha(games),prior=digest(schedule.ARCHIVE),fixed=digest(study.ARCHIVE),
                   verification=digest(Path(grade.__file__)),method=digest(Path(__file__)),renewal=renewal,
                   observer=digest(Path(play.__file__)),declines=book_changes,
                   prefixes=prior["prefixes"],comparison=paired,
                   results={k:v for k,v in result.items() if k!="games"},
                   games={k:dict(rows=sha(g["rows"]),moves=[v["move"] for v in g["rows"]],
                        pressure=[i for i,x in enumerate(g["rows"],1) if x["attacks"]],
                        reversing=[i for i,x in enumerate(g["rows"],1) if x["reversed"]],
                        rooks=[i for i,x in enumerate(g["rows"],1) if x["rook"]],
                        developing=[i for i,x in enumerate(g["rows"],1) if x["development"]])
                          for k,g in result["games"].items()})
    save(out/study.GAMES.name,details)
    print("Different games",sum(bool(t["first"]) for t in paired.values()),"declines",book_changes,flush=True)


if __name__=="__main__":
    cli = arguments(__doc__)
    for name in ("trial","trials","control"): cli.add_argument("--"+name,required=True,type=Path)
    for name in ("previous","review"): cli.add_argument("--"+name,type=Path)
    args = cli.parse_args()
    require(bool(args.previous)==bool(args.review),"Specify prior grade and review together")
    godot,base,package,book,direct,out = args_of(args)
    trial,trials,control = (getattr(args,n).resolve() for n in ("trial","trials","control"))
    done,games = play.series(godot,base,package,book,direct,trial,trials,control,out,play=not args.review,study=study)
    if args.review:
        review(godot,book,direct,trial,trials,control,args.previous.resolve(),args.review.resolve(),done,games)

"""Repeat the 38 opening conditions with the same worker and a late rook preference."""
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_native import compare
import check_dupre_rook_lead as leader
import check_dupre_sequences as grade
import dupre_after_rook as after
from dupre_book_play import args_of, arguments
from dupre_opening_trial import prepare, verify_player
from dupre_raise_observer import monitor, stamp
from dupre_supplement import digest, read, require, save, sha
import play_dupre_development as schedule
from time_dupre_book import identity

ARCHIVE = leader.ROOT/"leader-games.json"


def series(godot,base,package,book,direct,trial,trials,control,out,*,play,study=leader):
    version = study.setup(godot,book,trial)
    fixed = read(study.ARCHIVE)
    compare([version,False],[fixed["version"],fixed["quick"]])
    prior,jobs,entries = schedule.setup(book,direct,trials,control)
    engine = trial/"engine"
    out.mkdir(exist_ok=True)
    folder = out/study.LABEL
    if play and not folder.exists(): prepare(godot,base,package,book,engine,folder)
    cfg = verify_player(folder,engine)
    state,positions = identity(folder,cfg,direct)
    for k,j in entries.items(): compare(positions[j["white"]+"."+j["black"]+".start"],j["start"])
    for mode in cfg:
        code = monitor(folder,mode,play)
        path = folder/(mode+".gd")
        if play and not path.exists(): path.write_text(code)
        compare(code,path.read_text())
        state[mode] = sha(code.replace(str(folder),"<player>"))
    header = dict(case=sha(prior),worker=state,version=version,script=digest(Path(__file__)),
                  control=digest(control/"complete.json"),checked=digest(study.ARCHIVE),observer=stamp(),tasks=sha(jobs))
    seal = out/"schedule.json"
    if play and not seal.exists(): save(seal,header)
    compare(header,read(seal))
    games,marks = {},{}
    for k,q in jobs.items():
        marks[k],games[k] = schedule.episode(out,study.LABEL,q,entries[k],godot if play else None)
        if play: print(k,len(games[k]["turns"]),flush=True)
    data = dict(inputs=sha(header),games=marks)
    done = out/"complete.json"
    if play and not done.exists(): save(done,data)
    compare(data,read(done))
    return data,games


def post_search(godot,engine,out,records):
    """Use the original observer for normal searches. Verify both lines when a tie is checked."""
    from check_dupre_advanced import calculate
    from dupre_advanced_live import delivered
    from dupre_advanced_replay import inspect_search
    from dupre_grants import replay
    games,items,ordinary,extra = {},{},{},{}
    for label,game in records.items():
        report,turns = grade.track(game)
        games[label] = report
        for i,(r,t) in enumerate(zip(report["rows"],turns),1):
            k = label+"/"+str(i)
            p,u,target = t
            r.update(position=sha(p),after=sha(u["settled"]),submitted=sha(u["played"]),
                     mismatch=sum(v["expected"]!=v["actual"] for v in u["policy_checks"]))
            items[k] = t
            if "variation" in u["forecast"]:
                extra[k] = p,u,grade.question(u,target)
            else: ordinary[k] = t
    print("Standard",len(ordinary),"development",len(extra),flush=True)
    require(extra,"Opening comparison did not reach the new rule")
    with TemporaryDirectory(dir=out) as tmp:
        root = Path(tmp)
        threats = grade.pressure(godot,root,items)
        risks,guard = grade.risks(godot,root,items)
        for label,game in games.items():
            for i,r in enumerate(game["rows"],1):
                k = label+"/"+str(i)
                r.update(attacks=threats[k],risks=risks[k])
        verified = grade.review(godot,engine,root,ordinary)
        answers = calculate(engine/"checks",[q for p,t,q in extra.values()],out,"work")
        lines,checks = {},{}
        for (k,(p,t,q)),r in zip(extra.items(),answers):
            delivered(p,t,q,r)
            inspect_search(q,r)
            checks[k] = r["variation"]
            if checks[k]["changed"]: require(risks[k]["safe"] and risks[k]["hp"]>=0,"Unsafe development")
            for it in r["iterations"]+[dict(line=r["line"],score=r["value"])]:
                lines[sha([p,it["score"],it["line"]])] = t["public"],it,False
        folder = root/"additional"
        folder.mkdir()
        verified["additional"] = dict(checks=checks,replay=replay(godot,folder,lines),answers=sha(answers))
    metrics = {}
    for count in (4,8,16):
        block = [v for g in games.values() for v in g["rows"][:count]]
        for color in ("white","black","both"):
            metrics[str(count)+"/"+color] = grade.totals(v for v in block if color in ("both",v["color"]))
    return dict(games=games,all=grade.tally(list(games.values())),
                groups={k:grade.tally(v) for k,v in grade.groups(games)},prefixes=metrics,
                checks=verified,safety=guard,policy=sum(v["mismatch"] for g in games.values() for v in g["rows"]))


def review(godot,book,direct,trial,trials,control,previous,out,sealed,games,study=leader):
    stamp,records = schedule.series(book,direct,trials,control)
    earlier = read(schedule.ARCHIVE)
    compare(earlier,read(previous/schedule.ARCHIVE.name))
    compare(earlier["series"],sha(stamp))
    out.mkdir(exist_ok=True)
    player = players(book)[0]
    prior = grade.saved_panel(godot,player,records["prior"],previous,"prior")
    compare(earlier["arms"]["prior"]["prefixes"],prior["prefixes"])
    result = (post_search(godot,trial/"engine",out,games) if study==after else
              grade.saved_panel(godot,trial/"engine",games,out,study.LABEL))
    paired = {k:grade.paired(prior["games"][k],result["games"][k]) for k in games}
    # The shared renewal observer calls its second role "bishop". Use the
    # new games and preserve their correct identity in the stored results.
    renewal = grade.renew(godot,player,dict(prior=records["prior"],bishop=games),paired,out)
    for v in paired.values(): v["ends"][study.LABEL] = v["ends"].pop("bishop")
    details = dict(inputs=sha(sealed),series=sha(games),prior=digest(schedule.ARCHIVE),fixed=digest(study.ARCHIVE),
                   verification=digest(Path(grade.__file__)),method=digest(Path(__file__)),renewal=renewal,
                   prefixes=prior["prefixes"],comparison=paired,
                   results={k:v for k,v in result.items() if k!="games"},
                   games={k:dict(rows=sha(g["rows"]),moves=[v["move"] for v in g["rows"]],
                        pressure=[i for i,x in enumerate(g["rows"],1) if x["attacks"]],
                        reversing=[i for i,x in enumerate(g["rows"],1) if x["reversed"]],
                        rooks=[i for i,x in enumerate(g["rows"],1) if x["rook"]],
                        developing=[i for i,x in enumerate(g["rows"],1) if x["development"]])
                          for k,g in result["games"].items()})
    save(out/(after.GAMES if study==after else ARCHIVE).name,details)
    print("Different games",sum(bool(t["first"]) for t in paired.values()),flush=True)


if __name__=="__main__":
    cli = arguments(__doc__)
    cli.add_argument("--after",action="store_true",help="Confirm development after completing search")
    for name in ("trial","trials","control"): cli.add_argument("--"+name,required=True,type=Path)
    for name in ("previous","review"): cli.add_argument("--"+name,type=Path)
    args = cli.parse_args()
    require(bool(args.previous)==bool(args.review),"Specify prior grade and review together")
    godot,base,package,book,direct,out = args_of(args)
    trial,trials,control = (getattr(args,n).resolve() for n in ("trial","trials","control"))
    study = after if args.after else leader
    done,games = series(godot,base,package,book,direct,trial,trials,control,out,play=not args.review,study=study)
    if args.review:
        review(godot,book,direct,trial,trials,control,args.previous.resolve(),args.review.resolve(),done,games,study)

"""Collect and seal the opening survey through CPU commitment before grading."""
from pathlib import Path

from build_dupre_book import players
from build_dupre_engine import LIB
from check_dupre_native import compare
from dupre_book_play import ARCHIVE, STEPS, args_of, arguments, boards, configure, launch, tasks
from dupre_repertoire import REPORT, ROOT
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers
from time_dupre_root_order import stamp
from time_dupre_transfer import seal

PLAN = ROOT/"first.json"
CLOCK = ROOT/"first-results.json"
PROFILES = ("maximum","balanced")


def schedule(positions):
    keys = list(positions)
    compare(197,len(keys))
    for step,i in enumerate(range(0,len(keys),24)):
        group = keys[i:i+24]
        for mode in PROFILES[::1 if step%2==0 else -1]:
            yield "start"+str(step),mode,group if mode=="maximum" else group[::-1],True
    for mode in reversed(PROFILES):
        yield "control",mode,read(PLAN)["book_off_controls"],False


def identity(folder,cfg,direct):
    rows = boards(direct)
    for mode,b in cfg.items():
        path = folder/mode
        compare(b["driver"],stamp(path))
        compare(b["library"],digest(path/LIB))
        compare(b["controller"],stamp(path/"ordered"))
        compare(b["ticket"],digest(path/"ordered/ticket.gd"))
    return dict(config=cfg,positions=sha(rows),reference=digest(REPORT),driver=digest(STEPS),
                book=digest(ARCHIVE),plan=digest(PLAN),tool=digest(Path(__file__))),rows


def issue(godot,folder,pace,label,jobs):
    target = folder/pace/label
    if godot:
        print(label,pace,len(jobs),flush=True)
        launch(godot,folder,pace,label,STEPS,jobs)
    compare(jobs,read(target/"in.json"))
    rows = integers(read(target/"out.json"))
    compare([j["id"] for j in jobs],[r["id"] for r in rows])
    return rows


def play(book,direct,out,*,prepare=None):
    engine,_,build = players(book)
    owners = read(ARCHIVE)
    compare(owners["player"],build)
    folder = out/"runtime"
    godot = None
    if prepare:
        godot,base,package = prepare
        out.mkdir()
        configure(godot,folder,base,package,engine)
    cfg = read(folder/"builds.json")
    compare(owners["staged"],cfg)
    info,rows = identity(folder,cfg,direct)
    records = []
    seals = {}
    for label,pace,group,enabled in schedule(rows):
        jobs = [dict(t,white=enabled,black=enabled) for t in tasks({k:rows[k] for k in group},cfg[pace])]
        games = issue(godot,folder,pace,label,jobs)
        seals[pace+"/"+label] = sha([jobs,games])
        for job,g in zip(jobs,games):
            turn, = g["turns"]
            records.append((pace,enabled,job,turn))
    compare(info,identity(folder,cfg,direct)[0])
    data = dict(**info,seals=seals)
    seal(out,"moves",data,bool(prepare))
    return data,records


if __name__=="__main__":
    godot,base,package,book,direct,out = args_of(arguments(__doc__).parse_args())
    report,rows = play(book,direct,out,prepare=(godot,base,package))
    print("Sealed",len(rows),sha(report))

"""Stage the proposed controller in isolation. Submit decisions through the normal CPU."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
from build_dupre_book import players
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_play import tasks
from dupre_repertoire import ROOT, REPORT
from dupre_supplement import digest, move, read, save, sha
from run_dupre_native_worker import run
from run_dupre_wraith_targets import integers
from time_dupre_combined import configure as previous, labs
from time_dupre_root_order import stamp
from time_dupre_grants import CACHE, TESTED

CONTROLLER = ROOT/"controller.patch"
OPENER = ROOT/"opening.gd"

DRIVER = ROOT/"ownership.gd.in"
STEPS = ROOT/"rounds.gd.in"
ARCHIVE = ROOT/"ownership.json"
MODES = ("normal","retry","rebuild","side","pace","mode","book","brain","seed","refresh","cancel","clear","during")


def configure(godot,out,base,package,engine):
    labs(godot,base,package)
    cfg = previous(godot,out,base,package,engine)
    for pace,b in cfg.items():
        path = out/pace
        folder = path/"ordered"
        apply(folder,CONTROLLER)
        shutil.copyfile(OPENER,folder/OPENER.name)
        # The inherited test scene also writes two helpers with absolute
        # temporary preloads. Normalize only their build directory.
        b["controller"] = stamp(folder)
        b["ticket"] = digest(folder/"ticket.gd")
        program = path/"base.gd"
        code = program.read_text()
        old = 'not p.opening_book_hit and p.invalid_root_candidates'
        compare(1,code.count(old))
        code = code.replace(old,'(p.opening_book_hit == (cpu.ticket.forecast.get("stop")=="book")) and p.invalid_root_candidates')
        compare(1,code.count("brain.max_book_moves = 0"))
        program.write_text(code.replace("brain.max_book_moves = 0","brain.max_book_moves = 7"))
        observer = path/"observer.gd"
        source = observer.read_text()
        compare(1,source.count("brain.max_book_moves == 0"))
        observer.write_text(source.replace("brain.max_book_moves == 0","brain.max_book_moves == 7"))
        b["driver"] = stamp(path)
    save(out/"builds.json",cfg)
    return cfg


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    for k in ("godot","base","book","direct","out"): parser.add_argument("--"+k,required=True,type=Path)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    return parser


def args_of(args):
    return [getattr(args,k).resolve() for k in ("godot","base","package","book","direct","out")]


def boards(direct):
    rows = integers(read(direct/"players/grade.out"))
    compare(read(REPORT)["starting"],sha(rows))
    return {r["id"]:r["position"] for r in rows}


def launch(godot,stage,mode,batch,driver,jobs):
    folder = stage/mode
    code = stage/(batch+"."+mode+".gd")
    source = folder/("observer.gd" if driver==STEPS else "player.gd")
    code.write_text(driver.read_text().replace("<player>",str(source)))
    records,rss = run(godot,folder,folder,batch,str(code),jobs)
    return integers(records),rss


def exercise(godot,base,package,book,direct,out):
    engine,_,build = players(book)
    cfg = configure(godot,out,base,package,engine)
    samples = {k:p for k,p in boards(direct).items() if k in ("classic.classic.start","classic.classic.e2e4")}
    compare(2,len(samples))
    results = {}
    for pace,c in cfg.items():
        tests = [dict(t,id=t["id"]+"."+m,context=dict(seed=90210),trial=m) for t in tasks(samples,c) for m in MODES]
        rows,_ = launch(godot,out,pace,"checks",DRIVER,tests)
        for m,t in zip(tests,rows):
            compare([m["trial"],int(m["trial"] in ("normal","retry"))],[t["trial"],t["commits"]])
            if t["trial"]!="during":
                original = read(REPORT)["panels"][m["id"].rsplit(".",1)[0]]
                compare([original["family"],original["ordinary"]],[t["family"],move(t["chosen"])])
        results[pace] = dict(held=len(rows)-2,during=2,submitted=sum(r["commits"] for r in rows),
                             depths=dict(Counter(str(r["depth"]) for r in rows if "depth" in r)),
                             jobs=sha(tests),answers=sha(rows))
    compare(results["balanced"],results["maximum"])
    data = dict(tool=digest(Path(__file__)),driver=digest(DRIVER),staged=cfg,player=build,results=results)
    save(out/ARCHIVE.name,data)
    print(results)


if __name__=="__main__":
    args = arguments(__doc__).parse_args()
    exercise(*args_of(args))

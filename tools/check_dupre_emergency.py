"""Force an expired ticket before search in the actual development controller."""
import argparse
from pathlib import Path
import shutil

from check_dupre_native import compare
from check_dupre_reserve import ROOT, ARCHIVE as RISKS
from dupre_engine_play import play
from dupre_supplement import digest, read, require, save, sha
from time_dupre_reserve import ARCHIVE as OLD, NAME, assess, prepare, trials

ARCHIVE = ROOT/"controller.json"
ORDERED = ROOT.parent/"desktop/ordered"


def controller(folder,build,ordered=ORDERED):
    """The dependency paths are local, so the controller copies can be byte-exact."""
    files = {}
    for name in ("ticket.gd","base.gd","slime.gd","guard.gd"):
        target = folder/"ordered"/name
        shutil.copyfile(ordered/name,target)
        files[name] = digest(target)
    return dict(build,ticket=files["ticket.gd"],controller=files)


def evaluate(godot,out,engine,risks,grade):
    ref = read(RISKS)
    compare(ref,read(risks/"checks.json"))
    boards = read(risks/"positions.json")
    truth = read(risks/"answers/grade.out")
    compare([ref["boards"],ref["answers"]],[sha(boards),sha(truth)])
    for p in boards.values():
        for u in p["pieces"]:
            if u["type"]=="cannon_king" and u["custom"]=={}:
                u["custom"] = {"scheduled_arc_cooldown":4}
    if not grade:
        build = controller(out/NAME,prepare(godot,out,engine))
        save(out/"builds.json",{NAME:build})
        for label,jobs in trials(boards,build): play(godot,out,label,NAME,jobs)
    build = read(out/"builds.json")[NAME]
    for k,v in build["controller"].items():
        compare(v,digest(out/NAME/"ordered"/k))
        compare(v,digest(ORDERED/k))
    data = assess(godot,out,engine,{t["id"]:t for t in truth},boards,build)
    base = read(OLD)
    compare(base["source"],data["source"])
    data.update(before=digest(OLD),grader=digest(Path(__file__)))
    for label,r in data["results"].items():
        compare([0,7,0],[r["immediate"],r["holds"],r["avoidable"]],label)
        for k,v in r["rows"].items():
            if label!="expire":
                old = base["results"][label]["rows"][k]
                keys = ("move","depth","work","winner","holds")
                compare([old[z] for z in keys],[v[z] for z in keys],label+"/"+k)
            else:
                require(v["depth"]==0 and not v["work"],"Charged an emergency")
    save(out/"controller.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","out","engine","risks")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--grade",action="store_true")
    cli = parser.parse_args()
    result = evaluate(*(getattr(cli,k).resolve() for k in keys),cli.grade)
    for label,r in result["results"].items():print(label,r["immediate"],r["holds"],r["avoidable"])

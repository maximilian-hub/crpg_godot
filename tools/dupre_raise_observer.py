"""Keep real and modelled Raise Dead decisions in the full-game records."""
from pathlib import Path

from check_dupre_native import compare
from dupre_book_play import STEPS
from dupre_supplement import digest, read, require

ROOT = Path("tools/dupre_engine/arena")
OBSERVER = ROOT/"policy.gd.in"
PLAN = ROOT/"observation.json"
FAILURE = ROOT/"stopped.json"


def substitute(script,old,new):
    compare(1,script.count(old),old)
    return script.replace(old,new)


def monitor(root,pace,writing):
    # Preserve the unmodified staged CPU and Observer in the mode
    # directory. Only the outer test scene uses these extra probes.
    folder = root/pace
    player = (folder/"player.gd").read_text()
    check = '\t\t\t_require(expected != null and _wire(expected) == answer.option, "policy mismatch")'
    watch = ('\t\t\tif step.choice.kind==&"raise_dead":\n'
             '\t\t\t\t_observe_raise(step,expected,answer)\n'
             '\t\t\telse:\n\t'+check)
    player = substitute(player,check,watch)
    player = substitute(player,'\tvar board := cpu.model','\tpolicy_checks = []\n\tvar board := cpu.model')
    player = substitute(player,'\treturn result','\tresult.policy_checks = policy_checks\n\treturn result')
    player += "\n\n"+OBSERVER.read_text()
    revised = root/("report-"+pace+".gd")
    observer = root/("probe-"+pace+".gd")
    code = substitute((folder/"observer.gd").read_text(),str(folder/"player.gd"),str(revised))
    for path,source in ((revised,player),(observer,code)):
        if writing: path.write_text(source)
        compare(source,path.read_text())
    return substitute(STEPS.read_text(),"<player>",str(observer))


def stamp():
    return dict(protocol=digest(PLAN),observer=digest(OBSERVER),method=digest(Path(__file__)),first=digest(FAILURE))


def reactions(t):
    observed = t["policy_checks"]
    chosen = [c for c in t["played"]["choices"] if c["kind"]=="raise_dead"]
    compare(len(chosen),len(observed))
    for answer,record in zip(chosen,observed):
        compare([answer["owner"],answer["option"],answer["kind"]],[record[k] for k in ("owner","actual","kind")])
        require(record["expected"] in record["options"] and record["actual"] in record["options"],
                "Response missing from available options")
        piece, = [p for p in t["public"]["pieces"] if p["id"]==record["caller"]]
        compare(["necromancer_king",answer["owner"]],[piece["type"],piece["color"]])
    return observed


def repeat(matches):
    first = read(FAILURE)
    same = {k:matches[k]["signal"]==v["signal"] for k,v in first["games"].items()}
    same[first["stopped"]] = matches[first["stopped"]]["signal"]==first["diagnosis"]["signal"]
    return same

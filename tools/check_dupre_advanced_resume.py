"""Check stale tickets and immediate recovery after a delayed or interrupted first poll."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_horizon import replace
from check_dupre_native import compare
from dupre_advanced_arena import MODES,driver,run,task
from dupre_advanced_package import ROOT,validate
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced import positions,returns,PLAN

SCRIPT = ROOT/"resume.gd.in"
ARCHIVE = ROOT/"resume-checked.json"


def jobs():
    original = "loop.minotaur-minotaur-black"
    picked, = [q for k,(q,) in returns(read(PLAN)) if k=="advanced-balanced-"+original]
    data = positions()
    for pace in MODES:
        for case in (original,"grant27","rook.white","rook.black"):
            branches = ("ready",) if case.startswith("rook.") else ("deadline","cancel")
            p = picked["position"] if case==original else data[case]
            for branch in branches:
                key = "/".join([pace,case,branch])
                yield dict(task(key,p,"advanced",pace,23017,length=2),branch=branch)


def check(godot,package,out):
    validate(package,godot)
    out.mkdir(exist_ok=True)
    suite = list(jobs())
    with TemporaryDirectory(dir=out) as tmp:
        path = Path(tmp)
        parent = driver(path,"advanced",dict(advanced=package))
        script = path/"exercise.gd"
        script.write_text(replace(SCRIPT.read_text(),"<player>",str(path/"advanced.gd")))
        run(godot,script,suite,path)
        rows = integers(read(path/"out.json"))
    compare([q["id"] for q in suite],[r["id"] for r in rows])
    cases = {}
    for q,r in zip(suite,rows):
        b = q["branch"]
        keep = dict(ready="worker",deadline="emergency",cancel="discarded")[b]
        t = r["next"]
        compare(["ready" if b=="ready" else "searching",keep,1 if b=="cancel" else 2],
                [r[k]for k in ("prior","result","count")])
        compare(["worker","",1,r["settled"],q["pace"],False],
                [t["actual"],t["reason"],t["calls"],t["settled"],t["details"]["pace"],t["details"]["book_enabled"]])
        require(r["delivery"] in ("idle","busy") and (b!="ready" or r["delivery"]=="idle"),"Invalid delivery")
        cases[q["id"]] = dict(input=sha(q),observed=r["prior"],immediate=r["delivery"],
                            result=r["result"],submissions=r["count"],retry=t["played"],settled=sha(t["settled"]))
    compare(12,len(cases))
    record = dict(release=package.name,script=digest(Path(__file__)),driver=digest(SCRIPT),base=parent,
                  cases=cases,results=Counter(r["result"] for r in rows),immediate=Counter(r["delivery"]for r in rows))
    save(out/ARCHIVE.name,record)
    print(record["results"],record["immediate"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","package","out"): parser.add_argument("--"+name,required=True,type=Path)
    args = parser.parse_args()
    check(args.godot.resolve(),args.package.resolve(),args.out.resolve())

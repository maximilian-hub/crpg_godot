"""Exercise short work limits, interruptions, generated moves and reused slots."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import DRIVERS, compile_driver
from check_dupre_entry_limits import batches
from check_dupre_native import compare
from check_dupre_reuse import ARCHIVE as CONTROLS, boundaries, exercise, limits, safety
from dupre_nodes import ROOT, positions, questions, setup
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"node-limits.json"
SLOTS = ROOT/"slots.cpp"
MACRO = "-DDUPRE_CHECK_GENERATED"


def insertions(out,src):
    exe,info = compile_driver(out,True,sources=["-I",src,MACRO,src/"moves.cpp",SLOTS],name="slots")
    p = subprocess.run([exe],text=True,capture_output=True,timeout=30)
    require(not p.returncode and not p.stderr,p.stderr[-700:])
    tested,board,piece = map(int,p.stdout.split())
    compare(2*2*62,tested)
    require(board>64*piece>0,"Invalid board size")
    return dict(tested=tested,board=board,piece=piece,compiler=info["compiler"],flags=info["flags"])


def differential(out,src,prior,questions):
    """Full original resolver on every generated route. Compare full search outputs too."""
    exe,info = compile_driver(out,True,sources=[MACRO,*[src/n for n in DRIVERS["checks"]]],name="both")
    report = {}
    for label,cap in (("regression",1500),("work",5000)):
        jobs = [dict(t,work=min(cap,t["work"]) if t["work"]>=0 else cap) for t in questions[label]]
        truth = batches(prior,jobs)
        checked = batches(exe,jobs)
        compare(truth,checked)
        report[label] = dict(n=len(jobs),inputs=sha(jobs),outputs=sha(checked),limit=cap,
                             transitions=sum(r.get("resolutions",0) for r in checked))
        print(label,report[label],flush=True)
    return dict(compiler=info["compiler"],flags=info["flags"],tests=report)


def audit(godot,baseline,book,direct,source,previous,tests,out):
    out.mkdir(exist_ok=True)
    data = setup(previous,tests)
    engine = tests/"both"
    src = engine/"src"
    sample = read(CONTROLS)
    old = sample["arms"]["passage"]
    header = dict(record=sha(data),script=digest(Path(__file__)),slots=digest(SLOTS),earlier=digest(CONTROLS))
    with TemporaryDirectory(dir=out) as tmp:
        path = Path(tmp)
        slots = insertions(path,src)
        print("Slots",slots["tested"],flush=True)
        jobs = questions(baseline,book,direct,source)
        cases = differential(path,src,previous/"both/checks",jobs)
        cuts = exercise(path/"guard",src)
        compare(old["guard"]["checks"],cuts["checks"])
        print(cuts["checks"],flush=True)
        boards = read(baseline/"boards.json")
        counts,truth = safety(godot,boards,path)
        compare([sample["limits"],sample["truth"]],[counts,sha(truth)])
        unsafe = limits(engine/"checks",boards,counts,truth)
        compare(old["unsafe"],unsafe)
    _,packed = positions(baseline,book,direct,source)
    boundary = boundaries("passage",engine,packed)
    boundary["counts"] = dict(boundary["counts"])
    compare(old["boundary"],boundary)
    save(out/ARCHIVE.name,dict(header=header,slots=slots,cases=cases,cuts=cuts,limits=sum(counts.values()),
                               unsafe=sha(unsafe),boundary=boundary))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","direct","source","previous","tests","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

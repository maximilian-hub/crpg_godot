"""Compare three isolated CPU-cost changes to exactly the same search."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import DRIVERS, compile_driver, files
from build_dupre_horizon import replace
from build_dupre_reuse import ROOT, trials
from check_dupre_horizon import inputs
from check_dupre_native import compare
from check_dupre_entry_limits import batches
from check_dupre_reuse import ARCHIVE as REGRESSION
from compare_dupre_reuse import ARCHIVE as WORK, positions, request
from dupre_supplement import digest, read, require, save, sha
from profile_dupre_search import ARCHIVE as PROFILE

PLAN = ROOT/"cost.json"
ARCHIVE = ROOT/"equivalent.json"
ARMS = ("geometry","royals","both")
GEOMETRY = ROOT/"geometry.inc"
ROYALS = ROOT/"royals.inc"
CHECK = ROOT/"geometry.cpp"


def fragment(code,a,b):
    start = code.index(a)
    return code[start:code.index(b,start)]


def update(arm,code):
    require(arm in ARMS,"Unknown comparison")
    if arm in ("geometry","both"):
        old = fragment(code,"bool reaches(","bool geometry(")
        code = replace(code,old,GEOMETRY.read_text()+"\n")
    if arm in ("royals","both"):
        original = fragment(code,"int evaluate(","// Valid only at a static leaf")
        alt = "static "+replace(original,"int evaluate(","int general_score(")
        prefix = original[:original.index("    for (int i = 0;")]
        code = replace(code,original,alt+prefix+ROYALS.read_text()+"}\n\n")
    return code


def prepare(parent,src,arm):
    shutil.copytree(parent,src,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    dest = src/"judgment.cpp"
    dest.write_text(update(arm,dest.read_text()))
    return sha(files(src))


def exhaustive(parent,out):
    with TemporaryDirectory(dir=out) as tmp:
        here = Path(tmp)
        prior = fragment((parent/"judgment.cpp").read_text(),"bool reaches(","bool geometry(")
        (here/"prior.inc").write_text(replace(prior,"bool reaches(","bool prior("))
        exe,info = compile_driver(here,True,sources=["-I",parent,"-I",here,CHECK],name="geometry")
        proc = subprocess.run([exe],text=True,capture_output=True,timeout=90)
        require(proc.returncode==0 and not proc.stderr,proc.stderr[-800:])
        n = int(proc.stdout)
        compare(2*15*64*64*257,n)
        return dict(n=n,driver=digest(CHECK),compiler=info["compiler"],flags=info["flags"])


def identity(book,builds):
    inputs = trials(book,builds)["arms"]["passage"]
    compare(read(PROFILE)["source"],inputs["source"])
    return dict(parent=inputs["source"],plan=digest(PLAN),profile=digest(PROFILE),
            regression=digest(REGRESSION),work=digest(WORK),geometry=digest(GEOMETRY),
            royals=digest(ROYALS),script=digest(Path(__file__)))


def setup(book,builds,out):
    out.mkdir(exist_ok=True)
    header = identity(book,builds)
    parent = builds/"passage/src"
    guard = exhaustive(parent,out)
    print("Geometry tests",guard["n"],flush=True)
    players = {}
    for arm in ARMS:
        folder = out/arm
        folder.mkdir(exist_ok=True)
        src = folder/"src"
        with TemporaryDirectory(dir=out) as tmp:
            expected = prepare(parent,Path(tmp)/"src",arm)
        if not src.exists(): prepare(parent,src,arm)
        compare(expected,sha(files(src)))
        exe,driver = compile_driver(folder,False,sources=[src/n for n in DRIVERS["checks"]],name="checks")
        players[arm] = dict(source=expected,driver=driver)
        print(arm,expected,flush=True)
    record = dict(header=header,geometry=guard,players=players)
    save(out/"setup.json",record)
    return record


def ready(book,builds,out):
    record = read(out/"setup.json")
    compare(record["header"],identity(book,builds))
    compare(list(ARMS),list(record["players"]))
    parent = builds/"passage/src"
    for arm,info in record["players"].items():
        with TemporaryDirectory(dir=out) as tmp:
            compare(prepare(parent,Path(tmp)/"src",arm),info["source"])
        compare(info["source"],sha(files(out/arm/"src")))
        compare(info["driver"]["binary"],digest(out/arm/"checks"))
    return record


def check(baseline,book,direct,source,builds,out):
    record = ready(book,builds,out)
    _,boards = positions(baseline,book,direct,source)
    work = read(WORK)
    requests = {k:request(k,p,7,work=work["work"]) for k,p in boards.items()}
    compare(work["inputs"],sha(requests))
    tasks = list(inputs(read(baseline/"boards.json"),direct))
    regression = read(REGRESSION)["regression"]
    compare(regression["inputs"],sha(tasks))
    results = {}
    for arm in ARMS:
        exe = out/arm/"checks"
        tested = {}
        context = sha([record["players"][arm],record["header"]])
        for name,jobs in (("regression",tasks),("work",list(requests.values()))):
            path = out/arm/(context+"-"+name+".json")
            if not path.exists():
                answers = batches(exe,jobs)
                save(path,dict(inputs=sha(jobs),answers=sha(answers),individual=[sha(v) for v in answers],
                    chunks=sha([sha(answers[i:i+16]) for i in range(0,len(answers),16)])))
            bundle = read(path)
            compare(bundle["inputs"],sha(jobs))
            if name=="regression": compare(regression["cases"]["passage"]["outputs"],bundle["chunks"])
            else: compare([v["output"] for v in work["players"]["passage"].values()],bundle["individual"])
            tested[name] = dict(tests=len(jobs),inputs=bundle["inputs"],results=bundle["answers"])
            print(arm,name,len(jobs),flush=True)
        results[arm] = tested
    save(out/ARCHIVE.name,dict(record=record,results=results))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("baseline","book","direct","source","builds","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--build",action="store_true")
    args = cli.parse_args()
    if args.build: setup(args.book.resolve(),args.builds.resolve(),args.out.resolve())
    check(*(getattr(args,k).resolve() for k in keys))

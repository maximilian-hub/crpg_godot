"""Propose and independently verify finite-horizon wins and defenses with shared branches."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import SRC, compile_driver, files
from check_dupre_native import compare
from dupre_advanced_package import TESTED, output, rules
from dupre_classic_proof import propose
from dupre_forcing import HEADER, ROOT
from dupre_grants import name
from dupre_proofs import JUDGE, question, resource
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

SOURCE = ROOT/"branches.cpp"
PLAN = ROOT/"branches.json"
REFEREE = ROOT/"branches.gd"
EXACT = ("won","survives")


def setup(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    manifest = out/"build.json"
    signature = dict(source=digest(SOURCE),engine=sha(files(SRC)),strategy=digest(HEADER))
    tested = read(TESTED)
    compare([tested["godot"],tested["rules"],tested["version"]["source"]],
            [output(godot,"--version"),rules(),signature["engine"]])
    compare(900000,read(PLAN)["capacity"])
    if not manifest.exists():
        units = ["-I",SRC,*(SRC/f for f in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),SOURCE]
        compilers = {}
        for exe,guard in (("probe",False),("sanitized",True)):
            _,compilers[exe] = compile_driver(out,guard,sources=units,name=exe)
        save(manifest,dict(inputs=signature,compilers=compilers))
    m = read(manifest)
    compare(signature,m["inputs"])
    for k in ("probe","sanitized"): compare(digest(out/k),m["compilers"][k]["binary"])
    return dict(m,game=digest(TESTED),judge=digest(JUDGE),referee=digest(REFEREE),plan=digest(PLAN),
                census=digest(Path("tools/dupre_repeat_census.gd")),body=digest(Path(__file__)))


def review(godot,out,tests):
    """Explicitly check both the counters and the game's objective at all leaves."""
    moves = sum(sum(max(1,-i) for i in r["tokens"]) for r in tests)
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        path,target = folder/"in.json",folder/"out.json"
        save(path,tests)
        p = subprocess.run([godot,"--headless","--path",".","--log-file",folder/"play.log",
                            "--script",resource(REFEREE),"--","grade",path,target],
                           text=True,capture_output=True,timeout=max(600,moves//130))
        log = p.stdout+p.stderr
        require(p.returncode==0 and "SCRIPT ERROR" not in log and target.exists(),log[-1250:])
        rows = integers(read(target))
    compare([t["id"] for t in tests],[r["id"] for r in rows])
    return {r["id"]:r for r in rows}


def proposal(out,jobs):
    answers = propose(out/"probe",jobs)
    compare(answers,propose(out/"sanitized",jobs))
    return answers


def claim(key,q,r):
    require(r["status"] in EXACT and q["win"],"Open answer")
    candidate = r["status"]=="won"
    owner = q["side"] if candidate else {"white":"black","black":"white"}[q["side"]]
    return question(key,dict(q,side=owner,win=candidate),r["tokens"])


def verify(godot,out,jobs,rows):
    compare(list(jobs),list(rows))
    cases = [claim(k,jobs[k],r) for k,r in rows.items() if r["status"] in EXACT]
    if not cases: return {}
    checks = review(godot,out,cases)
    proven = {}
    for q in cases:
        k = q["id"]
        r,row = rows[k],checks[k]
        require(not row["error"],k+" "+row["error"])
        s = row["summary"]
        require(s["latest"]<=q["depth"] and s["leaves"]>0,"Incomplete tree")
        allowed = {q["side"]} if q["win"] else {q["side"],"draw","live"}
        require(set(s["results"])<=allowed,"Failure to meet target")
        steps = s["actions"]+s["prompts"]
        compare([s["leaves"],r["commands"],r["references"],s["prompts"],len(r["tokens"]),steps+1],
                [sum(s["results"].values()),steps,s["references"],sum(s["answers"].values()),
                 s["selected"]+s["all"]+s["references"],s["leaves"]+len(r["tokens"])])
        compare(r["commands"],sum(max(1,-v) for v in r["tokens"] if v))
        first = name(s["roots"][0]["action"]) if len(s["roots"])==1 else ""
        proven[k] = dict(sha=sha(q),result=r["status"],first=first,roots=len(s["roots"]),
                         **{f:s[f] for f in ("actions","prompts","answers","leaves","latest","references","distinct")})
    return proven


def costs(r):
    return {k:v for k,v in r.items() if k!="tokens"}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    print(setup(args.godot,args.out)["inputs"])

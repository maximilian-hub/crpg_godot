"""Build an offline two-outcome analyzer that supplies independently replayable defenses."""
import argparse
import json
from pathlib import Path
import subprocess

from build_dupre_engine import SRC,files
from build_dupre_horizon import replace
from check_dupre_native import compare
from dupre_proofs import FINDER, JUDGE, ROOT, checked,verified
from dupre_supplement import digest,read,require,save,sha
from run_dupre_native_generator import compile_driver

PLAN = ROOT.parent/"arena/resistance.json"
BODY = ROOT/"counter.inc"
MODULE = Path(__file__)


def program():
    code = FINDER.read_text()
    a = code.index("    bool propose(")
    b = code.index("\n};",a)
    code = code[:a]+BODY.read_text().rstrip()+code[b:]
    code = replace(code,"struct Exhausted {};","struct Exhausted {};\nstruct Unresolved {};")
    code = replace(code,"        promote(guide[ply]);","        if (b.actor == side) promote(guide[ply]);")
    code = replace(code,"victim->side != side","victim->side != b.actor")
    code = replace(code,'        if (goal.propose(s.board,0,0)) status = "candidate";',
                   '''        require(goal.win && goal.first < 0,"Unrestricted victory question required");
        status = goal.propose(s.board,0,0) ? "won" : "survives";
    } catch (Unresolved &) {
        status = "unsupported";
        goal.tokens.clear();''')
    return code


def identity(finder,out):
    return dict(prior=checked(finder),script=digest(MODULE),change=digest(BODY),judge=digest(JUDGE),
                generated=digest(out/"resistance.cpp"),engine=sha(files(SRC)),study=digest(PLAN),
                builds={k:digest(out/k) for k in ("analysis","instrumented")})


def build(finder,out):
    out.mkdir()
    checked(finder)
    code = out/"resistance.cpp"
    code.write_text(program())
    units = ["-I",SRC,*(SRC/k for k in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),code]
    records = {}
    for label,guard in (("analysis",False),("instrumented",True)):
        _,records[label] = compile_driver(out,guard,sources=units,name=label)
    save(out/"build.json",dict(version=identity(finder,out),compiler=records))


def layout(finder,out):
    record = read(out/"build.json")
    compare(program(),(out/"resistance.cpp").read_text())
    compare(record["version"],identity(finder,out))
    return record


def analyze(exe,questions):
    for q in questions.values(): require(q["win"] and "first" not in q,"Partial comparison")
    run = subprocess.run([exe],input=json.dumps(list(questions.values())),text=True,capture_output=True,timeout=900)
    require(not run.returncode and not run.stderr.strip(),str((run.returncode,run.stderr[-1600:])))
    rows = json.loads(run.stdout)
    compare(len(questions),len(rows))
    for q,r in zip(questions.values(),rows):
        require(0<=r["work"]<=q["limit"] and r["status"] in ("won","survives","limit","unsupported"),
                "Malformed outcome")
        if r["status"] in ("limit","unsupported"): compare([],r["tokens"])
    return dict(zip(questions,rows))


def verify(godot,folder,questions,answers):
    checks,certs = {},{}
    compare(list(questions),list(answers))
    for k,q in questions.items():
        r = answers[k]
        if r["status"] not in ("won","survives"): continue
        actor = q["side"]
        if r["status"]=="survives":
            actor = {"white":"black","black":"white"}[actor]
        checks[k] = dict(q,side=actor,win=r["status"]=="won")
        certs[k] = dict(r,status="candidate")
    return verified(godot,folder,checks,certs) if checks else {}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("finder","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    build(args.finder.resolve(),args.out.resolve())
    print(layout(args.finder.resolve(),args.out.resolve())["version"]["generated"])

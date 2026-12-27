"""Diagnose the horizon in a repeated game without rewarding an incomplete comparison."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_horizon import layout
from check_dupre_extended_depth import validate, validate_lines
from check_dupre_horizon import ARCHIVE as LIMITS
from check_dupre_native import compare
from check_dupre_slime_cycle import ARCHIVE as PREVIOUS, expand, records
from dupre_combined import prove
from dupre_deeper_order import run
from dupre_grants import name
from dupre_lab_play import replay as certificates
from dupre_match_safety import first
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

PLAN = PREVIOUS.parent/"longer.json"
ARCHIVE = PREVIOUS.parent/"longer-checked.json"
WORK = 56_000_000


def study(k,p,engine,checks):
    lines,forced,trees,quick = checks
    for exact in (False,True):
        q = dict(request(k,p,9,WORK),exact=exact)
        r, = run(engine,[q])
        validate(p,r,9)
        require(8<=r["depth"]<=9 and r["resolutions"]<=WORK,"Out of range")
        for it in r["iterations"]:
            key = sha([p,it["line"],it["score"]])
            lines[key] = p,it
        label = k+"/"+str(exact)
        if r["verification"] in ("won","retained_win"): forced.add(key)
        if r["verification"]!="none": trees[label] = p,r
        if r["verification"]=="reply_win": quick[label] = p,r
        if exact: wide = r
        else: ordered = r
    return ordered,wide


def evaluate(k,case,previous,ordered,wide,steps):
    n = min(ordered["depth"],wide["depth"])
    def through(r): return dict(r,iterations=r["iterations"][:n],tables=r["tables"][:n])
    ties = compare_bounds(through(ordered),through(wide))
    full = dict(wide,tables=wide["tables"][:wide["depth"]])
    options = expand(k,case["board"],full,steps)
    scores = {key.split("/",1)[1]:integers(v) for key,v in options.items()}
    compare(integers({m:v["scores"] for m,v in previous["options"].items()}),
            {m:v[:8] for m,v in scores.items()})
    best = {}
    for i in range(wide["depth"]):
        value = max(row[i] for row in scores.values())
        best[str(i+1)] = sorted(m for m,row in scores.items() if row[i]==value)
    decisions = []
    for it,tab in zip(ordered["iterations"],ordered["tables"]):
        move = name(it["line"][0])
        if int(it["depth"])<=wide["depth"]: require(move in best[str(it["depth"])],"Missed best")
        decisions.append(dict(action=move,score=int(it["score"]),work=it["resolutions"],
                              line=[name(m) for m in it["line"]],roots=len(tab)))
    common = sorted(set(best["8"]) & set(best["9"])) if "9" in best else None
    branches = {}
    for label,r in (("ordinary",ordered),("wide",wide)):
        d = r["depth"]
        branches[label] = dict(depth=d,status=r["status"],work=r["resolutions"],stop=r["stop"],
                         choice=name(r["line"][0]),last=r["iterations"][-1]["resolutions"],
                         partial=len(r["tables"][d]) if d<len(r["tables"]) else 0)
    return dict(actor=previous["actor"],played=previous["played"],cost=branches,common=common,
                bounds=ties,answers=sha([ordered,wide]),scores=scores,best=best,iterations=decisions)


def check(godot,book,higher,played,out):
    version = layout(higher,book)
    compare(version,read(LIMITS)["build"])
    previous = read(PREVIOUS)
    cases = records(played)
    compare(previous["inputs"],sha(cases))
    out.mkdir(exist_ok=True)
    checks = {},set(),{},{}
    steps,rows = {},{}
    for k,case in cases.items():
        pair = study(k,case["board"],higher/"engine",checks)
        row = evaluate(k,case,previous["cases"][k],*pair,steps)
        rows[k] = row
        print(k,row["played"],row["iterations"][-1]["action"],row["common"],flush=True)
    lines,forced,trees,quick = checks
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        claims = prove(godot,folder/"proofs",trees)
        short = certificates(godot,folder,quick,{})
        risks,coverage,boards = first(godot,folder,steps)
        compare(previous["positions"],sha(boards))
        for code,r in risks.items():
            k,m = code.split("/",1)
            compare(previous["cases"][k]["options"][m]["risks"],r)
        (folder/"lines").mkdir()
        audit = validate_lines(godot,folder/"lines",lines,forced)
    save(out/ARCHIVE.name,dict(method=digest(Path(__file__)),plan=digest(PLAN),earlier=digest(PREVIOUS),
        version=version,work=WORK,cases=rows,proofs=sha(claims),short=short,safety=coverage,replay=audit))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","higher","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

"""Test one developing alternative after a quiet rook has led at six plies."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_development import ROOT
from build_dupre_engine import build, checked, files
import check_dupre_development_cases as screen
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_development_cases import CONTROL, cases, recover
from dupre_match_safety import first
from dupre_supplement import digest, save, sha
from review_dupre_alternatives import challenge, original

PATCH = ROOT/"leader.patch"
PLAN = ROOT/"leader.json"
ARCHIVE = ROOT/"leader-checked.json"
LABEL = "leader"


def revise(base,dest):
    shutil.copytree(base,dest)
    apply(dest,PATCH)
    return sha(files(dest))


def setup(godot,book,trial):
    parent = players(book)[2]
    with TemporaryDirectory() as tmp:
        source = revise(book/"src",Path(tmp)/"src")
    trial.mkdir(exist_ok=True)
    src,engine = trial/"src",trial/"engine"
    if not src.exists(): revise(book/"src",src)
    compare(source,sha(files(src)))
    if not engine.exists(): build(engine,src,godot=godot)
    info = checked(engine,src)
    compare(source,info["source"])
    return dict(source=source,patch=digest(PATCH),parent=parent["source"],plan=digest(PLAN),
                worker=info["worker"]["library"],binary=info["drivers"]["checks"]["binary"])


def possible(job,result):
    if result["attempted"]<7: return False
    m = result["iterations"][5]["line"][0]
    piece, = [u for u in job["position"]["pieces"] if u["id"]==m["piece_id"]]
    return piece["type"]=="rook"


def grade(godot,book,direct,source,public,history,data,trial,out,*,quick=False):
    version = setup(godot,book,trial)
    links,jobs = cases(book,direct,source,public,history)
    base = players(book)[0]
    prior = screen.results(data,base,CONTROL,links,jobs)
    compare(692,len(jobs))
    subset = {k:q for k,q in jobs.items() if possible(q,prior[k])}
    print("Rook leaders",len(subset),flush=True)
    if quick:
        jobs = subset
        prior = {k:prior[k] for k in jobs}
        links = {k:v for k,v in links.items() if v in jobs}
    contender = recover(trial/"engine",jobs)
    touched = []
    for tag,q in jobs.items():
        a,b = prior[tag],contender[tag]
        if tag not in subset: compare(a,b,tag)
        if a==b: continue
        touched.append(tag)
        compare(a["iterations"][:6],b["iterations"][:6])
        compare(a["tables"][:6],b["tables"][:6])
        compare(a["iterations"][5]["line"][0],a["tables"][6][0]["action"])
        if len(b["tables"][6])>1:
            compare(a["tables"][6][0]["action"],b["tables"][6][1]["action"])
    rows,changes,starts,stats,lines = screen.analyze(jobs,links,prior,{LABEL:contender})
    print("Changed work",len(touched),"decisions",len(changes),stats["distinct"],flush=True)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        path = Path(tmp)
        facts,summary,after = first(godot,path,starts) if starts else ({},{},{})
        (path/"audit").mkdir()
        assertions = screen.replay(godot,path/"audit",lines)
    boards = {sha(p):p for p in after.values()}
    changed = {k:dict(actor=jobs[k]["position"]["current_turn"],
                      players={arm:dict(rows[arm][k],board=sha(after[h]),risks=facts[h]) for arm,h in pair.items()},
                      samples=[label for label,v in links.items() if v==k]) for k,pair in changes.items()}
    opposition = challenge(godot,base,out,changed,boards,original,LABEL) if changed else {}
    for k,c in changed.items():
        print(c["samples"],*[v["move"] for v in c["players"].values()],
              opposition["comparisons"][k][LABEL]["change"],flush=True)
    depths = {k:{a:r[k] for a,r in rows.items()} for k in jobs if rows[CONTROL][k]["depth"]!=rows[LABEL][k]["depth"]}
    result = dict(version=version,method=digest(Path(__file__)),control=digest(data/"prior.json"),quick=quick,
                  inputs=sha(jobs),links=sha(links),answers=sha(contender),reached=list(subset),touched=touched,
                  positions=sha(boards),rows=sha(rows),stats=stats,changed=changed,depths=depths,
                  safety=summary,replay=assertions,opposition=opposition)
    save(out/"positions.json",boards)
    save(out/ARCHIVE.name,result)
    print(opposition.get("summary",{}))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","public","history","data","trial","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--quick",action="store_true",help="Only requests with a rook leading at six")
    args = parser.parse_args()
    grade(*(getattr(args,k).resolve() for k in keys),quick=args.quick)

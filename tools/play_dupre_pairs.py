"""Play an equal-budget pair per matchup, recording both real CPU controllers."""
from pathlib import Path
import os
import subprocess

from build_dupre_book import players
from check_dupre_book_handoff import ARCHIVE as BUFFER, engine_version
from check_dupre_book_preparation import stage
from check_dupre_native import compare
from dupre_book_play import STEPS, args_of, arguments, tasks
from dupre_opening_package import TESTED
from dupre_raise_observer import monitor, stamp as observation
from dupre_supplement import digest, read, require, save, sha
from install_dupre_openings import approved
from run_dupre_wraith_targets import integers
from time_dupre_book import identity

ROOT = Path("tools/dupre_engine/arena")
PLAN = ROOT/"pairs.json"
PACE = "balanced"


def schedule(spec):
    pairs = [(k,k) for k in spec["mirrors"]]+[tuple(v) for v in spec["mixed"]]
    for i,(a,b) in enumerate(pairs):
        for side in ("white","black")[::1 if i%2==0 else -1]:
            yield f"{a}-{b}-{side}",a,b,side


def setup(book,direct,out,prepare=None):
    engine,_,_ = players(book)
    known = approved()
    cfg = read(BUFFER)["mark"]["stage"]["buffered"]
    for mode in cfg.values(): compare(known["version"]["worker"],mode["library"])
    stage_path = out/"runtime"
    if prepare:
        godot,base,package = prepare
        out.mkdir()
        meta = stage(godot,base,package,engine,stage_path,True)
        compare(cfg,engine_version(stage_path,meta))
    compare(cfg,read(stage_path/"builds.json"))
    inputs,boards = identity(stage_path,cfg,direct)
    source = stage_path/"rounds.gd"
    script = monitor(stage_path,PACE,prepare is not None)
    if prepare: source.write_text(script)
    compare(script,source.read_text())
    spec = read(PLAN)
    jobs = {}
    for k,a,b,side in schedule(spec):
        p = boards[a+"."+b+".start"]
        task, = tasks({k:p},cfg[PACE])
        task.update(white=side=="white",black=side=="black",length=spec["length"],context=dict(seed=spec["seed"]))
        require(k not in jobs and task["ms"]==7000 and task["work"]==-1,"Invalid pairing")
        jobs[k] = task
    signature = dict(release=known["release"],approved=digest(TESTED),plan=digest(PLAN),script=digest(Path(__file__)),
                     inputs=sha(inputs),driver=digest(STEPS),observation=observation(),jobs=sha(jobs))
    if prepare: save(out/"setup.json",signature)
    compare(signature,read(out/"setup.json"))
    return signature,jobs


def collect(godot,out,k,job):
    root = out/"runtime"
    folder = root/PACE
    pending = out/(k+".pending")
    pending.mkdir()
    save(pending/"in.json",[job])
    env = dict(os.environ,DUPRE_SEARCH_EXTENSION=str(folder/"ext/search.gdextension"),
               DUPRE_WORKER_EXTENSION=str(folder/"worker.gdextension"),DUPRE_BACKGROUND="1")
    cmd = [godot,"--headless","--path",".","--log-file",pending/"godot.log","--script",root/"rounds.gd",
           "--","play",pending/"in.json",pending/"out.json"]
    # Allow the full budget plus settlement for each primary.
    with (pending/"console.log").open("w") as log:
        run = subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=30+9*job["length"])
    log = (pending/"console.log").read_text()
    bad = [s for s in log.splitlines() if any(v in s for v in ("ERROR","leaked","INVALID "))
           and 'Condition "ret != noErr"' not in s]
    require(run.returncode==0 and not bad and (pending/"out.json").exists(),str(bad[:4])+log[-600:])
    save(pending/"record.json",record(pending,k,job)[0])
    pending.rename(out/k)


def record(path,k,job):
    compare([job],read(path/"in.json"))
    game, = integers(read(path/"out.json"))
    compare(k,game["id"])
    rows = game["turns"]
    require(0<len(rows)<=job["length"],"Invalid game length")
    compare([f"{k}.{i}" for i in range(len(rows))],[r["id"] for r in rows])
    require(not any(r["settled"]["battle"]["over"] for r in rows[:-1]),"Played after battle")
    final = rows[-1]["settled"]["battle"]
    require(final["over"] or len(rows)==job["length"],"Premature stop")
    info = dict(id=k,length=len(rows),last=final,incoming=sha(job),result=sha(game))
    return info,rows


def restore(out,k,job):
    info,rows = record(out/k,k,job)
    compare(info,read(out/k/"record.json"))
    return info,rows


def series(book,direct,out):
    signature,jobs = setup(book,direct,out)
    summaries = {}
    for k,task in jobs.items():
        summaries[k],_ = restore(out,k,task)
    seal = dict(setup=sha(signature),games=summaries)
    compare(seal,read(out/"series.json"))
    return seal,jobs


def play(godot,base,package,book,direct,out):
    if out.exists():
        _,jobs = setup(book,direct,out)
    else:
        _,jobs = setup(book,direct,out,(godot,base,package))
    for k,task in jobs.items():
        if not (out/k).exists():
            print("Playing",k,flush=True)
            collect(godot,out,k,task)
        info,_ = restore(out,k,task)
        print(k,info["length"],info["last"],flush=True)
    signature,jobs = setup(book,direct,out)
    sealed = dict(setup=sha(signature),games={k:restore(out,k,v)[0] for k,v in jobs.items()})
    if not (out/"series.json").exists(): save(out/"series.json",sealed)
    compare(sealed,series(book,direct,out)[0])
    return sealed


if __name__=="__main__":
    print(sha(play(*args_of(arguments(__doc__).parse_args()))))

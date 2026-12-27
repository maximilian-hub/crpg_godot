"""Play the desktop controllers against each other or on independent boards."""
from pathlib import Path
import json
import os
import shutil
import subprocess
from tempfile import mkdtemp
import time

from build_dupre_engine import LIB, build, checked, files
from check_dupre_native import compare
import dupre_advanced_package as player
from dupre_advanced_budget import settings
import dupre_opening_package as prior
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_display import state
from run_dupre_wraith_targets import integers

ROOT = player.ROOT
SCRIPT = ROOT/"arena.gd.in"
PLAN = ROOT/"trials.json"
SIDES = ("white","black")
VERSIONS = ("openings","advanced")
MODES = ("maximum","balanced")
OLD = 'DupreWorkerProbe'
NEW = 'DupreOpeningsProbe'
EXT = "worker.gdextension"


def control():
    return (prior.CACHE/read(prior.TESTED)["release"]).resolve()


def duel(godot,book,package,root):
    """Only the two ClassDB registrations would collide. Name one in a test copy."""
    compare(prior.version()["source"],sha(files(book/"src")))
    dest = root/"opponent"
    parent = (book/"src/bridge.cpp").read_text()
    compare(2,parent.count(OLD))
    before = (package/"ordered/ticket.gd").read_text()
    compare(1,before.count(OLD))
    if not dest.exists():
        temp = Path(mkdtemp(dir=root,prefix="pair-"))
        shutil.copytree(book/"src",temp/"src")
        (temp/"src/bridge.cpp").write_text(parent.replace(OLD,NEW))
        build(temp/"engine",temp/"src",drivers=(),godot=godot)
        shutil.copytree(package/"ordered",temp/"ordered")
        (temp/"ordered/ticket.gd").write_text(before.replace(OLD,NEW))
        for p in (package/EXT,temp/"engine"/LIB): shutil.copyfile(p,temp/p.name)
        temp.rename(dest)
    compare((package/EXT).read_bytes(),(dest/EXT).read_bytes())
    units = files(dest/"src")
    bridge = dest/"src/bridge.cpp"
    compare(parent.replace(OLD,NEW),bridge.read_text())
    compare(dict(files(book/"src"),**{"bridge.cpp":digest(bridge)}),units)
    for file in sorted((package/"ordered").glob("*.gd")):
        code = file.read_text()
        if file.name=="ticket.gd": code = code.replace(OLD,NEW)
        compare(code,(dest/"ordered"/file.name).read_text())
    info = checked(dest/"engine",dest/"src")
    compare(info["worker"]["library"],digest(dest/LIB))
    return dest,dict(worker=digest(dest/LIB),source=sha(units),bridge=digest(bridge),
                     ticket=digest(dest/"ordered/ticket.gd"))


def driver(out,key,folders):
    data = SCRIPT.read_text()
    for tag in VERSIONS:
        folder = folders.get(tag,next(iter(folders.values())))
        data = data.replace("<"+tag+">",folder.as_posix())
    libraries = [str(path/EXT) for path in folders.values()]
    data = data.replace("<libraries>",json.dumps(libraries))
    dest = out/(key+".gd")
    if not dest.exists(): dest.write_text(data)
    compare(data,dest.read_text())
    # Compare semantics independently of the location of the staging directory.
    for tag,p in folders.items(): data = data.replace(str(p),"<"+tag+">")
    return sha(data)


def prepare(godot,book,table,build,package,out,*,mixed=False):
    out.mkdir(exist_ok=True)
    a = player.attest(godot,book,table,build,package)
    b = prior.validate(control(),godot)
    compare(settings(),a["tested"]["profiles"])
    compare(read(prior.TESTED)["worker"],b["files"][LIB])
    compare(a["rules"],b["rules"])
    folders = dict(openings=control(),advanced=package)
    reports = {k:driver(out,k,{k:v}) for k,v in folders.items()}
    extra = {}
    if mixed:
        second,extra = duel(godot,book,control(),out)
        reports["duel"] = driver(out,"duel",dict(advanced=package,openings=second))
    stamp = dict(versions={k:v.name for k,v in folders.items()},workers=[r["files"][LIB] for r in (b,a)],
                 rules=a["rules"],profile=a["tested"],driver=reports,paired=extra,
                 script=digest(SCRIPT),runner=digest(Path(__file__)),plan=digest(PLAN),
                 base=digest(Path("tools/dupre_supplement.gd")),godot=a["godot"])
    path = out/"arena.json"
    if not path.exists(): save(path,stamp)
    compare(stamp,read(path))
    return stamp


def task(name,p,who,pace,seed,book=False,length=1):
    teams = dict.fromkeys(SIDES,who) if isinstance(who,str) else dict(who)
    require(set(teams)==set(SIDES) and set(teams.values())<=set(VERSIONS),"Unknown teams")
    require(pace in MODES and type(book) is bool and length>=1 and not p["battle"]["over"],"Bad controls")
    return dict(id=name,position=p,players=teams,pace=pace,context=dict(seed=seed),
                book=dict.fromkeys(SIDES,book),length=length,ms=7000,work=-1)


def observation(q,row):
    compare(q["id"],row["id"])
    turns = row["turns"]
    require(0<len(turns)<=q["length"],"Bad length")
    board = q["position"]
    previous = {}
    for i,t in enumerate(turns):
        side = board["current_turn"]
        compare(False,board["battle"]["over"])
        compare(state(board),state(t["public"]))
        compare([q["id"]+"."+str(i),side,q["players"][side],q["pace"],q["book"][side]],
                [t["id"],t["played"]["color"],t["engine"],t["details"]["pace"],t["details"]["book_enabled"]])
        if side in previous: compare(previous[side],[t["before"],t["random_before"]])
        previous[side] = [t["after"],t["random_after"]]
        require(0<=t["ticket_us"]<=t["submit_us"]<=t["think_us"]<=t["commit_us"],"Invalid timers")
        compare(len(t["played"]["choices"]),len(t["answers_us"]))
        require(all(t["commit_us"]<=u for u in t["answers_us"]),"Reply before commit")
        compare(sorted(t["answers_us"]),t["answers_us"])
        board = t["settled"]
        compare([t["played"]["next"],t["played"]["winner"]],
                [board["current_turn"],board["battle"]["result"]])
    require(board["battle"]["over"] or len(turns)==q["length"],"Early stop")
    return len(turns)


def run(godot,script,jobs,folder):
    save(folder/"in.json",jobs)
    output = folder/"out.json"
    cmd = [godot,"--headless","--path",".","--log-file",folder/"godot.log","--script",script,
           "--","play",folder/"in.json",output]
    log = folder/"console.log"
    limit = time.monotonic()+40+10*sum(t["length"] for t in jobs)
    with log.open("w") as stream, subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT) as child:
        while True:
            pid,status,usage = os.wait4(child.pid,os.WNOHANG)
            if pid:
                child.returncode = os.waitstatus_to_exitcode(status)
                break
            if time.monotonic()>limit:
                child.terminate()
                raise TimeoutError(folder)
            time.sleep(.1)
    lines = log.read_text()
    bad = [s for s in lines.splitlines() if any(w in s for w in ("ERROR","leaked","INVALID "))
           and 'Condition "ret != noErr"' not in s]
    require(child.returncode==0 and not bad and output.exists(),str(bad[:5])+lines[-500:])
    return usage.ru_maxrss


def batch(out,tag,jobs,*,godot=None):
    require(jobs and len(jobs)==len({q["id"] for q in jobs}),"Missing or duplicate request")
    teams = {v for q in jobs for v in q["players"].values()}
    engine = "duel" if len(teams)>1 else next(iter(teams))
    script = out/(engine+".gd")
    folder = out/tag
    new = godot and not folder.exists()
    if new:
        dest = folder
        folder = Path(mkdtemp(dir=out,prefix=tag+".pending-"))
        print("Playing",tag,len(jobs),flush=True)
        rss = run(godot,script,jobs,folder)
    else:
        rss = read(folder/"receipt.json")["rss"]
    compare(jobs,read(folder/"in.json"))
    records = integers(read(folder/"out.json"))
    compare(len(jobs),len(records))
    require(rss>0,"Missing peak memory")
    lengths = [observation(q,r) for q,r in zip(jobs,records)]
    # Preserve the original wall interval. A long unaccounted gap merits
    # investigation even when every submitted move reports a short wait.
    if new:
        wall = ((folder/"out.json").stat().st_mtime_ns-(folder/"in.json").stat().st_mtime_ns)//1000
    else:
        wall = read(folder/"receipt.json")["wall_us"]
    waits = sum(t["commit_us"] for r in records for t in r["turns"])
    receipt = dict(arena=digest(out/"arena.json"),engine=engine,jobs=sha(jobs),answers=sha(records),
                   lengths=lengths,rss=rss,wall_us=wall,wait_us=waits,gap_us=wall-waits)
    if new:
        save(folder/"receipt.json",receipt)
        folder.rename(dest)
        folder = dest
        print(tag,"actions",sum(lengths),"last",records[-1]["turns"][-1]["settled"]["battle"],flush=True)
    compare(receipt,read(folder/"receipt.json"))
    return receipt,records

"""Time isolated improvements with the original worker ticket and public board."""
from collections import Counter
from pathlib import Path
import shutil

from build_dupre_book import players
from build_dupre_engine import checked
from check_dupre_native import compare
from check_dupre_reuse import ARCHIVE, PLAN, selected
from compare_dupre_reuse import ARCHIVE as WORK
from dupre_book_play import args_of, arguments, tasks
from dupre_opening_trial import prepare, verify_player
from dupre_raise_observer import monitor
from dupre_supplement import digest, read, require, save, sha
from run_dupre_extended_depth import panel
from time_dupre_extended_depth import MODES, TOOL, batch

HERE = Path(__file__)


def controlled(baseline):
    boards = panel(baseline)["packed"]
    compare(24,len(boards))
    return boards


def schedule(boards,arms):
    # Each block includes all the players in both modes, one request per board.
    keys = list(boards)
    orders = [(arm,mode) for mode in MODES for arm in arms]
    for i in range(3):
        order = keys[7*i:]+keys[:7*i]
        if i==1: order.reverse()
        for j in range(6):
            offset = (j+2*i)%len(orders)
            player = orders[offset:]+orders[:offset]
            if i==1: player.reverse()
            group = order[j*4:(j+1)*4]
            label = "round"+str(i+1)+"-"+str(j+1)
            for arm,mode in player:
                jobs = tasks({k:boards[k] for k in group},dict(depth=7))
                for job in jobs:
                    job.update(context=dict(seed=23017),length=1,white=False,black=False)
                    compare([7000,-1],[job["ms"],job["work"]])
                yield arm,mode,label,jobs


def stage(boards,book,builds,limits,out,preparing=None):
    engines = selected(book,builds)
    lock = read(ARCHIVE)
    compare(lock,read(limits/ARCHIVE.name))
    compare([digest(WORK),digest(PLAN)],[lock["source"],lock["plan"]])
    require(engines.keys()==lock["arms"].keys(),"Candidates changed")
    marks,tools = {},{}
    if preparing: out.mkdir()
    for arm in engines:
        if arm=="prior": engine = players(book)[0]
        else:
            folder = limits/arm
            src = folder/"src"
            if preparing and not src.exists(): shutil.copytree(builds/arm/"src",src)
            engine = folder/"worker"
            compare(lock["arms"][arm]["worker"],checked(engine,src))
            require(not any(v["lost"] for v in lock["arms"][arm]["differences"].values()),
                    "New exposure under interruption for "+arm)
        work = out/arm/"seven"
        if preparing:
            work.parent.mkdir()
            prepare(*preparing,book,engine,work)
        marks[arm] = sha(verify_player(work,engine))
        for mode in MODES:
            script = work/(mode+".gd")
            compare(1,(work/mode/"ordered/ticket.gd").read_text().count("const MAX_DEPTH := 7\n"))
            code = monitor(work,mode,bool(preparing))
            if preparing: script.write_text(code)
            compare(code,script.read_text())
            tools[arm+"/"+mode] = sha(code.replace(str(work),"<stage>"))
    stamp = dict(stages=marks,monitors=tools,schedule=sha(list(schedule(boards,marks))),
                 method=digest(HERE),runner=digest(TOOL),limits=digest(ARCHIVE))
    if preparing: save(out/"clock.json",stamp)
    compare(stamp,read(out/"clock.json"))
    return stamp


def play(godot,base,package,book,direct,out,builds,baseline,limits):
    boards = controlled(baseline)
    pre = None if out.exists() else (godot,base,package)
    info = stage(boards,book,builds,limits,out,pre)
    records = {}
    for arm,mode,label,jobs in schedule(boards,info["stages"]):
        key = "/".join((arm,mode,label))
        require(key not in records,"Duplicate block")
        records[key],rows = batch(out/arm,"seven",mode,label,jobs,godot)
        turns = [r["turns"][0] for r in rows]
        print(key,dict(Counter(t["details"]["depth"] for t in turns)),max(t["commit_us"] for t in turns),
              sum(t["actual"]=="emergency" for t in turns),flush=True)
    compare(info,stage(boards,book,builds,limits,out))
    stamp = dict(header=info,marks=records)
    if not (out/"complete.json").exists(): save(out/"complete.json",stamp)
    compare(stamp,read(out/"complete.json"))
    return sha(stamp)


if __name__=="__main__":
    cli = arguments(__doc__)
    keys = ("builds","baseline","limits")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(play(*args_of(args),*(getattr(args,k).resolve() for k in keys)))

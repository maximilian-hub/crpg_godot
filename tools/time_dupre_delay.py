"""Time every defense attempt from the games with both desktop controllers."""
from collections import Counter
from pathlib import Path

from check_dupre_delay import LAST as QUALIFIED, ROOT, verified
from check_dupre_native import compare
from dupre_book_play import arguments,args_of,tasks
from dupre_pair_trial import confirm,stage
from dupre_raise_observer import monitor
from dupre_supplement import digest,read,require,save,sha
from time_dupre_extended_depth import MODES,PATCH,batch

ARCHIVE = ROOT/"delay-clock.json"
PLAYERS = ("control","defense")


def cases(review):
    report = read(QUALIFIED)
    compare(report,read(review/QUALIFIED.name))
    study = read(review/"games.json")
    compare(report["inputs"],sha(study))
    boards,marks = {},{}
    for k,t in study.items():
        query = t["query"]
        n = query["id"]
        compare(n,report["attempts"][k]["query"])
        info = report["distinct"][n]
        if not info["work"]: continue
        p = query["position"]
        label = sha(p)
        compare(p,boards.setdefault(label,p))
        marks.setdefault(label,{})[k] = info["proved"]
    require(boards,"No attempt to time")
    return boards,marks


def schedule(boards):
    keys = list(boards)
    for cycle in range(2):
        for i in range(0,len(keys),6):
            group = keys[i:i+6]
            if cycle: group.reverse()
            jobs = tasks({k:boards[k] for k in group},dict(depth=20))
            for q in jobs:
                q.update(context=dict(seed=23017),length=1,white=False,black=False)
                compare([7000,-1],[q["ms"],q["work"]])
            tag = f"round{cycle+1}-{i//6+1}"
            paces = MODES[::-1] if (i//6+cycle)%2 else MODES
            for mode in paces:
                order = PLAYERS[::-1] if (i//6+cycle+MODES.index(mode))%2 else PLAYERS
                for arm in order:
                    yield arm,mode,tag,jobs


def configure(book,direct,source,previous,trial,out,boards,preparing=None):
    version = verified(book,previous,trial)
    compare(read(QUALIFIED)["version"],version)
    if preparing: out.mkdir()
    drivers,builds = {},{}
    for name,build in zip(PLAYERS,(previous,trial)):
        folder = out/name/"twenty"
        if preparing:
            folder.parent.mkdir()
            stage(*preparing,book,build,folder,[PATCH])
        builds[name] = sha(confirm(source,folder,direct,build,[PATCH]))
        for mode in MODES:
            program = folder/(mode+".gd")
            code = monitor(folder,mode,bool(preparing))
            if preparing: program.write_text(code)
            compare(code,program.read_text())
            drivers[name+"/"+mode] = sha(code.replace(str(folder),"<base>"))
    for mode in MODES:
        compare(*(drivers[arm+"/"+mode] for arm in PLAYERS))
    header = dict(version=version,builds=builds,drivers=drivers,study=digest(QUALIFIED),
                  script=digest(Path(__file__)),schedule=sha(list(schedule(boards))))
    if preparing: save(out/"config.json",header)
    compare(header,read(out/"config.json"))
    return header


def collect(boards,out,godot=None):
    stamps,items = {},{}
    for arm,mode,tag,jobs in schedule(boards):
        name = "/".join((arm,mode,tag))
        require(name not in stamps,"Repeated block")
        stamps[name],rows = batch(out/arm,"twenty",mode,tag,jobs,godot)
        for q,r in zip(jobs,rows):
            k = name+"/"+q["id"]
            t, = r["turns"]
            items[k] = (arm,mode,q["id"],t)
        if godot:
            turns = [r["turns"][0] for r in rows]
            print(name,Counter(t["forecast"].get("verification","") for t in turns),
                  sum(t["commit_us"] for t in turns),flush=True)
    compare(8*len(boards),len(items))
    return stamps,items


def play(godot,base,package,book,direct,out,source,previous,trial,review):
    boards,marks = cases(review)
    print("Distinct",len(boards),flush=True)
    params = book,direct,source,previous,trial,out,boards
    header = configure(*params,None if out.exists() else (godot,base,package))
    stamps,_ = collect(boards,out,godot)
    compare(header,configure(*params))
    seal = dict(header=header,marks=marks,blocks=stamps)
    path = out/"complete.json"
    if not path.exists(): save(path,seal)
    compare(seal,read(path))
    print(sha(seal),flush=True)


if __name__=="__main__":
    cli = arguments(__doc__)
    keys = ("source","previous","trial","review")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    play(*args_of(args),*(getattr(args,k).resolve() for k in keys))

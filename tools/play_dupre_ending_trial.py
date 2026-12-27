"""Time the Classic lookup on real controllers. Demand each longest win in both orientations."""
from pathlib import Path
from collections import Counter

from build_dupre_book import players
from build_dupre_ending_trial import PLAN,layout
from check_dupre_ending_stops import ARCHIVE as CUT
from check_dupre_ending_trial import ARCHIVE as TESTED
from check_dupre_endings import ARCHIVE as RULES,decode,scan,table,verified
from check_dupre_native import compare
from dupre_book_play import args_of,arguments,tasks
from dupre_opening_trial import prepare,verify_player
from dupre_pair_trial import MODULE,confirm,stage
from dupre_raise_observer import monitor
from dupre_supplement import digest,read,require,save,sha
from run_dupre_native_worker import run
from run_dupre_wraith_targets import integers
from time_dupre_extended_depth import MODES

DRIVER = Path(__file__)
PREVIOUS = "original"
LOOKUP = "lookup"


def trials(book,source):
    known = verified(book,source)
    cases = list(scan(table(source/"classic.bin"),known))
    compare(read(RULES)["jobs"],sha(cases))
    first = {v["id"]:v["position"] for v in cases}
    records = {}
    for family,s in known["table"]["summary"].items():
        if family=="bare": continue
        d,key = max((abs(v[n]),v["examples"][i]) for v in s.values() for i,n in enumerate(("maximum","minimum")))
        for flip in (False,True):
            records[family+(".black" if flip else ".white")] = (decode(key,flip),d)
    return first,records


def jobs(boards):
    items = tasks({k:p for k,(p,n) in boards.items()},dict(depth=7))
    for q in items:
        q.update(length=boards[q["id"]][1],white=False,black=False,context=dict(seed=23017))
        compare([7000,-1],[q["ms"],q["work"]])
    return items


def schedule(book,source):
    singles,starts = trials(book,source)
    controls = {k:(p,1) for k,(p,n) in starts.items() if k.split(".")[0] in ("pawn","rook")}
    for mode in MODES:
        for n in range(3):
            arms = (LOOKUP,PREVIOUS) if (n+MODES.index(mode))%2 else (PREVIOUS,LOOKUP)
            for arm in arms:
                samples = dict(reversed(list(controls.items()))) if n==1 else controls
                yield arm,mode,"probe"+str(n),jobs(samples)
        samples = list(singles.items())
        if mode==MODES[1]: samples.reverse()
        for n in range(0,len(samples),32):
            yield LOOKUP,mode,"sample"+str(n),jobs({k:(p,1) for k,p in samples[n:n+32]})
        for k,v in starts.items():
            yield LOOKUP,mode,"finish-"+k,jobs({k:v})


def setup(book,direct,trial,source,original,out,preparing=None):
    version = layout(trial,book)
    compare(read(TESTED)["trial"],version)
    compare(read(CUT)["player"],digest(TESTED))
    engine = players(book)[0]
    if preparing:
        out.mkdir()
        prepare(*preparing,book,engine,out/PREVIOUS)
        stage(*preparing,book,trial,out/LOOKUP,[])
    control = verify_player(out/PREVIOUS,engine)
    trial_info = confirm(original,out/LOOKUP,direct,trial,[])
    scripts = {}
    for player in (PREVIOUS,LOOKUP):
        for mode in MODES:
            root = out/player
            text = monitor(root,mode,bool(preparing))
            path = root/(mode+".gd")
            if preparing: path.write_text(text)
            compare(text,path.read_text())
            scripts[player+"/"+mode] = sha(text.replace(str(root),"<root>"))
    batches = list(schedule(book,source))
    info = dict(build=version,driver=digest(DRIVER),plan=digest(PLAN),staging=digest(MODULE),
                control=sha(control),trial=sha(trial_info),jobs=sha(batches),controllers=scripts,guard=digest(CUT))
    if preparing: save(out/"setup.json",info)
    compare(info,read(out/"setup.json"))
    return info,batches


def collect(out,arm,mode,tag,items,godot=None):
    root = out/arm
    stage = root/mode
    path = stage/tag
    if godot and not path.exists():
        rows,rss = run(godot,stage,stage,tag,str(root/(mode+".gd")),items)
        save(path/"record.json",dict(tasks=sha(items),rows=sha(rows),rss=rss))
    compare(items,read(path/"in.json"))
    raw = read(path/"out.json")
    mark = read(path/"record.json")
    compare([sha(items),sha(raw)],[mark["tasks"],mark["rows"]])
    require(mark["rss"]>0,"Missing footprint")
    compare([v["id"] for v in items],[r["id"] for r in raw])
    rows = integers(raw)
    for q,r in zip(items,rows):
        turns = r["turns"]
        compare([q["id"]+"."+str(i) for i in range(q["length"])],[t["id"] for t in turns])
        for t in turns:
            compare([False,mode],[t["details"]["book_enabled"],t["details"]["pace"]])
            compare(arm==LOOKUP,t["forecast"].get("verification")=="tablebase")
        if tag.startswith("finish-"): require(turns[-1]["settled"]["battle"]["over"],"Missed conversion")
    return mark,rows


def play(godot,base,package,book,direct,out,source,trial,original):
    args = book,direct,trial,source,original,out
    header,suite = setup(*args,None if out.exists() else (godot,base,package))
    marks = {}
    for arm,mode,tag,items in suite:
        label = "/".join((arm,mode,tag))
        marks[label],rows = collect(out,arm,mode,tag,items,godot)
        turns = [t for g in rows for t in g["turns"]]
        print(label,len(turns),Counter(t["actual"] for t in turns),max(t["commit_us"] for t in turns),flush=True)
    compare(header,setup(*args)[0])
    full = dict(header=header,marks=marks)
    if not (out/"complete.json").exists(): save(out/"complete.json",full)
    compare(read(out/"complete.json"),full)
    return sha(full)


if __name__=="__main__":
    cli = arguments(__doc__)
    paths = ("source","trial","original")
    for k in paths: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(play(*args_of(args),*(getattr(args,k).resolve() for k in paths)))

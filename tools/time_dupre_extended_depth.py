"""Real seven-second desktop decisions at seven and twenty plies, with no book."""
from pathlib import Path
from collections import Counter

from build_dupre_book import players
from build_dupre_horizon import ROOT, layout
from check_dupre_horizon import ARCHIVE as LIMITS
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as PAIRS
from dupre_book_play import args_of,arguments,tasks
from dupre_opening_trial import prepare,verify_player
from dupre_pair_trial import MODULE,stage,confirm
from dupre_raise_observer import monitor
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore,series
from run_dupre_extended_depth import panel
from run_dupre_native_worker import run
from run_dupre_wraith_targets import integers

PLAN = ROOT/"timed-plan.json"
PATCH = ROOT/"twenty.patch"
TOOL = Path(__file__)
CAPS = dict(seven=7,twenty=20)
MODES = ("maximum","balanced")
BLOCK = 8


def positions(baseline,book,direct,source):
    cases = panel(baseline)
    cases.pop("unsupported")
    cases["unfinished"] = {}
    seal,jobs = series(book,direct,source)
    compare(read(PAIRS)["series"],seal)
    for k,task in jobs.items():
        info = seal["games"][k]
        if info["last"]["over"]: continue
        _,turns = restore(source,k,task)
        cases["unfinished"][k] = turns[-1]["settled"]
    compare([24,8,8,17],[len(x) for x in cases.values()])
    boards = {k:p for b in cases.values() for k,p in b.items()}
    compare(57,len(boards))
    return {k:kind for kind,b in cases.items() for k in b},boards


def schedule(boards):
    keys = list(boards)
    arms = [("seven","maximum"),("twenty","maximum"),("twenty","balanced"),("seven","balanced")]
    for cycle in range(3):
        cut = cycle*17 % len(keys)
        order = keys[cut:]+keys[:cut]
        if cycle==1: order.reverse()
        for group,start in enumerate(range(0,len(order),BLOCK)):
            selected = order[start:start+BLOCK]
            offset = (group+cycle)%len(arms)
            block = arms[offset:]+arms[:offset]
            if (group+cycle)%2: block.reverse()
            tag = "round"+str(cycle+1)+"-"+str(group+1)
            for arm,mode in block:
                jobs = tasks({k:boards[k] for k in selected},dict(depth=CAPS[arm]))
                for job in jobs:
                    job.update(context=dict(seed=23017),length=1,white=False,black=False)
                    compare([7000,-1],[job["ms"],job["work"]])
                yield arm,mode,tag,jobs


def stage_all(boards,book,direct,trial,source,out,preparing=None,plan=PLAN):
    capacity = layout(trial,book)
    compare(capacity,read(LIMITS)["build"])
    if preparing:
        out.mkdir()
        prepare(*preparing,book,players(book)[0],out/"seven")
        stage(*preparing,book,trial,out/"twenty",[PATCH])
    standard = verify_player(out/"seven",players(book)[0])
    revised = confirm(source,out/"twenty",direct,trial,[PATCH])
    driver = {}
    for arm,n in CAPS.items():
        folder = out/arm
        for mode in MODES:
            ticket = folder/mode/"ordered/ticket.gd"
            compare(1,ticket.read_text().count("const MAX_DEPTH := "+str(n)+"\n"))
            code = monitor(folder,mode,bool(preparing))
            script = folder/(mode+".gd")
            if preparing: script.write_text(code)
            compare(code,script.read_text())
            driver[arm+"/"+mode] = sha(code.replace(str(folder),"<stage>"))
    stamp = dict(original=sha(standard),extended=sha(revised),driver=driver,
                 jobs=sha(list(schedule(boards))),plan=digest(plan),games=digest(PAIRS),trial=capacity,
                 tool=digest(TOOL),patch=digest(PATCH),stage=digest(MODULE))
    if preparing: save(out/"clock.json",stamp)
    compare(stamp,read(out/"clock.json"))
    return stamp


def batch(out,arm,mode,label,jobs,godot=None):
    root = out/arm
    folder = root/mode
    path = folder/label
    if godot and not path.exists():
        print(arm,mode,label,len(jobs),flush=True)
        rows,rss = run(godot,folder,folder,label,str(root/(mode+".gd")),jobs)
        save(path/"checked.json",dict(jobs=sha(jobs),answer=sha(rows),rss=rss))
    compare(jobs,read(path/"in.json"))
    rows = read(path/"out.json")
    compare([q["id"] for q in jobs],[r["id"] for r in rows])
    record = read(path/"checked.json")
    compare([sha(jobs),sha(rows)],[record["jobs"],record["answer"]])
    require(record["rss"]>0,"Missing memory measurement")
    for q,r in zip(jobs,rows):
        t, = r["turns"]
        compare(q["id"]+".0",t["id"])
        compare([False,mode,CAPS[arm]],[t["details"][k] for k in ("book_enabled","pace","depth_cap")])
    return record,integers(rows)


def measure(godot,base,package,book,direct,out,trial,source,boards,plan):
    pre = None if out.exists() else (godot,base,package)
    header = stage_all(boards,book,direct,trial,source,out,pre,plan)
    marks = {}
    for arm,mode,label,jobs in schedule(boards):
        name = "/".join((arm,mode,label))
        require(name not in marks,"Repeated block")
        marks[name],rows = batch(out,arm,mode,label,jobs,godot)
        turns = [r["turns"][0] for r in rows]
        print(name,dict(Counter(t["details"]["depth"] for t in turns)),max(t["commit_us"] for t in turns),
              sum(t["actual"]=="emergency" for t in turns),flush=True)
    compare(header,stage_all(boards,book,direct,trial,source,out,plan=plan))
    final = dict(header=header,marks=marks)
    if not (out/"complete.json").exists(): save(out/"complete.json",final)
    compare(final,read(out/"complete.json"))
    return sha(final)


def play(godot,base,package,book,direct,out,trial,baseline,source):
    _,boards = positions(baseline,book,direct,source)
    return measure(godot,base,package,book,direct,out,trial,source,boards,PLAN)


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("trial","baseline","source"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(play(*args_of(args),args.trial.resolve(),args.baseline.resolve(),args.source.resolve()))

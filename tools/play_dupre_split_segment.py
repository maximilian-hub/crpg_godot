"""Measure whether both players actually play through the disputed Slime escape."""
from pathlib import Path

from build_dupre_book import players
from check_dupre_flight import ARCHIVE as POLICY,move,reflected
from check_dupre_native import compare
from check_dupre_pairs import ARCHIVE as GAMES
from check_dupre_split_escape import ARCHIVE as PROOF, FIRST, FOCUS
from dupre_book_play import STEPS,args_of,arguments,tasks
from dupre_engine_cases import resource
import dupre_flight as flight
from dupre_opening_trial import prepare,verify_player
from dupre_pair_trial import MODULE,confirm,stage
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,require,save,sha
from play_dupre_pairs import restore
from run_dupre_native_worker import run
from run_dupre_wraith_targets import integers
from time_dupre_extended_depth import MODES

PLAN = flight.ROOT/"search.json"
ARCHIVE = flight.ROOT/"segment.json"
TOOL = Path(__file__)
LENGTH = 24
ARMS = ("prior","flight")


def panel(source):
    task, = read(source/FOCUS/"in.json")
    info,turns = restore(source,FOCUS,task)
    compare(read(GAMES)["series"]["games"][FOCUS],info)
    p = turns[FIRST-2]["settled"]
    compare(read(PROOF)["initial"],sha(p))
    case = move(p,"original",(2,0),(3,0))
    return {v["id"]:v["position"] for v in (case,reflected(case))}


def schedule(roots):
    # Reverse order in the second orientation. Each pair uses the
    # identical game state, time limit and controller seed.
    for i,(k,p) in enumerate(roots.items()):
        q, = tasks({k:p},dict(depth=7))
        q.update(white=False,black=False,length=LENGTH,context=dict(seed=23017))
        compare([7000,-1],[q["ms"],q["work"]])
        for j,pace in enumerate(MODES[::1 if i==0 else -1]):
            for arm in ARMS[::1 if not (i+j)%2 else -1]:
                yield arm,pace,q


def observer(folder,pace,adjust,writing):
    player = folder/pace/"player.gd"
    code = player.read_text()
    if adjust:
        code = substitute(code,"var expected = Policy.policy_option(step.state, step.choice)",
                          "var expected = Response.forecast(step.state, step.choice)")
        code += '\nconst Response := preload("'+resource(flight.POLICY)+'")\n'
    src = folder/("player-"+pace+".gd")
    driver = folder/("observe-"+pace+".gd")
    script = folder/(pace+".gd")
    body = substitute((folder/pace/"observer.gd").read_text(),str(player),str(src))
    main = substitute(STEPS.read_text(),"<player>",str(driver))
    for p,text in ((src,code),(driver,body),(script,main)):
        if writing: p.write_text(text)
        compare(text,p.read_text())
    return sha([t.replace(str(folder),"<stage>") for t in (code,body,main)])


def setup(book,direct,source,trial,out,prepare_args=None):
    original = players(book)[0]
    version = flight.verified(book,trial)
    compare(read(POLICY)["version"],version)
    roots = panel(source)
    if prepare_args:
        out.mkdir()
        prepare(*prepare_args,book,original,out/"prior")
        stage(*prepare_args,book,trial,out/"flight",[flight.PATCH])
    old = verify_player(out/"prior",original)
    new = confirm(source,out/"flight",direct,trial,[flight.PATCH])
    scripts = {a+"/"+m:observer(out/a,m,a=="flight",bool(prepare_args)) for a in ARMS for m in MODES}
    jobs = list(schedule(roots))
    record = dict(prior=sha(old),flight=sha(new),policy=digest(POLICY),source=digest(PROOF),
                  version=version,method=digest(TOOL),stage=digest(MODULE),plan=digest(PLAN),
                  questions=sha(jobs),scripts=scripts)
    if prepare_args: save(out/"segment.json",record)
    compare(read(out/"segment.json"),record)
    return record,jobs


def episode(out,arm,pace,job,godot=None):
    tag = job["id"]
    stage = out/arm
    runner = stage/pace
    target = runner/tag
    if godot and not target.exists():
        print("Segment",tag,pace,arm,flush=True)
        batch,rss = run(godot,runner,runner,tag,str(stage/(pace+".gd")),[job])
        save(target/"stamp.json",dict(task=sha(job),game=sha(batch),rss=rss))
    compare([job],read(target/"in.json"))
    batch = read(target/"out.json")
    stamp = read(target/"stamp.json")
    compare([sha(job),sha(batch)],[stamp["task"],stamp["game"]])
    r, = integers(batch)
    compare(tag,r["id"])
    turns = r["turns"]
    require(0<len(turns)<=job["length"] and stamp["rss"]>0,"Incomplete segment")
    for i,t in enumerate(turns):
        d = t["details"]
        compare([tag+"."+str(i),False,pace,7],[t["id"],d["book_enabled"],d["pace"],d["depth_cap"]])
        over = t["settled"]["battle"]["over"]
        if i+1<len(turns): require(not over,"Continued after win")
        else: require(over or len(turns)==job["length"],"Unexpected game end")
    return stamp,turns


def play(godot,base,package,book,direct,out,source,trial):
    args = book,direct,source,trial,out
    state,jobs = setup(*args,None if out.exists() else (godot,base,package))
    records = []
    for a,m,q in jobs:
        stamp,turns = episode(out,a,m,q,godot)
        records.append(stamp)
        print(q["id"],a,m,len(turns),turns[-1]["settled"]["battle"]["result"],
              max(t["commit_us"] for t in turns),flush=True)
    compare((state,jobs),setup(*args))
    complete = dict(state=sha(state),games=records)
    if not (out/"finished.json").exists(): save(out/"finished.json",complete)
    compare(complete,read(out/"finished.json"))
    return sha(complete)


if __name__=="__main__":
    cli = arguments(__doc__)
    for k in ("source","trial"): cli.add_argument("--"+k,required=True,type=Path)
    args = cli.parse_args()
    print(play(*args_of(args),args.source.resolve(),args.trial.resolve()))

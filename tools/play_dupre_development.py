"""Replay every opening condition through both buffered players from the initial setups."""
from pathlib import Path

from build_dupre_book import players
from build_dupre_development import ROOT, engines
from check_dupre_native import compare
from dupre_book_play import args_of, arguments, tasks
from dupre_opening_trial import prepare, verify_player
from dupre_raise_observer import monitor, reactions, stamp
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_worker import run
from run_dupre_wraith_display import state
from run_dupre_wraith_targets import integers
from time_dupre_book import identity
from time_dupre_book_games import PLAN as MIRRORS, schedule

PLAN = ROOT/"sequences.json"
ARCHIVE = ROOT/"sequences-checked.json"
CHALLENGE = ROOT/"challenge-results.json"
ARMS = tuple(read(PLAN)["arms"])


def setup(book,direct,trials,out,pre=None):
    earlier = read(CHALLENGE)
    parent,_,record = players(book)
    compare(earlier["player"],record)
    tested = engines(trials,book)
    players_by_arm = dict(prior=parent,bishop=tested["bishop"])
    compare(list(ARMS),list(players_by_arm))
    if pre: out.mkdir()
    actual,meta,jobs = {},{},{}
    for arm,engine in players_by_arm.items():
        root = out/arm
        if pre: prepare(*pre,book,engine,root)
        cfg = verify_player(root,engine)
        status,positions = identity(root,cfg,direct)
        for pace in cfg:
            program = monitor(root,pace,bool(pre))
            path = root/(pace+".gd")
            if pre: path.write_text(program)
            compare(program,path.read_text())
            status[pace] = sha(program.replace(str(root),"<player>"))
        meta[arm] = status
        spec = read(MIRRORS)
        for label,pace,enabled,seed,a,b,g in schedule(spec):
            start = positions[a+"."+b+".start"]
            q, = tasks({label:start},cfg[pace])
            q.update(white=enabled,black=enabled,length=spec["length"],context=dict(seed=seed))
            compare([7000,-1],[q["ms"],q["work"]])
            entry = dict(group=g,pace=pace,enabled=enabled,seed=seed,white=a,black=b,start=start)
            compare(q,jobs.setdefault(label,q))
            compare(entry,actual.setdefault(label,entry))
    compare([38,16],[len(jobs),spec["length"]])
    header = dict(version=meta,script=digest(Path(__file__)),plan=digest(PLAN),schedule=digest(MIRRORS),
                  comparison=digest(CHALLENGE),trials=sha(read(trials/"builds.json")),
                  observer=stamp(),tasks=sha(jobs),cases=sha(actual))
    seal = out/"schedule.json"
    if pre: save(seal,header)
    compare(header,read(seal))
    return header,jobs,actual


def order(labels):
    for i,k in enumerate(labels):
        for arm in ARMS[::1 if i%2==0 else -1]: yield k,arm


def episode(out,arm,q,info,godot=None):
    label = q["id"]
    mode = info["pace"]
    root = out/arm
    folder = root/mode
    dest = folder/label
    if godot and not dest.exists():
        print("Playing",arm,label,flush=True)
        rows,rss = run(godot,folder,folder,label,str(root/(mode+".gd")),[q])
        save(dest/"checked.json",dict(request=sha(q),answers=sha(rows),rss=rss))
    compare([q],read(dest/"in.json"))
    raw = read(dest/"out.json")
    receipt = read(dest/"checked.json")
    compare([receipt["request"],receipt["answers"]],[sha(q),sha(raw)])
    group, = integers(raw)
    compare(label,group["id"])
    turns = group["turns"]
    require(receipt["rss"]>0 and 0<len(turns)<=q["length"],"Missing game")
    p = q["position"]
    for j,t in enumerate(turns):
        require(not p["battle"]["over"],"Continued after game end")
        compare(state(p),state(t["public"]))
        compare([label+"."+str(j),7,q[p["current_turn"]],mode,p["current_turn"]],
                [t["id"],t["details"]["depth_cap"],t["details"]["book_enabled"],
                 t["details"]["pace"],t["played"]["color"]])
        reactions(t)
        p = t["settled"]
    require(len(turns)==q["length"] or p["battle"]["over"],"Truncated game")
    return receipt,dict(info,turns=turns)


def series(book,direct,trials,out,pre=None):
    header,jobs,info = setup(book,direct,trials,out,pre if pre and not out.exists() else None)
    records = {k:{} for k in ARMS}
    checks = {}
    for k,arm in order(jobs):
        receipt,game = episode(out,arm,jobs[k],info[k],pre[0] if pre else None)
        checks[arm+"/"+k] = receipt
        records[arm][k] = game
        if pre:
            print(arm,k,len(game["turns"]),max(v["commit_us"] for v in game["turns"]),flush=True)
    if pre: compare(header,setup(book,direct,trials,out)[0])
    result = dict(schedule=sha(header),games=checks)
    seal = out/"complete.json"
    if pre and not seal.exists(): save(seal,result)
    compare(result,read(seal))
    return result,records


if __name__=="__main__":
    cli = arguments(__doc__)
    cli.add_argument("--trials",type=Path,required=True)
    cli.add_argument("--stage",action="store_true")
    args = cli.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    values = book,direct,args.trials.resolve(),out
    if args.stage: print(sha(setup(*values,None if out.exists() else (godot,base,package))[0]))
    else: print(sha(series(*values,(godot,base,package))[0]))

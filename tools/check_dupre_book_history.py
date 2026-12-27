"""Review only the original seven December games using reconstructed prior actions."""
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_handoff import ARCHIVE as LATE, driver, engine_version
from check_dupre_book_play import note, review, safety, summary
from check_dupre_book_preparation import stage
from check_dupre_native import compare
from dupre_book_play import args_of, arguments, launch, tasks
from dupre_pace import TARGETS
from dupre_repertoire import ROOT
from dupre_supplement import digest, move, read, require, save, sha
from dupre_wraith_wins import OPENING
from probe_dupre_deeper_transfer import inputs
from review_dupre_preview import collect
from run_dupre_native_worker import run
from run_dupre_wraith_targets import integers
from time_dupre_book_games import CLOCK, play as matches
from time_dupre_root_order import stamp
from time_dupre_transfer import seal

PLAN = ROOT/"recordings.json"
HISTORY = ROOT/"history.gd.in"
REPORT = ROOT/"recording-results.json"
RECORDS = Path("saved_matches/experimental_12_21")
MODE = "balanced"
DEFAULT = 90210


def describe(action):
    return {k:action[k] for k in ("color","piece_id","kind","from","target","path")}


def empty():
    return dict(active=False,family="",node_id=0,book_moves_played=0,own_actions_played=0,
                started_global_turn=0,deviated=False,exit_reason="not_started",last_observed_enemy_move="")


def schedule(raw,plan):
    ids = sorted(raw,key=lambda k:tuple(int(n) for n in k.split(".")))
    for i,k in enumerate(ids):
        frame = int(k.split(".")[1])
        if frame<=plan["limit"] or k in plan["extra"]:
            for enabled in [True,False][::1 if i%2 else -1]:
                yield ("on/" if enabled else "off/")+k,k,enabled,DEFAULT
    for n in plan["seeds"]:
        for k in ids:
            if int(k.split(".")[1])<=4:
                yield "seed"+str(n)+"/"+k,k,True,n


def panel(public,records):
    inputs(public)
    raw = read(public)
    # collect rejects every export outside the locked seven. No label,
    # future action, prompt choice or filename goes to the playing process.
    _,earlier,_ = collect(records,read(OPENING))
    compare(sorted(raw),sorted(earlier))
    choices = {k:describe(r[1]) for k,r in earlier.items()}
    history = {}
    by_game = {}
    for k in sorted(raw,key=lambda k:tuple(int(n) for n in k.split("."))):
        previous = by_game.setdefault(k.split(".")[0],[])
        history[k] = list(previous)
        previous.append(dict(position=raw[k],action=choices[k]))
    return raw,history,choices


def prefix_jobs(exam,history,cfg):
    result = []
    for label,k,enabled,seed in exam:
        if not enabled or not history[k]: continue
        prefix = history[k]
        trial, = tasks({label:prefix[0]["position"]},cfg)
        result.append(dict(trial,history=prefix,context=dict(seed=seed)))
    return result


def reconstruct(godot,out,exam,history,cfg):
    jobs = prefix_jobs(exam,history,cfg)
    folder = out/MODE/"prefix"
    if godot: launch(godot,out,MODE,"prefix",HISTORY,jobs)
    compare(jobs,read(folder/"in.json"))
    results = integers(read(folder/"out.json"))
    compare([v["id"] for v in jobs],[v["id"] for v in results])
    for e,r in zip(jobs,results):
        v = r["before"]
        require(len(r["seen"])==len(e["history"]) or not v["active"],"Omitted active history")
        compare(v["book_moves_played"],sum(t["matched"] for t in r["seen"]))
        for t in r["seen"]: compare(t["family"],v["family"])
    return {r["id"]:r for r in results}


def controls(godot,out,cfg,games):
    """Test that we recover actual sessions before using the method on older boards."""
    samples,expected = [],{}
    for k in ("balanced-classic-on","balanced-quarterly_initiative-on","balanced-necromancer-on",
              "balanced-wraith-on","more-classic-19"):
        game = games[k]
        p = game["start"]
        earlier = {"white":[],"black":[]}
        for i,t in enumerate(game["turns"]):
            label = k+"/"+str(i+1)
            past = earlier[t["played"]["color"]]
            if past:
                job, = tasks({label:past[0]["position"]},cfg)
                samples.append(dict(job,history=list(past),context=dict(seed=game["seed"])))
                expected[label] = [t["before"],t["random_before"]]
            past.append(dict(action=describe(t["played"]),position=p))
            p = t["settled"]
    if godot: launch(godot,out,MODE,"recover",HISTORY,samples)
    folder = out/MODE/"recover"
    compare(samples,read(folder/"in.json"))
    results = integers(read(folder/"out.json"))
    compare(list(expected),[r["id"] for r in results])
    for t in results: compare(expected[t["id"]],[t["before"],t["rng"]],t["id"])
    return dict(n=len(samples),cases=sha(samples),results=sha(results))


def play(godot,base,package,book,direct,source,public,records,out):
    engine,_,version = players(book)
    seal_info,series = matches(book,direct,source)
    compare(sha(seal_info),read(CLOCK)["seal"])
    raw,history,actions = panel(public,records)
    exam = list(schedule(raw,read(PLAN)))
    expected = read(LATE)["mark"]["stage"]["buffered"]
    if godot:
        cfg = stage(godot,base,package,engine,out,True)
        engine_version(out,cfg)
        (out/"restore.gd").write_text(driver(out/MODE))
    cfg = read(out/"builds.json")
    compare(expected,cfg)
    compare(cfg[MODE]["controller"],stamp(out/MODE/"ordered"))
    compare(cfg[MODE]["driver"],stamp(out/MODE))
    compare(driver(out/MODE),(out/"restore.gd").read_text())
    prior = controls(godot,out,cfg[MODE],series)
    prefixes = reconstruct(godot,out,exam,history,cfg[MODE])
    pool = []
    for label,k,enabled,seed in exam:
        context = dict(seed=seed,own_actions=[h["action"] for h in history[k]])
        state = empty()
        if label in prefixes:
            state = prefixes[label]["before"]
            context["rng_state"] = prefixes[label]["rng"]
        trial, = tasks({label:raw[k]},cfg[MODE])
        pool.append(dict(trial,context=context,before=state,black=enabled,white=False))
    games = {}
    for i in range(0,len(pool),24):
        label = "play"+str(i)
        folder = out/MODE
        jobs = pool[i:i+24]
        if godot:
            print(label,len(jobs),flush=True)
            run(godot,folder,folder,label,str(out/"restore.gd"),jobs)
        compare(jobs,read(folder/label/"in.json"))
        data = integers(read(folder/label/"out.json"))
        compare([v["id"] for v in jobs],[v["id"] for v in data])
        for j,t in zip(jobs,data):
            turn, = t["turns"]
            compare(j["before"],turn["before"])
            if "rng_state" in j["context"]: compare(j["context"]["rng_state"],turn["random_before"])
            games[j["id"]] = (j["position"],turn,TARGETS[MODE])
    compare(len(games),len(pool))
    header = dict(script=digest(Path(__file__)),player=version,study=digest(PLAN),history=digest(HISTORY),
                  records=digest(OPENING),public=sha(raw),release=digest(LATE),controls=digest(CLOCK),
                  replay=prior,seen=sha(prefixes),inputs=sha(pool),games=sha(games))
    seal(out,"observations",header,bool(godot))
    return header,games,exam,actions


def assess(godot,base,package,book,direct,source,public,records,out,reviewed):
    header,games,exam,actions = play(None,base,package,book,direct,source,public,records,out)
    reviewed.mkdir()
    verified = review(godot,players(book)[0],reviewed,games)
    facts,safe = safety(godot,reviewed,games)
    limit = read(PLAN)["limit"]
    failed = set()
    rows = {}
    for label,k,enabled,seed in exam:
        p,t,_ = games[label]
        compare(["black",MODE,enabled],[t["played"]["color"],t["details"]["pace"],t["details"]["book_enabled"]])
        group = (enabled,seed,k.split(".")[0])
        move_data = actions[k]
        result = note(t)
        agrees = describe(t["played"])==move_data
        frame = int(k.split(".")[1])
        path = group not in failed and frame<=limit
        rows[label] = dict(result,frame=frame,recorded=move(move_data),same=agrees,prior_match=path,
                           risks=facts[label],work=t["forecast"].get("resolutions"),before=t["before"]["book_moves_played"],
                           exit=t["after"]["exit_reason"],legal=t["forecast"].get("legal"))
        if not agrees: failed.add(group)
    groupings = {"on":[], "off":[], "extra":[]}
    for label,v in rows.items():
        group = label.split("/")[0]
        groupings[group if group in ("on","off") else "extra"].append(v)
    data = dict(header=header,verified=verified,safety=safe,cases=rows,
                stats={k:summary(r) for k,r in groupings.items()})
    save(reviewed/REPORT.name,data)
    print(data["stats"],safe)


if __name__=="__main__":
    # Reuse the opening controller's package and build options.
    parser = arguments(__doc__)
    parser.add_argument("--verify",type=Path)
    parser.add_argument("--public",type=Path,required=True)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--records",type=Path,default=RECORDS)
    args = parser.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    params = godot,base,package,book,direct,args.source.resolve(),args.public.resolve(),args.records.resolve(),out
    if args.verify: assess(*params,args.verify.resolve())
    else: print("Sealed",sha(play(*params)[0]))

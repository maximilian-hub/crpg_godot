"""Measure Wraith availability work in the original and memoized controllers."""
from pathlib import Path
from statistics import median
from math import ceil

from build_dupre_book import players
from check_dupre_native import compare
from dupre_book_play import ARCHIVE, args_of, arguments, configure, launch, tasks
from dupre_deeper import apply
from dupre_repertoire import ROOT
from dupre_supplement import digest, read, require, save, sha
from time_dupre_book import play as starts
from time_dupre_book_games import play as longer
from time_dupre_root_order import stamp

PATCH = ROOT/"availability.patch"
GRANT = ROOT/"grant.patch"
SCRIPT = ROOT/"preparation.gd.in"
REPORT = ROOT/"preparation.json"
OPERATIONS = {"old":"proposal.propose(cpu,brain,actions)","new":"subject.prepare_opening(proposal,actions)"}


def stage(godot,base,package,engine,out,improved):
    cfg = configure(godot,out,base,package,engine)
    compare(cfg,read(ARCHIVE)["staged"])
    if improved:
        for mode,info in cfg.items():
            folder = out/mode/"ordered"
            apply(folder,PATCH)
            apply(folder,GRANT)
            info["controller"] = stamp(folder)
            info["ticket"] = digest(folder/"ticket.gd")
        save(out/"builds.json",cfg)
    return cfg


def piece_order(previous,p):
    alive = {h["id"] for h in p["pieces"]}
    created = sorted(alive-set(previous),key=lambda k:int(k.split("_")[-1]))
    return [key for key in previous if key in alive]+created


def jobs(first,games):
    rows,expected = {},{}
    def record(k,p,t,actions):
        meta = t["details"]["book"]
        fresh = dict(t["before"])
        focus = k.startswith("starts/") and meta["reason"]=="wraith_king_pressure"
        context = dict(seed=90210,rng_state=t["random_before"],own_actions=list(actions))
        job, = tasks({k:p},dict(depth=7))
        rows[k] = dict(job,before=fresh,context=context,repeats=3 if focus else 1)
        expected[k] = {key:val for key,val in meta.items() if key not in ("hit","matched","prepare_us")}
        if expected[k].get("proposed"): expected[k]["reason"] = ""
    for pace,enabled,job,t in first:
        if enabled and pace=="balanced":
            record("starts/"+job["id"],job["position"],t,[])
    for k,g in games.items():
        if not g["enabled"]: continue
        p = g["start"]
        order = [h["id"] for h in p["pieces"]]
        previous = {"white":[],"black":[]}
        for i,t in enumerate(g["turns"]):
            move = t["played"]
            actions = previous[move["color"]]
            label = k+"/"+str(i+1)
            record(label,p,t,actions)
            order = piece_order(order,p)
            rows[label]["order"] = order
            actions.append(move)
            p = t["settled"]
    return list(rows.values()),expected


def summary(values):
    if not values: return dict(n=0)
    n = len(values)
    def sample(k):
        costs = sorted(v[k] for v in values)
        return dict(median=median(costs),p95=costs[ceil(n*.95)-1],maximum=max(costs),total=sum(costs))
    return dict(n=n,**{k:sample(k) for k in ("elapsed","cost","calls","scans")})


def compare_veto(expected,actual,entry):
    """Only a confirmed grant veto can precede another veto. Strict equality elsewhere."""
    k = entry["id"]
    if actual.get("reason")!="quarterly_free_grant":
        compare(expected,actual,k)
        return False
    compare(expected,dict(actual,reason=expected.get("reason")),k)
    p = entry["position"]
    require(p["global_turn_number"]%4==0 and any(h["type"]=="quarterly_initiative_king"
            and h["color"]==p["current_turn"] for h in p["pieces"]),"Wrong grant cycle")
    require(expected["reason"] and not expected["proposed"] and not expected["recovery"],"Lost a proposal")
    return True


def measure(godot,base,package,book,direct,out,first,source):
    engine,_,build = players(book)
    a,examples = starts(book,direct,first)
    b,games = longer(book,direct,source)
    batches,expected = jobs(examples,games)
    out.mkdir()
    cfg,drivers,observed,vetoes = {},{},{},{}
    for mode,op in OPERATIONS.items():
        folder = out/mode
        cfg[mode] = stage(godot,base,package,engine,folder,mode=="new")
        drivers[mode] = folder/"prepare.gd.in"
        drivers[mode].write_text(SCRIPT.read_text().replace("<evaluate>",op))
        observed[mode] = {}
    for step,i in enumerate(range(0,len(batches),48)):
        for mode in list(OPERATIONS)[::1 if step%2==0 else -1]:
            sub = batches[i:i+48]
            print(step,mode,len(sub),flush=True)
            observed_rows,_ = launch(godot,out/mode,"balanced","batch"+str(i),drivers[mode],sub)
            compare([j["id"] for j in sub],[v["id"] for v in observed_rows])
            for entry,trial in zip(sub,observed_rows):
                k = entry["id"]
                compare(entry["repeats"],len(trial["results"]))
                for j,r in enumerate(trial["results"]):
                    if mode=="old": compare(expected[k],r["choice"],k)
                    elif compare_veto(expected[k],r["choice"],entry):
                        vetoes[k+"#"+str(j)] = expected[k]["reason"]
                    if r["choice"]: compare(entry["context"]["rng_state"],r["before"])
                    observed[mode][k+"#"+str(j)] = r
    timing = {}
    for mode,rows in observed.items():
        timing[mode] = {}
        for key,choose in {
                "wraith_starts":lambda k,r:k.startswith("starts/") and r["calls"]>0,
                "remaining_starts":lambda k,r:k.startswith("starts/") and r["calls"]==0,
                "wraith_play":lambda k,r:not k.startswith("starts/") and r["calls"]>0,
                "grants":lambda k,r:k in vetoes,
                "remaining_play":lambda k,r:not k.startswith("starts/") and r["calls"]==0 and r["choice"] and k not in vetoes,
                "inactive":lambda k,r:not r["choice"]}.items():
            timing[mode][key] = summary([r for k,r in rows.items() if choose(k,r)])
    compare(len(observed["old"]),len(observed["new"]))
    for k,r in observed["old"].items():
        s = observed["new"][k]
        compare([r[t] for t in ("before","after","calls")],[s[t] for t in ("before","after","calls")],k)
        if r["calls"]==0 and k not in vetoes: compare(r["scans"],s["scans"])
        require(r["scans"]>=s["scans"],"Increased number of scans")
    return dict(player=build,tool=digest(Path(__file__)),script=digest(SCRIPT),patch=digest(PATCH),grant=digest(GRANT),
                vetoes=vetoes,slow={k:{arm:data[k]["elapsed"] for arm,data in observed.items()}
                                    for k,r in observed["new"].items() if r["elapsed"]>=50000},
                starts=sha(a),games=sha(b),staged=cfg,examples=len(batches),samples=len(observed["new"]),
                inputs=sha(batches),proposals=sha(expected),observed=sha(observed),timing=timing)


if __name__=="__main__":
    parser = arguments(__doc__)
    for name in ("first","source"): parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    result = measure(*args_of(args),args.first.resolve(),args.source.resolve())
    save(args.out/REPORT.name,result)
    print(result["timing"])

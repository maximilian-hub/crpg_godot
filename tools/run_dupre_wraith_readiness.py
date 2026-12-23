"""Qualify preview routing and committed moves without changing an installed release."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_supplement import MANIFEST, digest, read, require, save, sha
from dupre_wraith_readiness import (COVERAGE, PREVIEW, ROOT, SIX, WINS,
                                   boards, controls, current, exercise, integers, openings, stage, win_sources)
from refresh_dupre_wraith import RELEASE
from run_dupre_challenger import stable
from run_dupre_native_search import group
from run_dupre_slime_release import process
from run_dupre_wraith_horizon import PACKED, replay
from run_dupre_wraith_limits import selected
from run_dupre_wraith_roster import ARCHIVE as ROSTER
from run_dupre_wraith_worker import check_row, route

ARCHIVE = ROOT/"checks.json"
SIGNED = ROOT.parent/"preview.json"
ORACLE = "res://"+str(ROOT/"replay.gd")
ARMS = ("seven","six")


def batches(worker,wins):
    pack,_,_ = boards(worker)
    old,cases,turns,faults = controls(worker,wins)
    starts = openings()
    return {("seven","packed"):(pack,{},{}),("six","packed"):(pack,{},{}),
            ("seven","controls"):(cases,turns,faults),("six","controls"):(old,{},{}),
            ("seven","openings"):(starts,{k:2 for k in starts},{})}


def load_batch(out,arm,name,fixture):
    cases,turns,faults = fixture
    root = out/arm/name
    compare(cases,read(root/"cases.json"))
    compare(dict(order=list(cases),turns=turns,faults=faults),read(root/"options.json"))
    run = integers(read(root/"results.json"))
    compare([],run["errors"])
    expected = [[k,i] for k in cases for i in range(turns.get(k,1))]
    rows = run["results"]
    compare(expected,[[r["id"],r["index"]] for r in rows])
    for i,row in enumerate(rows):
        k = row["id"]
        source = cases[k] if not row["index"] else rows[i-1]["settled"]
        if source is None:
            source = row["position"]
            kings = {p["color"]:p["type"] for p in source["pieces"] if p["type"].endswith("_king")}
            compare([v+"_king" for v in k.split("/")[1:]],[kings["white"],kings["black"]])
            compare(["white",32],[source["current_turn"],len(source["pieces"])])
        # Live impact order is the source order. The save codec sorts non-Wraith
        # entity IDs. Never restore a candidate's request from that sorted copy.
        saved = source
        if k=="impact.insertion":
            saved = dict(source,autonomous_entities=sorted(source["autonomous_entities"],key=lambda e:e["id"]))
        compare(saved,row["position"],k)
        row["source"] = source
        row["fault"] = faults.get(k,"")
    return rows


def actual_moves(godot,folder,rows):
    jobs = [dict(id=str(i),position=r["source"],action=r["action"],choices=r["choices"]) for i,r in enumerate(rows)]
    games = group(godot,folder,jobs,ORACLE)
    compare([j["id"] for j in jobs],[g["id"] for g in games])
    for r,g in zip(rows,games):
        compare(r["settled"],g["settled"],r["id"])
        r["played"] = g["played"]


def player(r,release,library):
    info = r["info"]
    who,why = info["player"],info["fallback"]
    compare([release,library,"development",bool(why),7000 if r["fault"]!="expire" else 0],
            [info["release"],info["build"],info["study"],r["fallback"],r["ms"]])
    compare(dict(worker="dupre_experimental",emergency="emergency",regular="dupre")[who],r["brain"])
    compare(who!="regular",r["native"])
    require(info["elapsed_us"]>=0 and r["commit_us"]>0,"Missing timing")
    if who=="regular":
        compare(["unsupported king","regular",0,4096],[why,info["stop"],info["depth"],r["work"]])
        require("Regular Dupré" in r["text"] and "forecast" not in r,"Wrong roster label")
        return
    f = r["forecast"]
    public = r["position"] if release==RELEASE else r["source"]
    compare(dict(public,random_states=r["public"]["random_states"]),r["public"],r["id"])
    compare([f.get("depth",0),f.get("resolutions",0)],[info["depth"],info["work"]])
    compare({k:v for k,v in r["selected"].items() if k!="promotion"},r["action"])
    compare(0 if r["fault"]=="expire" else 1,r["calls"])
    if who=="emergency":
        require("Emergency move" in r["text"],"Missing emergency label")
        compare({"status":"unsupported"} if why=="unsupported" else {},f)
    else:
        require("Test" in r["text"] and f["status"]!="unsupported","Missing worker label")
        compare(f["line"][0],route(r))
        compare(f["stop"] or f["status"],info["stop"])


def reference(wins,rows):
    tasks = {}
    for r in rows:
        if not r["native"] or r["info"]["fallback"]=="deadline": continue
        key = sha([r["public"],r["work"]])
        tasks[key] = request(key,r["public"],work=r["work"])
    results = {}
    keys = list(tasks)
    for i in range(0,len(keys),10):
        batch = keys[i:i+10]
        answers = run_search(wins/"fast/checks",[tasks[k] for k in batch])
        compare(len(batch),len(answers))
        results.update(zip(batch,answers))
    for r in rows:
        if not r["native"] or r["info"]["fallback"]=="deadline": continue
        answer = results[sha([r["public"],r["work"]])]
        control = stable(dict(r,actual=r["info"]["player"],reason=r["info"]["fallback"]))
        check_row(control,r["source"],answer,"unsupported" if answer["status"]=="unsupported" else "")
    return dict(requests=len(tasks),results=sha(results))


def refusal(godot,worker,wins,out):
    """Separate an unrecognized roster at import from a refused descendant."""
    pack,_,extra = boards(worker)
    tasks = [request(k,p,work=w) for k,p in pack.items() for w in (0,840)]
    results = run_search(wins/"fast/checks",tasks)
    rejected = {}
    for w in (0,840):
        rejected[str(w)] = sorted(t["id"] for t,r in zip(tasks,results)
                                  if t["work"]==w and r==dict(status="unsupported"))
    compare(rejected["0"],rejected["840"])
    cases = [dict(id=k,position=p,boundary=True) for k,p in extra.items() if k.startswith("boundary.")]
    oracle = group(godot,out/"refusal",cases,"res://"+str(ROOT.parent/"limits/oracle.gd"))
    compare(2,len(oracle))
    proof = {}
    for case,row in zip(cases,oracle):
        k = case["id"]
        compare([k,"split"],[row["id"],row["kind"]])
        require("turn_passed" in row["events"],"Missing pass")
        a = run_search(wins/"fast/checks",[request(k,case["position"],work=w) for w in (0,1,2,3,840,-1)])
        compare(["unverified_fallback","last_completed","last_completed"],[r["status"] for r in a[:3]])
        compare([0,1,1],[r["depth"] for r in a[:3]])
        compare([{"status":"unsupported"}]*3,a[3:])
        proof[k] = dict(owner=row["owner"],prompt=row["kind"],events=row["events"],
                        statuses=[r["status"] for r in a],results=sha(a))
    return dict(roots=rejected,checks=sha(results),descendants=proof)


def pack_summary(data,truth):
    from dupre_wraith_wins import compare_search
    from run_dupre_wraith_timed import ARCHIVE as TIMED
    prior = read(ROSTER)["decisions"]
    timed = {r["id"]:r for r in read(TIMED)["batches"]["forward/risk"]["rows"]}
    middle = [c["id"] for c in read(MANIFEST)["cases"] if c["category"]=="depth"]
    result = {}
    old = {r["id"]:r for r in data["six","packed"]}
    for arm in ARMS:
        rows = data[arm,"packed"]
        accepted = [r["id"] for r in rows if r["native"]]
        require(all(r["info"]["player"]!="emergency" for r in rows),"Packed emergency")
        result[arm] = dict(accepted=sorted(accepted),middle=sorted(set(accepted)&set(middle)),
                           regular=sorted(set(old)-set(accepted)))
    compare(sorted(k for k in old if k in prior),result["six"]["accepted"])
    compare(sorted(result["six"]["accepted"]+list(PACKED)),result["seven"]["accepted"])
    for r in data["seven","packed"]:
        k = r["id"]
        if not r["native"]: continue
        f = r["forecast"]
        if k in prior:
            control = old[k]
            for field in ("action","settled","public","choices","played"):
                compare(control[field],r[field],k+" "+field)
            compare_search(stable(control["forecast"]),stable(f),None)
            compare(prior[k]["played"],r["played"])
            compare(prior[k]["work"],control["info"]["work"])
        else:
            previous = timed[k+"/0"]
            compare([previous["public"],previous["settled"],previous["work"],previous["value"]],
                    [sha(r["public"]),sha(r["settled"]),f["resolutions"],f["value"]],k)
            compare(True,selected(truth[k],route(r))["safe"])
    return dict(**result,middlegames=middle,safe=list(PACKED))


def describe(r):
    f = r.get("forecast",{})
    info = r["info"]
    def state(p):
        # Fresh starts draw new hidden streams. Store a hash of public
        # gameplay data for comparing outcomes across separate executions.
        return sha({k:v for k,v in p.items() if k!="random_states"})
    return dict(player=info["player"],fallback=info["fallback"],brain=r["brain"],stop=info["stop"],
                calls=r.get("calls",0),depth=info["depth"],work=info.get("work"),limit=r["work"],
                verification=f.get("verification",""),replay=f.get("replay_work",0),status=f.get("status",""),
                score=f.get("value"),move=notation(r.get("selected",r["action"])),choices=r["choices"],
                actor=r["action"]["color"],winner=r["settled"]["battle"]["result"],
                source=state(r["source"]),settled=state(r["settled"]),
                commit_us=r["commit_us"],think_us=info["elapsed_us"])


def summarize(data):
    result = {}
    for (arm,test),rows in data.items():
        games = {}
        for r in rows: games.setdefault(r["id"],[]).append(describe(r))
        result[arm+"/"+test] = games
    return result


def inspect_controls(data):
    groups = {}
    for arm in ARMS:
        by_id = {}
        for r in data[arm,"controls"]:
            by_id.setdefault(r["id"],[]).append(r)
        groups[arm] = by_id
    seven = groups["seven"]
    pinned = read(ROSTER)["decisions"]
    for k,(old,) in groups["six"].items():
        new, = seven[k]
        compare(["emergency","unsupported","worker",""],
                [v["info"][f] for v in (old,new) for f in ("player","fallback")])
        compare(pinned[k]["played"],new["played"],k)
        compare(pinned[k]["value"],new["forecast"]["value"],k)
    a,b = (seven["impact."+k][0] for k in ("insertion","sorted"))
    compare(a["position"],b["position"])
    require(a["public"]!=b["public"] and a["settled"]!=b["settled"],"Mortar order lost")
    target = {}
    for side in ("white","black"):
        first,last = seven["chase."+side]
        shot, = first["settled"]["autonomous_entities"]
        piece = last["action"]
        compare(["knight",shot["target_piece_id"],side,side],
                [piece["piece_type"],piece["piece_id"],piece["color"],last["played"]["winner"]])
        require(piece["piece_id"]!=first["action"]["piece_id"],"Stale promoted target")
        target[side] = [first["action"]["piece_id"],shot["target_piece_id"]]
        turns = seven["pass_raise."+side]
        compare([4,3,3,2,1],[r["info"]["depth"] for r in turns])
        compare(["retained_win"]*4+["won"],[r["forecast"]["verification"] for r in turns])
        compare([""]*4+[turns[0]["action"]["color"]],[r["played"]["winner"] for r in turns])
        recovery, = seven["recover."+side]
        compare([side,5,"none"],[recovery["played"]["next"],recovery["info"]["depth"],
                               recovery["forecast"]["verification"]])
        blocked, = seven["boundary."+side]
        compare(["emergency","unsupported"],[blocked["info"]["player"],blocked["info"]["fallback"]])
        expired,late,zero,bounded = (seven[f+"."+side][0] for f in ("expire","late","zero","bounded"))
        for r in (expired,late):
            compare(["emergency","deadline"],[r["info"]["player"],r["info"]["fallback"]])
        compare(expired["played"],late["played"])
        compare(["worker","unverified_fallback",0],[zero["info"][k] for k in ("player","fallback","depth")])
        compare(["worker","won",side],[bounded["info"]["player"],bounded["forecast"]["verification"],
                                       bounded["played"]["winner"]])
    return target


def evaluate(godot,out,worker,wins):
    from dupre_wraith_horizon import earlier
    from run_dupre_wraith_timed import queen
    builds = read(out/"builds.json")
    libraries = dict(six=current(godot)["build"],seven=read(WINS)["candidate"]["library"])
    data,lines = {},{}
    for (arm,name),fixture in batches(worker,wins).items():
        rows = load_batch(out,arm,name,fixture)
        for r in rows:
            player(r,builds[arm],libraries[arm])
            if r["info"]["player"]!="worker": continue
            for it in r["forecast"]["iterations"]:
                tag = sha([r["public"],it["line"],it["score"]])
                lines[tag] = (tag,r["public"],it,50)
        data[arm,name] = rows
    actual_moves(godot,out/"moves",[r for batch in data.values() for r in batch])
    summary = pack_summary(data,earlier(worker)[2])
    targets = inspect_controls(data)
    candidates = [r for (arm,_),batch in data.items() if arm=="seven" for r in batch]
    checks = reference(wins,candidates)
    proofs = replay(godot,out,lines.values())
    trade = queen(godot,out,{r["id"]:r for r in data["seven","packed"] if r["id"]=="wraith42"})
    return dict(builds=builds,libraries=libraries,packed=summary,targets=targets,standalone=checks,forecasts=proofs,
                queen=trade,refusal=refusal(godot,worker,wins,out),decisions=summarize(data))


def sources():
    compare(read(WINS)["sources"],win_sources())
    paths = [WINS,ROSTER,COVERAGE,MANIFEST,SIGNED,Path(__file__),ROOT/"scene.gd",ROOT/"reset.gd",ROOT/"replay.gd",
             PREVIEW/"check.gd",SIX/"preview.gd",SIX/"preview.tscn",SIX/"runtime.gd",
             Path("scripts/view/chess_king_death_effect.gd")]
    paths.extend(Path("tools")/(name+".py") for name in (
        "dupre_wraith_readiness","run_dupre_slime_release","install_dupre_slime","refresh_dupre_wraith",
        "run_dupre_mixed","run_dupre_wraith_worker","run_dupre_wraith_horizon","run_dupre_wraith_timed"))
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths}


def reset_check(godot,folder,worker):
    folder.mkdir()
    save(folder/"ambush.json",boards(worker)[1]["ambush.white"])
    process(godot,Path.cwd(),folder,["--script","res://"+str(ROOT/"reset.gd"),"--",folder/"ambush.json"])
    observed = [s for s in (folder/"console.txt").read_text().splitlines() if s.startswith("AFTER RESET")]
    compare(['AFTER RESET 0 false 0 ["result", "finished"]',
             'AFTER RESET 0 false 0 ["beat", "result", "finished"]'],observed)
    return observed


def check_repeat(previous,current):
    for key in ("sources","builds","libraries","packed","targets","queen","refusal","reset"):
        compare(previous[key],current[key],key)
    # Fresh openings have new hidden streams. Compare their public decisions.
    # Regular Dupré can choose differently when cut off by the clock.
    def fixed(data):
        return {name:{k:stable(rows) for k,rows in games.items() if rows[0]["player"]!="regular"}
                for name,games in data["decisions"].items()}
    compare(fixed(previous),fixed(current))


def finish(godot,out,worker,wins):
    reset = reset_check(godot,out/"reset",worker)
    report = dict(reset=reset,sources=sources(),**evaluate(godot,out,worker,wins))
    save(out/"checks.json",report)
    if ARCHIVE.exists(): check_repeat(read(ARCHIVE),report)
    print("Checked",sum(len(g) for b in report["decisions"].values() for g in b.values()),
          "committed moves and",report["forecasts"]["lines"],"distinct forecasts")
    return report


def run_trial(godot,worker,wins,out):
    lock = sources()
    save(out/"builds.json",stage(godot,wins,out))
    cases = batches(worker,wins)
    for arm,name in (("six","controls"),("seven","controls"),("seven","packed"),("six","packed"),
                     ("seven","openings")):
        exercise(godot,out,arm,name,*cases[arm,name])
    compare(lock,finish(godot,out,worker,wins)["sources"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("godot","worker","wins","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd()!=out and Path.cwd() not in out.parents,"Use a new external directory")
    out.mkdir()
    run_trial(args.godot.resolve(),args.worker.resolve(),args.wins.resolve(),out)

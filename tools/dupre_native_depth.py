"""Offline four- and five-ply controls. Only public snapshots and authored positions."""
from pathlib import Path
import shutil
import subprocess
import sys

from check_dupre_native import ROOT, compare, frozen
from dupre_native_controls import unit, position
from dupre_settlement_controls import shot
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_native_search import group

DEPTH = ROOT/"depth"
ORACLE = "res://tools/dupre_native/depth/oracle.gd"
MAJOR = ("italian","cannon158")
ARMS = ("plain","witness")


def blast(side):
    # In two moves the Cannon King can escape its own delayed 2x2 blast.
    # Spending the first turn on the pawn leaves it trapped on the fourth ply.
    home = 7 if side=="white" else 0
    other = "black" if home else "white"
    king = unit("cannon_king",side,home,0,current_cooldown=6,has_moved=True)
    rival = unit("classic_king",other,7-home,7,has_moved=True)
    pawn = unit("bone_pawn",side,6 if home else 1,3,has_moved=True)
    p = position(side,sorted([king,rival,pawn],key=lambda u:u["coordinate"]))
    p["autonomous_entities"] = [shot(side,13,[6 if home else 0,0])]
    return p


def panel(data):
    public = {r["id"]:r["initial"]["position"] for r in data["rules"]}
    public.update(read(DEPTH/"positions.json"))
    return public


def controls(data):
    return {k:p for k,p in panel(data).items() if k not in MAJOR}


def requests(boards, depth=5):
    return [dict(id=name+"."+arm,position=p,depth=depth,witness=arm=="witness",work=-1,ms=-1)
            for name,p in boards.items() for arm in ARMS]


def stage(folder):
    """Apply a bounded experiment to copies of the hashed three-ply sources."""
    src = folder/"src"/ROOT
    src.mkdir(parents=True)
    locked = read(ROOT/"search.json")["protocol"]["sources"]
    for name, expected in locked.items():
        path = Path(name)
        if path.parent==ROOT and (path.suffix in (".hpp",".cpp") or path.name=="reference.json"):
            require(digest(path)==expected,"Changed pilot "+name)
            shutil.copyfile(path,src/path.name)
    subprocess.run(["patch","-f","-F","0","-p1","-i",(DEPTH/"engine.patch").resolve()],
                   cwd=src,check=True,timeout=20)
    return src


def compile_checks(folder,src,sanitized=False):
    from run_dupre_native_search import SOURCES, compile_driver
    return compile_driver(folder,sanitized,sources=[src/f.name for f in SOURCES],
                          name="sanitized" if sanitized else "checks")


def run_search(exe,tasks):
    from run_dupre_native_settlement import native
    payload = [{k:v for k,v in t.items() if k!="id"} for t in tasks]
    return stable(native(exe,"search",payload))


def canonical(result):
    # Compare to the frozen schema. Check the new counters independently.
    from copy import deepcopy
    r = deepcopy(result)
    for it in r["iterations"]:
        for key in ("witness_work","witness_wins","witness_skips"):
            del it[key]
    return r

PROOF = "res://tools/dupre_native/depth/proof.gd"


def proof_inputs(data):
    rows = []
    for name, p in panel(data).items():
        win = name.startswith(("knight","block"))
        if name=="italian":
            horizons = [2]
        elif win:
            horizons = [3,5] if name.startswith("block") else [1,2]
        else:
            horizons = [2,4,6] if name.startswith("net") else [2,4]
        rows.append(dict(id=name,position=p,win=win,horizons=horizons))
    return rows

SNAPSHOTS = "res://tools/dupre_native/depth/snapshots.gd"
BLOCKS = Path("tools/dupre_danger_controls_v1.json")


def authored():
    blocks = read(BLOCKS)
    inputs = {"blast_"+side:blast(side) for side in ("white","black")}
    for n in ("block_2_white","block_2_black"):
        inputs[n] = blocks[n]["position"]
    return [dict(id=n,position=p) for n,p in inputs.items()]


PLAYER = "res://tools/dupre_native/depth/player.gd"
CANNON = "res://tools/dupre_native/depth/cannon.gd"


def build_extension(godot,folder):
    # The frozen builder resolves its inputs relative to the current project.
    # Run it in the disposable overlay, leaving the original probe intact.
    subprocess.run([sys.executable,"-B",Path(__file__).resolve(),godot],
                   cwd=folder/"src",timeout=300,check=True)
    return read(folder/"build.json")


def play_request(t):
    return dict(t,arm="combined",staged=False,context=dict(seed=90210))


def trials(data):
    return requests(panel(data))+[dict(t,id=t["id"]+".exact",exact=True)
                                  for t in requests(controls(data))]


def compare_bounds(ordered,exact):
    """A fail-low value bounds the true value above. A tie must keep the incumbent."""
    compare(len(ordered["tables"]),len(exact["tables"]))
    equal = 0
    for table,full,it in zip(ordered["tables"],exact["tables"],ordered["iterations"]):
        require(len(table)==len(full)>0,"Missing roots")
        best = max(full,key=lambda r:r["value"])
        require(it["score"]==best["value"] and it["line"][0]==best["action"],"Lost exact incumbent")
        alpha = float("-inf")
        for r,truth in zip(table,full):
            require(truth["bound"]=="exact","Expected open window")
            action = {k:v for k,v in r["action"].items() if k!="promotion"}
            compare(action,{k:v for k,v in truth["action"].items() if k!="promotion"})
            if r["bound"]=="exact":
                compare(truth,r)
                require(r["value"]>alpha,"Replaced equal incumbent")
                alpha = r["value"]
            else:
                require(r["bound"]=="upper" and truth["value"]<=r["value"]<=alpha,"Invalid bound")
                equal += truth["value"]==alpha
    return equal


def check_counters(s,enabled):
    require(s["status"]=="completed" and s["depth"]==s["attempted"]==len(s["iterations"])==5,
            "Incomplete comparison")
    prev = (0,0,0)
    for depth,it in enumerate(s["iterations"],1):
        counts = tuple(it[k] for k in ("witness_work","witness_wins","witness_skips"))
        require(all(x<=y for x,y in zip(prev,counts)) and counts[1]<=counts[0]<=it["resolutions"],
                "Invalid witness work")
        if depth<3 or not enabled:
            require(not any(counts),"Off-policy witness")
        require(it["depth"]==depth and len(it["line"])<=depth+1,"Wrong horizon")
        if len(it["line"])>depth:
            require(enabled and abs(it["score"])==1000000-depth-1 and counts[1]>prev[1],"False witness")
        prev = counts
    e = s["extension"]
    require(prev==(e["resolutions"],e["wins"],s["skipped"]),"Uncharged work")
    require(e["resolutions"]==e["wins"]+e["nonwins"]+e["pending"] and
            e["random"]==e["sampled_prefix"]==0,"Unexpected extension")
    require(not s["assumptions"]["samples"],"Hidden chance")


def stops(data,results):
    # Stop just before completing four or five plies and exactly at the
    # fourth iteration boundary. Use a mix of retained, quiet and tactical turns.
    tasks = []
    for query in requests(controls(data)):
        if query["id"].split(".")[0] not in ("blast_white","knight_black","net_1_white"):
            continue
        turns = results[query["id"]]["iterations"]
        for work in (turns[3]["resolutions"]-1,turns[3]["resolutions"],turns[4]["resolutions"]-1):
            tasks.append(dict(query,id=query["id"]+"."+str(work),work=work))
    return tasks


def native_checks(exe,data):
    from run_dupre_native_search import queries
    from run_dupre_native_settlement import native
    legacy = [dict(t,witness=True) for t in queries(data)]
    baseline = sha([canonical(s) for s in run_search(exe,legacy)])
    require(baseline==read(ROOT/"search.json")["checks"]["search"]["outputs"],"Pilot changed")
    tests = trials(data)
    results = {}
    ties = 0
    for task,search in zip(tests,run_search(exe,tests)):
        name = task["id"]
        check_counters(search,task["witness"])
        if task.get("exact"):
            ties += compare_bounds(results[name[:-6]],search)
        results[name] = search
    require(ties>0,"Missing equality case")
    for d in (3,4):
        short = requests(panel(data),d)
        for task,s in zip(short,run_search(exe,short)):
            expected = results[task["id"]]
            compare(expected["tables"][:d],s["tables"])
            compare(expected["iterations"][:d],s["iterations"])
            require(s["depth"]==d and s["line"]==s["iterations"][-1]["line"],"Invalid prefix")
    cut = stops(data,results)
    for t,s in zip(cut,run_search(exe,cut)):
        name = t["id"].rsplit(".",1)[0]
        depth = s["depth"]
        require(s["stop"]=="work" and s["resolutions"]==t["work"] and depth in (3,4),"Work overrun")
        compare(results[name]["iterations"][:depth],s["iterations"])
        if s["status"]=="last_completed":
            require(s["line"]==s["iterations"][-1]["line"] and
                    s["value"]==s["iterations"][-1]["score"],"Lost previous iteration")
        else:
            require(s["status"]=="partial_comparison" and s["value"] is None,"Unqualified answer")
        results[t["id"]] = s
    root = tests[0]
    bad = [dict(root,depth=6),dict(root,witness=1),dict(root,exact="yes"),dict(root,hint="move")]
    compare([{"status":"unsupported"}]*len(bad),run_search(exe,bad))
    compare([True],native(exe,"cancel",[root["position"]]))
    expired = run_search(exe,[dict(root,ms=0)])[0]
    require(expired["depth"]==0 and expired["stop"]=="clock" and expired["value"] is None,"Deadline")
    return results,dict(legacy=baseline,repeated_prefixes=2*len(requests(panel(data))),ties=ties,
                        full=len(tests),interrupted=len(cut),outputs=sha(results))


if __name__=="__main__":
    # Invoked only in the temporary tree created by stage().
    from dupre_native_extension import extension
    require(Path.cwd().name=="src" and not Path("project.godot").exists(),"Expected staged sources")
    _,build = extension(sys.argv[1],Path("../ext"))
    save(Path("../build.json"),build)

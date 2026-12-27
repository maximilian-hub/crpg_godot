"""Qualify an offline seven-ply ceiling against the frozen five-ply release."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess

from check_dupre_native import compare
from dupre_deeper import (BOUNDARY, REFERENCE, RELEASE, ROOT, UNSUPPORTED, baseline, cases,
                          clock_boards, compile_checks, equivalence, expensive_bait, load, notation, stage)
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds, run_search
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_search import group
from run_dupre_wraith_horizon import ARCHIVE as HORIZON, LINES, MAIN, replay
from run_dupre_wraith_play import bare, scores
from dupre_wraith_targets import CORE, apply, fingerprint
from run_dupre_native_generator import compile_driver

ARCHIVE = ROOT/"checks.json"
SUPPLEMENT = ("promotion","quarterly100","chase.white","chase.black","grant_white","grant_black",
              "mixed_first.white","mixed_first.black","pass_raise.white","pass_raise.black","race")


def checked(exe,sanitized,jobs):
    results = run_search(exe,jobs)
    compare(results,run_search(sanitized,jobs),"sanitized")
    return results


def verify_line(r,cap,witness=True):
    compare("completed",r["status"])
    compare("",r["stop"])
    compare(r["depth"],len(r["iterations"]))
    compare(r["depth"],r["attempted"])
    if r["depth"]<cap:
        require(r["verification"] in ("won","retained_win"),"Unproved early termination")
    else: compare(cap,r["depth"])
    prev = 0
    for depth,(it,table) in enumerate(zip(r["iterations"],r["tables"]),1):
        line = it["line"]
        compare(depth,it["depth"])
        require(len(table)==len(r["root_rows"]) and 1<=len(line)<=depth+1,"Missing root or invalid line")
        best = max((row for row in table if row["bound"]=="exact"),key=lambda row:row["value"])
        compare([best["value"],best["action"]],[it["score"],line[0]])
        if len(line)>depth:
            require(witness and depth>=3 and it["witness_wins"]>prev,"Unjustified extra action")
            compare(1000000-len(line),int(abs(it["score"])))
        prev = it["witness_wins"]
    compare(r["iterations"][-1]["line"],r["line"])
    compare(r["iterations"][-1]["score"],r["value"])
    compare(r["tables"][-1],r["root_rows"])


def clocks(godot,folder,boards,exact):
    # Independently search every legal path. On these boards the only
    # additional action the frontier can find is the scheduled terminal.
    tasks = []
    for k,p in boards.items():
        for d in (6,7):
            terminal = k.endswith("due") and int(k[0])==d+1
            tasks.append(dict(id=k+"/"+str(d),position=p,cost=50,horizon=d+int(terminal)))
    rows = group(godot,folder/"clocks",tasks,LINES)
    for row in rows:
        k,d = row["id"].split("/")
        values = scores(exact[k]["tables"][int(d)-1])
        compare(2,len(row["roots"]))
        compare({sha(bare(t["move"])):t["score"] for t in row["roots"]},values,k)
    return dict(cases=len(rows),roots=sum(len(r["roots"]) for r in rows),transitions=sum(r["work"] for r in rows),
                exhaustive=sha(rows))


def check_bait(full,exact):
    proof = read(HORIZON)["proof"]["cases"]
    results = {}
    for k in (*MAIN,*expensive_bait()):
        horizon = int(k[0])
        table = exact[k]["tables"][horizon-2]
        compare(6,len(table))
        safe = sorted(notation(t["action"]) for t in table if t["value"]>horizon-1000000)
        compare(proof[k]["safe"],safe,k)
        chosen = [notation(it["line"][0]) for it in full[k]["iterations"][4:]]
        flags = [move in safe for move in chosen]
        compare([False,False,True] if k.startswith("8.") and k.endswith(".queen") else [True]*3,flags,k)
        results[k] = dict(moves=chosen,survives=flags,safe=safe,values=[int(it["score"]) for it in full[k]["iterations"][4:]])
    return results


def follow(godot,folder,exe,boards):
    """Play through the known spoiler with a fresh search on each actual turn."""
    progress = {k+"/"+str(d):p for k,p in boards.items() for d in (5,6,7)}
    games = {name:dict(moves=[],work=[],winner="") for name in progress}
    for index in range(4):
        batch = []
        tasks = [request(name,p,int(name.split("/")[1])) for name,p in progress.items()]
        for task,r in zip(tasks,run_search(exe,tasks)):
            name,p = task["id"],task["position"]
            verify_line(r,task["depth"])
            compare(boards[name.split("/")[0]]["current_turn"],p["current_turn"])
            games[name]["work"].append(r["resolutions"])
            reply = ("e8d8","d8e8") if p["current_turn"]=="white" else ("e1d1","d1e1")
            batch.append(dict(id=name,position=p,play=r["line"][0],reply=reply[index%2]))
        for r in group(godot,folder/("round"+str(index)),batch,LINES):
            name = r["id"]
            progress.pop(name)
            game = games[name]
            game["moves"].extend(r["moves"])
            game["winner"] = r["winner"]
            if not r["winner"] and len(game["moves"])<int(name[0]): progress[name] = r["position"]
    require(not progress,"Unfinished games")
    for name,g in games.items():
        k,d = name.split("/")
        if k.startswith("8.") and k.endswith(".queen") and d!="7":
            compare("black" if ".white" in k else "white",g["winner"])
        else:
            compare("",g["winner"])
            compare(int(k[0]),len(g["moves"]))
    return games


def deeper(godot,out):
    boards = load(out)
    folder = out/"deeper"
    folder.mkdir()
    exe = out/"seven/checks"
    sanitized = out/"seven/sanitized"
    tests = {**clock_boards(),**cases(),**expensive_bait(),**{k:boards[k] for k in SUPPLEMENT}}
    jobs = [request(k,p,7,1500000) for k,p in tests.items()]
    full = dict(zip(tests,checked(exe,sanitized,jobs)))
    save(folder/"results.json",full)
    first = read(out/"five/-1.json")
    forecasts = []
    for k,r in full.items():
        verify_line(r,7)
        if k in first:
            compare(first[k]["iterations"],r["iterations"][:5],k)
            compare(first[k]["tables"],r["tables"][:5],k)
        for it in r["iterations"]:
            forecasts.append((k+"/"+str(it["depth"]),tests[k],it,50))
    # Compare the independent cap at six with the first six complete iterations.
    shorter = checked(exe,sanitized,[dict(t,depth=6) for t in jobs])
    for t,r in zip(jobs,shorter):
        verify_line(r,6)
        for field in ("iterations","tables"): compare(full[t["id"]][field][:6],r[field])
    small = [t for t in jobs if t["id"] not in SUPPLEMENT]
    exact = dict(zip([t["id"] for t in small],checked(exe,sanitized,[dict(t,exact=True) for t in small])))
    ties = sum(compare_bounds(full[k],r) for k,r in exact.items())
    print("Verified",len(jobs),"boards at six and seven plies,",len(exact),"open-window comparisons",flush=True)
    record = dict(inputs=sha(tests),full=sha(full),short=sha(shorter),exact=sha(exact),ties=ties,
                  boards=len(jobs),exact_boards=len(exact),depths=dict(Counter(str(r["depth"]) for r in full.values())),
                  bait=check_bait(full,exact),clock=clocks(godot,folder,clock_boards(),exact),
                  forecasts=replay(godot,folder,forecasts))
    print(record["clock"],record["forecasts"],flush=True)
    record["follow"] = follow(godot,folder,exe,{k:boards[k] for k in (*MAIN,*expensive_bait())})
    save(out/"long.json",record)
    return record


def guards(out,finish):
    folder = out/("guards" if finish else "before")
    src = stage(out,folder.name,finish=finish)
    if finish: compare(read(out/"equivalent.json")["source"],fingerprint(src))
    apply(src,ROOT/"ticks.patch")
    shutil.copyfile(ROOT/"guard.cpp",src/"guard.cpp")
    units = [src/f.name for f in CORE if f.name not in ("search.cpp","resolve.cpp")]
    exe,compiler = compile_driver(folder,finish,sources=[*units,src/"guard.cpp"],name="guard")
    tests = {**clock_boards(),**{k:p for k,p in expensive_bait().items() if k.startswith("8.")}}
    child = subprocess.run([exe],input=json.dumps(list(tests.values())),text=True,capture_output=True,timeout=120)
    require(not child.returncode and not child.stderr,str((child.returncode,child.stderr[-1500:])))
    checks = json.loads(child.stdout)
    for field in ("deadlines","work"): compare(10*len(tests),checks[field])
    compare(0 if finish else len(tests),checks["late"])
    compare(10*len(tests),checks["cancel"]+checks["late"])
    results = dict(compiler=compiler["compiler"],flags=compiler["flags"],inputs=sha(tests),checks=checks)
    save(out/(folder.name+".json"),results)
    print(folder.name,checks,flush=True)
    return results


def boundaries(out):
    boards = load(out)
    clocks = clock_boards()
    first = next(iter(clocks.values()))
    exe,sanitized = out/"seven/checks",out/"seven/sanitized"
    # The old request parser must keep refusing these depths.
    compare([{"status":"unsupported"}]*2,
            run_search(out/"five/checks",[request("old",first,d) for d in (6,7)]))
    invalid = [request("invalid",first,d) for d in (0,8,-1,6.5,True,False,"7",None,2**32)]
    invalid.append({k:v for k,v in request("missing",first).items() if k!="depth"})
    bad = invalid+[request(k,boards[k],d) for k in UNSUPPORTED for d in (6,7)]
    compare([{"status":"unsupported"}]*len(bad),checked(exe,sanitized,bad))
    cutoff = [request(k,boards[k],d,w) for k in BOUNDARY for d in (6,7) for w in (0,1,2,3,-1)]
    outcomes = checked(exe,sanitized,cutoff)
    for job,r in zip(cutoff,outcomes):
        work = job["work"]
        if work in (-1,3):
            compare({"status":"unsupported"},r)
        else:
            compare(["unverified_fallback" if not work else "last_completed",int(bool(work)),work,"work"],
                    [r[k] for k in ("status","depth","resolutions","stop")])
    tasks = [dict(request(k,p,d),witness=w) for k,p in clocks.items()
             for d in (6,7) for w in (True,False)]
    rows = checked(exe,sanitized,tasks)
    for job,r in zip(tasks,rows):
        k,d,w = (job[key] for key in ("id","depth","witness"))
        verify_line(r,d,w)
        hit = int(k[0])
        sign = 1 if hit==7 else -1
        visible = k.endswith("due") and hit<=d+int(w)
        expected = (1000000-hit)*sign if visible else (50*sign if k.endswith("due") and hit==d+1 else 0)
        compare([d,hit if visible else d,float(expected)],[r["depth"],len(r["line"]),r["value"]],k)
    result = dict(invalid=len(invalid),unsupported=len(bad)-len(invalid),forced_pass=len(cutoff),
                  witnesses=len(tasks),outcomes=sha([bad,cutoff,outcomes,tasks,rows]))
    save(out/"boundaries.json",result)
    return result


def sources():
    return {str(p):digest(p) for p in (
        Path("tools/dupre_deeper.py"),Path("tools/run_dupre_deeper.py"),ROOT/"baseline.json",
        ROOT/"seven.patch",ROOT/"finish.patch",ROOT/"ticks.patch",ROOT/"guard.cpp",
        REFERENCE,RELEASE,HORIZON,Path(LINES.removeprefix("res://")))}


def report(out):
    load(out)
    data = dict(sources=sources(),**{name:read(out/(name+".json")) for name in
                ("equivalent","sanitized","before","guards","boundaries","long")})
    compare(data["equivalent"]["compiler"]["binary"],digest(out/"seven/checks"))
    compare(data["equivalent"]["source"],fingerprint(out/"seven/src"/ROOT.parent))
    compare({k:v["results"] for k,v in read(ROOT/"baseline.json")["runs"].items()},data["equivalent"]["runs"])
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    save(out/"checks.json",data)
    return data


def qualify(godot,out):
    baseline(godot,out)
    equivalence(out)
    guards(out,False)
    guards(out,True)
    _,build = compile_checks(out/"seven",out/"seven/src"/ROOT.parent,True)
    del build["binary"]  # The debug symbols contain the build folder.
    save(out/"sanitized.json",build)
    boundaries(out)
    deeper(godot,out)
    return report(out)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path,help="New directory outside the project")
    args = parser.parse_args()
    qualify(args.godot.resolve(),args.out.resolve())
    print("Verified the seven-ply experiment.",args.out/"checks.json")

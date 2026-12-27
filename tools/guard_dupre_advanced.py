"""Exercise proof failures, limits and overlapping options on the assembled search."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import CORE, build, checked, files
import build_dupre_horizon as horizon
from check_dupre_book_safety import boundaries
import check_dupre_delay as delay
import check_dupre_ending_stops as classic
import check_dupre_ending_trial as endings
from check_dupre_native import compare
from dupre_advanced import ROOT, check
from dupre_advanced_budget import settings
from dupre_advanced_cases import load
from dupre_advanced_replay import proofs
from dupre_deeper import apply
from dupre_loops import CAPACITY, command, frequency, hinted, signature
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_repertoire import REPORT
from dupre_supplement import digest, read, require, save, sha
import guard_dupre_planned as planned
from run_dupre_native_generator import compile_driver
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"interruptions.json"


def stops(src,root,boards):
    """Use the existing clock checks against the production combination."""
    directory = root/"src"
    shutil.copytree(src,directory)
    ticks = root/"ticks.patch"
    ticks.write_text(horizon.replace(classic.CLOCK.read_text(),horizon.BEFORE,horizon.AFTER))
    apply(directory,ticks)
    core = [directory/k for k in CORE]
    def exercise(driver,units,stdin=""):
        exe,info = compile_driver(root,True,sources=["-I",directory,driver,*units],name="cuts")
        require("-fsanitize=address,undefined" in info["flags"] and "-DNDEBUG" not in info["flags"],
                "Missing sanitizers or assertions")
        p = subprocess.run([exe],input=stdin,text=True,capture_output=True,timeout=300)
        require(not p.returncode and not p.stderr,str((p.returncode,p.stderr[-1500:])))
        return p.stdout,dict(script=digest(driver),flags=info["flags"],compiler=info["compiler"])
    turns = [p for p in core if p.name not in ("search_wire.cpp","codec.cpp")]
    result,meta = exercise(classic.CUT,turns)
    n = int(result)
    require(n>=100,"Incomplete Classic interruptions")
    exact = dict(cases=10,deadlines=n,cancellations=n,**meta)
    # This three-piece trap now has an exact answer before iteration one.
    # Test that precedence too. Add a distant opposing knight so exactly
    # three defenses still lose in two and the search must prove each one.
    combined = root/"combined-delay-cuts.cpp"
    driver = horizon.replace(delay.DRIVER.read_text(),"IdSupply{4,4,40,0}",
                             "IdSupply{b.next_id,static_cast<Id>(b.next_id),40,0}")
    mark = "    const Search ref=ask(b);"
    combined.write_text(horizon.replace(driver,mark,"""    const Search solved=ask(b);
    assert(solved.verification==Verification::tablebase && solved.scored);
    assert(solved.distance==-2 && solved.solution.size()==3 && solved.iterations.empty());
    assert(!solved.defense_work && solved.force.empty() && solved.delay.empty());
    put(Type::knight,enemy,63);
    b.next_id=5;
"""+mark))
    result,meta = exercise(combined,turns)
    deadlines,work,during,last = map(int,result.split())
    require(min(deadlines,work,during,last)>0,"Incomplete last defense interruptions")
    loss = dict(deadlines=deadlines,cancellations=deadlines,work=work,during=during,last=last,
                precedence=2,prior=digest(delay.DRIVER),**meta)
    result,meta = exercise(planned.GUARD,[p for p in core if p.name!="search.cpp"],
                           json.dumps(list(boards.values())))
    counts = json.loads(result)
    compare([3*len(boards),counts["cancel"]],[counts["work"],counts["deadlines"]])
    require(counts["deadlines"]>=len(boards)*6 and counts["mutations"]>=len(boards)*20,
            "Incomplete choice tests")
    return dict(classic=exact,loss=loss,choices=dict(meta,**counts),boards=sha(boards),clock=digest(ticks),
                instrumentation=sha(files(directory)))


def variants(sets,boards,remember):
    """Challenge interactions with the clock, opening advice and visit history."""
    jobs = {}
    proposals = [q for q in sets["regression"] if q.get("opening")]
    compare(8,len(proposals))
    p = proposals[0]["position"]
    good = dict(request("",p,9,work=0),**settings()["maximum"])
    bad = [dict(good,pace_from=i) for i in (None,"7",4,-5,10,6.5,False)]
    bad.extend([dict(good,target=0),dict(good,depth=6),dict(good,exact=True),dict(good,other=False),
                dict(good,tried=[proposals[0]["opening"]],opening=proposals[0]["opening"])])
    if remember:
        from check_dupre_loop_limits import malformed
        bad.extend(malformed(good,proposals[0]["opening"],boards["wraith43"]))
    else:
        bad.append(dict(good,tried=[proposals[0]["opening"]]))
    for mode,spec in settings().items():
        for i,q in enumerate(proposals):
            jobs[mode+"/proposal/"+str(i)] = dict(q,**spec)
        for key in ("knight_white","queen_black","grant_white","chase.black"):
            jobs[mode+"/win/"+key] = dict(request(key,boards[key],9,work=200000),**spec)
        for side in ("white","black"):
            # A forced route one move wide reaches the pacing boundary
            # cheaply. Repeating it cannot remove the only legal move.
            route = dict(request(side,horizon.board(side),9),**spec)
            jobs[mode+"/only/"+side] = route
        for key in ("rook.white","rook.black"):
            task, = [q for q in sets["work"] if q["id"]==key]
            jobs[mode+"/classic/"+key] = dict(task,**spec)
    return jobs,bad


def interactions(godot,root,table,opt,guard,baseline,remember,confirmed):
    boards = read(baseline/"boards.json")
    jobs,bad = variants(load(),boards,remember)
    def both(batch):
        rows = endings.batches(opt,batch)
        compare(rows,endings.batches(guard,batch))
        return rows
    compare([{"status":"unsupported"}]*len(bad),both(bad))
    known = dict(zip(jobs,both(list(jobs.values()))))
    visits,trip = {},{}
    blocked = []
    for key,r in known.items():
        q = jobs[key]
        _,kind,_ = key.split("/",2)
        if kind=="win": compare("strategy_win",r["verification"])
        if kind=="classic": compare("tablebase",r["verification"])
        if kind=="only":
            compare(9,r["depth"])
            for offset in (-1,0,1):
                d = q["pace_from"]
                w = r["iterations"][d-1]["resolutions"]+offset
                trip[key+"/"+str(offset)] = dict(q,target=1,work=w)
        if "opening" in q or not remember: continue
        move = command(dict(r["line"][0],color=q["position"]["current_turn"]))
        if not signature(q["position"]):
            blocked.append(dict(q,tried=[move]))
            continue
        visits[key] = hinted(q,[move]*CAPACITY)
    compare([{"status":"unsupported"}]*len(blocked),both(blocked))
    if remember: compare(2,len(blocked))
    seen = dict(zip(visits,both(list(visits.values()))))
    for k,r in seen.items():
        compare(known[k],r)
        if confirmed: continue
        for rows in r["tables"][6:]:
            counts = [frequency(visits[k]["tried"],t["action"]) for t in rows]
            compare(sorted(counts),counts)
    interrupted = both(list(trip.values()))
    for (k,q),r in zip(trip.items(),interrupted):
        full = known[k.rsplit("/",1)[0]]
        d = r["depth"]
        compare(full["iterations"][:d],r["iterations"])
        require(r["resolutions"]<=q["work"],"Over budget")
        if d==q["pace_from"]: compare("target",r["stop"])
        else:
            compare("work",r["stop"])
            require(d<q["pace_from"],"Admitted excess work")
    live = proofs(godot,root,table,jobs,known)
    checks = {}
    if confirmed:
        from check_dupre_advanced_targets import questions
        from dupre_advanced_ties import inspect,same
        from dupre_grants import name
        searches = questions()
        plain,prior = searches["seven/cold"],searches["seven/returning"]
        cold,warm = both([plain,prior])
        same(cold,warm,prior["tried"])
        compare(["d3e4","e3e2"],[name(r["line"][0]) for r in (cold,warm)])
        start,end = cold["resolutions"],warm["resolutions"]
        require(end>start+1 and warm["variation"]["changed"],"Missing confirmation")
        limits = (start,start+1,(start+end)//2,end-1,end)
        cuts = both([dict(prior,work=n) for n in limits])
        for n,t in zip(limits,cuts):
            compare(n,t["resolutions"])
            if n==end:
                compare(warm,t)
                continue
            inspect(t,prior["tried"])
            compare(["work","last_completed",cold["line"],cold["iterations"],cold["tables"]],
                    [t["stop"],t["status"],t["line"],t["iterations"],t["tables"]])
        checks = dict(limits=list(limits),results=sha(cuts),confirmation=warm["variation"])
    return dict(requests=len(jobs),bad=len(bad),blocked=len(blocked),visits=len(visits),hard=len(trip),
                inputs=sha([jobs,bad,blocked,visits,trip]),answers=sha([known,seen,interrupted]),replay=live,
                variation=checks)


def development(opt,guard,*,declined=False):
    """Exercise an interrupted development choice under address and undefined-behavior checks."""
    from check_dupre_advanced_development import requests
    from dupre_advanced_scene import DEVELOPMENT
    if declined:
        from dupre_declined_rook import CASES, same
        from dupre_advanced_ties import normal
    else:
        from dupre_after_rook import same
        CASES = DEVELOPMENT
    from dupre_grants import name
    _,all_jobs = requests()
    by_id = {q["id"]:q for q in all_jobs.values()}
    results = {}
    def both(q):
        one, = run_search(opt,[q])
        two, = run_search(guard,[q])
        compare(one,two)
        return one
    for key,(tag,expected) in CASES.items():
        q = by_id[tag]
        chosen = both(q)
        first = chosen["line"][0]
        compare([expected,True],[name(first),chosen["variation"]["changed"]])
        if declined:
            # Advice and history are mutually exclusive. The fixed-board
            # comparison uses the previous executable for this control.
            old = normal(chosen)
            compare(["e7e5","a8a7"],[name(q["opening"]["action"]),name(old["line"][0])])
        else:
            # A prior visit on which the alternative was actually submitted
            # disables early development. The regular leader remains untried.
            old = both(hinted(q,[command(dict(first,color=q["position"]["current_turn"]))]))
            require("variation" not in old,"Repeated the alternative")
        same(q,old,chosen)
        start,end = old["resolutions"],chosen["resolutions"]
        require(end>start+2,"Missing extra work")
        cuts = {}
        for n in (start+1,end-1,end):
            row = both(dict(q,work=n))
            if n==end:
                compare(chosen,row)
            else:
                same(q,old,row)
                compare(["work","last_completed",n,old["line"],False],
                        [row["stop"],row["status"],row["resolutions"],row["line"],row["variation"]["changed"]])
            cuts[str(n)] = sha(row)
        results[key] = dict(original=name(old["line"][0]),changed=expected,depth=chosen["depth"],
                            identifier=tag,before=sha(old),after=sha(chosen),cuts=cuts)
    return results


def verify(godot,baseline,book,table,direct,trial,out):
    out.mkdir(exist_ok=True)
    spec = read(trial/"expected.json")
    options = list(spec["components"])[1:]
    compare(spec,check(book,table,options,trial))
    src = trial/"src"
    slow = trial/"guard"
    quick = trial/"engine"
    if not slow.exists(): build(slow,src,sanitize=True)
    a,b = checked(quick,src),checked(slow,src)
    compare([spec["source"]]*2,[a["source"],b["source"]])
    require("-fsanitize=address,undefined" in b["drivers"]["checks"]["flags"],"Uninstrumented")
    stages = {}
    stamp = sha([spec,a["drivers"],b["drivers"],digest(Path(__file__)),digest(baseline/"boards.json"),
                 digest(direct/"players/grade.out"),digest(table/"classic.bin")])
    def step(key,fn):
        dest = out/(key+".json")
        if not dest.exists():
            print("Testing",key,flush=True)
            with TemporaryDirectory(dir=out) as temp:
                data = fn(Path(temp))
            save(dest,dict(signature=stamp,result=data,hash=sha(data)))
        memo = read(dest)
        compare([stamp,sha(memo["result"])],[memo["signature"],memo["hash"]])
        stages[key] = memo["result"]
        print("Passed",key,flush=True)
    step("interruption",lambda f:stops(src,f,planned.controls(baseline)))
    step("capacity",lambda f:horizon.boundary(src,f/"capacity"))
    step("interaction",lambda f:interactions(godot,f,table,quick/"checks",slow/"checks",baseline,
                                             "memory" in options,"confirmed" in options))
    if "development" in options:
        step("development",lambda _:development(quick/"checks",slow/"checks"))
    if "declined" in options:
        step("declined",lambda _:development(quick/"checks",slow/"checks",declined=True))
    rows = integers(read(direct/"players/grade.out"))
    compare(read(REPORT)["starting"],sha(rows))
    step("book",lambda f:boundaries(quick,slow,rows))
    def classic_check(f):
        report = endings.verified(book,table)
        cells = endings.table(table/"classic.bin")
        sample = endings.samples(godot,f,f,list(endings.scan(cells,report)),cells,[quick/"checks",slow/"checks"])
        compare(read(endings.ARCHIVE)["sample"]["moves"],sample["moves"])
        excluded = list(endings.excluded())
        results = run_search(quick/"checks",excluded)
        compare(results,run_search(slow/"checks",excluded))
        require(not any(r.get("verification")=="tablebase" for r in results),"False solution")
        return dict(sample=sample,excluded=len(excluded),inputs=sha(excluded),answers=sha(results))
    step("endings",classic_check)
    save(out/ARCHIVE.name,dict(source=spec["source"],script=digest(Path(__file__)),identity=stamp,
                               binary=a["drivers"]["checks"]["binary"],results=stages))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","book","table","direct","trial","out")
    for name in keys: cli.add_argument("--"+name,required=True,type=Path)
    args = cli.parse_args()
    verify(*(getattr(args,k).resolve() for k in keys))

"""Partial M4 diagnostic using the unchanged five-ply Slime worker, outside the game."""
import argparse
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_native_coverage import check_play, complete, early_win, notation, request, route_key
from dupre_native_depth import compare_bounds, play_request, run_search
from dupre_native_quarterly import Q, reference_inputs
from dupre_supplement import digest, read, require, save, sha
from grade_dupre_m4 import helper
from run_dupre_cargo import ARCHIVE as MATERIAL, LIB, OPENING, SLIME, replay, sources, verify
from run_dupre_native_generator import output
from run_dupre_native_slime import sources as slime_sources
from run_dupre_native_worker import run
from time_dupre_native_coverage import M4
from time_dupre_native_depth import raw, route

PLAYER = "res://"+str(SLIME/"player.gd")
ARCHIVE = SLIME/"planning.json"
CHALLENGES = {"cannon158":"Qb8","promotion":"f2"}


def panel(godot,coverage,verified,cargo,out):
    # Use the unmodified control from the paired build, never the storage experiment.
    record = read(cargo/"checks.json")
    compare(record["sources"],sources())
    verify(record,read(MATERIAL))
    control = cargo/"control"
    lock = read(SLIME/"checks.json")
    compare(lock["sources"],slime_sources())
    compare(lock["build"]["staged"],record["build"]["control"]["source"])
    compare(lock["build"]["godot"],output(godot,"--version"))
    info = record["build"]["control"]
    for f,h in ((LIB,info["library"]),("worker.gdextension",read(OPENING/"worker.json")["worker"]["config"])):
        shutil.copyfile(control/f,out/f)
        compare(h,digest(out/f))
    compare(info["compiler"]["binary"],digest(control/"checks"))
    proofs = read(verified/"proofs/grade.out")
    compare(read(Q/"checks.json")["proof"]["roots"],{r["id"]:sha(r) for r in proofs})
    rules = read(M4)
    require(rules["version"]==2 and rules["ms"]==7000 and rules["repeats"]==3,"Changed M4")
    inventory,_ = reference_inputs(coverage)
    roots = {r["id"]:r["position"] for r in inventory if r["id"] in rules["panel"]}
    compare(sorted(rules["panel"]),sorted(roots))
    boards = {k:p for k,p in roots.items() if k in lock["regression"]["accepted"]}
    missing = [k for k in roots if k not in boards]
    compare(["win44","wraith42"],missing)
    compare([{"status":"unsupported"}]*2,run_search(control/"checks",[request(k,roots[k]) for k in missing]))
    goals = {r["id"]:{route_key(t["action"]) for t in r["rows"] if t["proofs"]==[True]}
             for r in proofs if r["id"] in boards}
    compare(sorted(boards),sorted(goals))
    return control/"checks",boards,goals,missing


def timed(godot,verified,out,boards):
    # The actual background ticket always requests five. Recover the earlier
    # completed forecasts from the same search without changing that ticket.
    batches = []
    for i in range(2):
        keys = list(boards)[::1 if i==0 else -1]
        tasks = [play_request(request(k+"."+str(j),boards[k],ms=7000))
                 for j in range(3) for k in keys[j:]+keys[:j]]
        rows,_ = run(godot,verified,out,"roots"+str(i),PLAYER,tasks)
        batches.append((tasks,rows))
    save(out/"commit.json",[dict(inputs=sha(t),decisions=sha(r)) for t,r in batches])
    print("Saved both timed batches",flush=True)
    return batches


def check_roots(exe,boards,goals,batches):
    expected = dict(zip(boards,run_search(exe,[request(k,p) for k,p in boards.items()])))
    previous = read(Q/"timing.json")["cases"]
    lines,report = {},{}
    for batch,(tasks,rows) in enumerate(batches):
        for t,r in zip(tasks,rows):
            k = t["id"].split(".")[0]
            check_play(t,r,expected[k])
            s = r["search"]
            require(0<r["elapsed_us"]<=7000000 and (early_win(s) if k=="race" else complete(s,5)),k)
            require(route_key(route(r["played"])) in goals[k],"Missed tactical objective "+k)
            f = raw(s)
            line = f["line"]
            compare(lines.setdefault(k,line),line)
            compare([notation(a) for a in line],previous[k]["5"]["line"])
            for it in f["iterations"][2:]:
                compare(previous[k][str(it["depth"])]["line"],[notation(a) for a in it["line"]])
            if k=="cannon34":
                require(not any(a["kind"] for a in line[::2]),"Review the new delayed threat")
            if k=="quarterly100":
                holds = {route_key(m["action"]) for m in read(Q/"checks.json")["proof"]["impact"]
                         if m["survive_to_impact"]==1}
                require(route_key(route(r["played"])) in holds,"Impact loss")
            entry = report.setdefault(k,dict(line=[notation(a) for a in line],value=int(f["value"]),
                work=f["resolutions"],search=sha(f),times=[[],[]]))
            entry["times"][batch].append(r["elapsed_us"])
    require(all(len(times)==3 for r in report.values() for times in r["times"]),"Incomplete batch")
    return lines,report


def challenge(godot,verified,out,exe,boards,lines):
    committed = read(out/"commit.json")
    compare(committed,[dict(inputs=sha(read(out/f"roots{i}/in.json")),
                            decisions=sha(read(out/f"roots{i}/out.json"))) for i in range(2)])
    def branch(k,prefix,**args):
        save(out/"prefix.json",dict(prefix=prefix,**args))
        return helper(godot,out,"dupre_m4_branch.gd","BRANCH ",out/(k+".json"),out/"prefix.json")

    prefixes,starts = {},{}
    for k,name in CHALLENGES.items():
        save(out/(k+".json"),dict(position=boards[k]))
        primary = lines[k][:1]
        if k=="promotion":
            save(out/"selected.json",primary)
            result, = helper(godot,out,"dupre_exam_challenges.gd","CHALLENGE ",
                             out/"promotion.json",out/"selected.json","race_control")
            require(result["first_promotion_or_king_result"]==1,"Unproven promotion")
        chosen = branch(k,primary,challenge=name)
        require(chosen["challenge"] and chosen["position"]["current_turn"]==boards[k]["current_turn"],
                "No legal challenge")
        prefixes[k] = primary+[chosen["challenge"]]
        starts[k] = chosen["position"]
    # The two batches agreed. Replay a new, independent thought per challenge per batch.
    tasks = [request(k+"."+str(i),pos,ms=7000) for i in range(2) for k,pos in starts.items()]
    replies,_ = run(godot,verified,out,"answers",PLAYER,[play_request(t) for t in tasks])
    expected = run_search(exe,[request(k,p) for k,p in starts.items()])
    remaining = run_search(exe,[request(k,p,3) for k,p in starts.items()])
    continuations = {}
    checks = []
    for (k,p),s in zip(starts.items(),remaining):
        require(complete(s,3),"Missing continuation")
        continuations[k] = [notation(a) for a in s["line"]]
        checks.append(dict(id=k,position=p,lines=[dict(label="three",trial=False,moves=s["line"],value=s["value"])]))
    replay(godot,out,"remaining",checks)
    report = {}
    previous = read(Q/"timing.json")["m4"]["answers"]
    # Each fresh CPU thought derives new public random streams from the
    # current position. Both challenges are deterministic. Also replay the
    # unchanged branch snapshot and require exactly the same search.
    public = [dict(t,position=r["public"],ms=-1) for t,r in zip(tasks,replies)]
    compare(expected*2,run_search(exe,public),"fresh public sample")
    for t,r,s in zip(tasks,replies,expected*2):
        require(not s["assumptions"]["samples"],"Stochastic challenge")
        check_play(dict(t,position=dict(t["position"],random_states=r["public"]["random_states"])),r,s)
        require(complete(r["search"],5) and 0<r["elapsed_us"]<=7000000,"Incomplete fresh reply")
        k = t["id"].split(".")[0]
        move = route(r["played"])
        compare(continuations[k][0],notation(move))
        post = branch(k,prefixes[k]+[move],immediate=True)
        require(post["immediate"]["status"]=="holds","Immediate loss after challenge")
        if k=="promotion":
            fact = post["facts"][-1]
            require(fact["type_before"]=="pawn" and fact["type_at_target"]=="queen"
                    and move.get("promotion")=="queen","Promotion not executed")
        for depth in (3,4,5):
            prior = previous[k+"."+str(depth)]
            compare(prior["answer"],notation(move))
            compare(prior["challenge"],notation(prefixes[k][-1]))
            require(prior["holds"],"Changed challenge objective")
        entry = report.setdefault(k,dict(expected=notation(lines[k][1]),challenge=notation(prefixes[k][-1]),
                        predicted=route_key(lines[k][1])==route_key(prefixes[k][-1]),
                        answer=notation(move),remaining=continuations[k],search=sha(s),times=[]))
        entry["times"].append(r["elapsed_us"])
    return prefixes,report


def alternatives(godot,out,exe,boards,lines,prefixes):
    # After the first move the opponent has four plies left in the original five.
    # Compare legal alternatives at full windows in a new search from that side.
    tasks = [dict(id=k,position=boards[k],roots=True,lines=[
        dict(label="start",trial=False,moves=lines[k][:1],value=None)]) for k in CHALLENGES]
    starts = replay(godot,out,"after_first",tasks)
    tests = [request(r["id"],r["lines"]["start"]["first"]["position"],depth=4) for r in starts]
    normal = run_search(exe,tests)
    exact = run_search(exe,[dict(t,exact=True) for t in tests])
    result = {}
    save(out/"alternatives.json",exact)
    for t,ordered,full in zip(tests,normal,exact):
        k = t["id"]
        require(complete(ordered,4),"Missing opponent search")
        compare_bounds(ordered,full)
        table = full["tables"][-1]
        def score(move):
            r, = [x for x in table if route_key(x["action"])==route_key(move)]
            return int(r["value"])
        best = int(full["value"])
        predicted = score(lines[k][1])
        actual = score(prefixes[k][1])
        result[k] = dict(legal=len(table),forecast=predicted,challenge=actual,best=best,
                         leaders=[notation(r["action"]) for r in table if r["value"]==best],
                         higher=sum(r["value"]>actual for r in table),table=sha(full))
    return result


def inputs():
    files = [Path("tools")/n for n in ("check_dupre_slime_planning.py","time_dupre_native_coverage.py",
             "time_dupre_native_depth.py","dupre_m4_branch.gd","dupre_exam_challenges.gd",
             "grade_dupre_m4.py","dupre_native_quarterly.py")]
    files += [M4,MATERIAL,Q/"timing.json",Path("scripts/ai/dupre_ai_brain.gd")]
    return {str(p):digest(p) for p in files}


def stable_report(data):
    return dict(data,**{k:{key:{f:v for f,v in row.items() if f!="times"} for key,row in data[k].items()}
                        for k in ("roots","challenges")})


def measure(godot,coverage,verified,cargo,out):
    require(out!=Path.cwd() and Path.cwd() not in out.parents,"Use a fresh temporary directory")
    out.mkdir(parents=True)
    files = inputs()
    exe,boards,goals,missing = panel(godot,coverage,verified,cargo,out)
    batches = timed(godot,verified,out,boards)
    lines,results = check_roots(exe,boards,goals,batches)
    prefixes,answers = challenge(godot,verified,out,exe,boards,lines)
    scores = alternatives(godot,out,exe,boards,lines,prefixes)
    compare(files,inputs(),"inputs changed")
    report = dict(sources=files,boards=sha(boards),missing=missing,roots=results,challenges=answers,
                  alternatives=scores)
    save(out/"planning.json",report)
    compare(stable_report(read(ARCHIVE)),stable_report(report))
    print("Partial Slime M4 replay matched. No new planning credit.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",required=True)
    for field in ("coverage","verified","cargo","out"):
        parser.add_argument("--"+field,type=Path,required=True)
    args = parser.parse_args()
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),args.cargo.resolve(),args.out.resolve())

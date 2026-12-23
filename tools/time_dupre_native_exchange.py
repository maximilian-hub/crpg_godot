"""Time the control, trade-down and danger-only players with the same CPU handoff."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import check_play, complete, early_win, notation, route_key
from dupre_native_depth import play_request
from dupre_native_exchange import EX, PLAYER, goals, inputs, query, search_chunks
from dupre_supplement import digest, move, read, require, save, sha
from grade_dupre_m4 import helper
from run_dupre_native_exchange import protocol
from run_dupre_native_generator import output
from run_dupre_native_search import decision, group
from time_dupre_native_depth import TRIALS, raw, route

ARMS = (0,4,5)


def schedule(boards):
    batch = []
    names = list(boards)
    for i,(kind,work,ms) in enumerate(TRIALS):
        for name in names[i:]+names[:i]:
            shift = (i+names.index(name))%3
            for d in [3,4,5][shift:]+[3,4,5][:shift]:
                j = (shift+d)%3
                for m in ARMS[j:]+ARMS[:j]:
                    tag = f"{name}.{m}.{d}.{kind}.{i}"
                    batch.append(play_request(query(tag,boards[name],m,d,work,ms)))
    return batch


def freeze(godot,previous,out):
    boards = inputs(previous)
    evidence = read(out/"checks.json")
    compare(read(EX/"checks.json"),evidence,"archived checks")
    compare(evidence["protocol"],protocol(boards),"verification")
    proofs = evidence["paired"]["sparse"]["proofs"]
    samples = read(out/"sparse/grade.out")
    require(sha([query(r["id"],r["position"],0) for r in samples])==
            evidence["paired"]["sparse"]["inputs"],"Changed sparse boards")
    boards.update({r["id"]:r["position"] for r in samples if r["id"] in proofs})
    builds = read(out/"builds.json")
    ext = builds["extension"]
    require(digest(out/"checks")==builds["checks"]["binary"] and
            digest(out/"ext/libdupre_search.dylib")==ext["library"] and
            output(godot,"--version")==ext["godot"],"Changed build")
    batch = schedule(boards)
    files = [Path(__file__).resolve().relative_to(Path.cwd()),Path("tools/dupre_m4_protocol.json"),
             Path("tools/grade_dupre_m4.py"),Path("tools/dupre_m4_branch.gd"),Path("tools/dupre_exam_challenges.gd")]
    lock = dict(sources={str(p):digest(p) for p in files},checks=digest(out/"checks.json"),
                config=digest(out/"ext/search.gdextension"),build=ext,batch=sha(batch),arms=list(ARMS),
                trials=list(map(list,TRIALS)),goals=sha(goals(previous)))
    return boards,batch,lock


def summarize(previous,out,boards,batch,rows):
    expected = goals(previous)
    sparse = read(out/"checks.json")["paired"]["sparse"]["proofs"]
    expected.update({k:v["holds"] for k,v in sparse.items()})
    keys = sorted({(t["id"].split(".")[0],t["exchange"],t["depth"],t["work"]) for t in batch})
    ref = search_chunks(out/"checks",[query(k,boards[k],m,d,w) for k,m,d,w in keys])
    known = dict(zip(keys,ref))
    groups = defaultdict(list)
    require(len(batch)==len(rows),"Missing trials")
    for t,row in zip(batch,rows):
        name,m,d,kind,_ = t["id"].split(".")
        check_play(t,row,known[name,int(m),int(d),t["work"]])
        groups[name,m,d,kind].append(row)
    report = {}
    for name in boards:
        def passes(row):
            return notation(route(row["played"])) in expected[name]
        report[name] = {}
        for m in map(str,ARMS):
            report[name][m] = {}
            for d in ("3","4","5"):
                work,clock,full = [groups[name,m,d,k] for k in ("work","seven","full")]
                require((len(work),len(clock),len(full))==(2,3,1),"Missing repeat")
                compare(decision(work[0]),decision(work[1]),"fixed work")
                s = full[0]["search"]
                report[name][m][d] = dict(line=[notation(a) for a in raw(s)["line"]],score=s["value"],
                    work=s["resolutions"],extra=s.get("exchange",{}).get("work",0),
                    cap_depth=work[0]["search"]["depth"],cap_move=move(work[0]["played"]),cap_pass=passes(work[0]),
                    moves=[move(r["played"]) for r in clock],times_us=[r["elapsed_us"] for r in clock],
                    passes=sum(map(passes,clock)),overruns=sum(r["elapsed_us"]>7000000 for r in clock),
                    completed=sum(complete(r["search"],int(d)) and r["elapsed_us"]<=7000000 for r in clock),
                    early=sum(early_win(r["search"]) and r["elapsed_us"]<=7000000 for r in clock),
                    stops=[r["search"]["stop"] for r in clock if r["search"]["stop"]])
    return report


def challenges(godot,out,boards,cases,actions):
    # Challenge the saved decisions only after the entire batch is on disk.
    # Reuse equivalent branches but give each policy and depth a fresh CPU.
    tasks = []
    context = {}
    report = {}
    for name,challenge in [("cannon158","Qb8"),("promotion","f2")]:
        original = out/(name+".json")
        save(original,dict(position=boards[name]))
        prefix = cases[name]["0"]["5"]["line"][0]
        root = route(next(r["played"] for r in actions if r["id"].startswith(name+".0.5.seven.")))
        require(notation(root)==prefix,"Changed original")
        save(out/"branch.json",dict(prefix=[root],challenge=challenge))
        branch = helper(godot,out,"dupre_m4_branch.gd","BRANCH ",original,out/"branch.json")
        require(branch["challenge"] and not branch["terminal"],"Unavailable challenge")
        if name=="promotion":
            save(out/"selected.json",[root])
            proof, = helper(godot,out,"dupre_exam_challenges.gd","CHALLENGE ",original,out/"selected.json","race_control")
            require(proof["first_promotion_or_king_result"]==1,"Promotion failed")
        for m in ARMS:
            for d in (3,4,5):
                tag = f"{name}.{m}.{d}"
                runs = [r for r in actions if r["id"].startswith(tag+".seven.")]
                require(len(runs)==3 and all(complete(r["search"],d) and route(r["played"])==root
                        and r["elapsed_us"]<=7000000 for r in runs),"Review different challenge roots")
                tasks.append(play_request(query(tag,branch["position"],m,d,ms=7000)))
                context[tag] = (original,[root,branch["challenge"]],runs)
    for row in group(godot,out/"replies",tasks,PLAYER,"play"):
        tag = row["id"]
        name,_,depth = tag.split(".")
        original,prefix,runs = context[tag]
        answer = route(row["played"])
        require(row["search"]["execution_matches"] and complete(row["search"],int(depth)) and
                row["elapsed_us"]<=7000000,"Incomplete followup")
        save(out/"branch.json",dict(prefix=prefix+[answer],immediate=True))
        post = helper(godot,out,"dupre_m4_branch.gd","BRANCH ",original,out/"branch.json")
        predicted = [raw(r["search"])["line"][1:3] for r in runs]
        holds = post["immediate"]["status"]=="holds"
        if name=="promotion":
            holds &= answer.get("promotion")=="queen" and post["facts"][-1]["type_at_target"]=="queen"
        report[tag] = dict(answer=notation(answer),holds=holds,forecast=sum(
            len(pair)==2 and route_key(pair[0])==route_key(prefix[1]) and route_key(pair[1])==route_key(answer)
            for pair in predicted))
    for r in actions:
        if r["id"].startswith("cannon34.") and ".seven." in r["id"]:
            require(not any(a["kind"] for a in r["search"]["line"] if a["color"]==boards["cannon34"]["current_turn"]),
                    "Review newly predicted mortar attack")
    return dict(answers=report,shot=False,missing=[k for k in read("tools/dupre_m4_protocol.json")["panel"]
                                                 if k not in boards])


def measure(godot,previous,verified,out):
    out.mkdir(parents=True)
    boards,batch,lock = freeze(godot,previous,verified)
    save(out/"protocol.json",lock)
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(verified/"ext/search.gdextension")
    rows = group(godot,out/"play",batch,PLAYER,"play")
    save(out/"commit.json",dict(inputs=sha(batch),outputs=sha(rows)))
    print("Saved",len(rows),"decisions",flush=True)
    cases = summarize(previous,verified,boards,batch,rows)
    save(out/"cases.json",cases)
    m4 = challenges(godot,out,boards,cases,rows)
    compare(lock,freeze(godot,previous,verified)[2],"changed during trials")
    result = dict(protocol=lock,outputs=sha(rows),cases=cases,m4=m4)
    with (out/"timing.json").open("w") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    for m in ARMS:
        deep = [r[str(m)]["5"] for r in cases.values()]
        print(m,"completed",sum(r["completed"] for r in deep),"slowest",max(max(r["times_us"]) for r in deep))


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--coverage",type=Path,required=True)
    ap.add_argument("--verified",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args = ap.parse_args()
    path = args.out.resolve()
    require(Path.cwd() not in path.parents and path!=Path.cwd(),"Use a temporary directory")
    measure(args.godot,args.coverage.resolve(),args.verified.resolve(),path)

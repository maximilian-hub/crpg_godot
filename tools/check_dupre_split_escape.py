"""Is a loss inevitable, or is it the result of a poor Split response?"""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import analyze,layout,verify
from check_dupre_native import compare
from check_dupre_resistance import ARCHIVE as HISTORY,LIMITS
from dupre_engine_cases import ORACLE,all_actions
from dupre_grants import advance,name
from dupre_proofs import goal
from dupre_supplement import coordinate,digest,read,require,save,sha
from play_dupre_pairs import restore
from prove_dupre_pairs import BASE
from run_dupre_wraith_targets import integers

PLAN = HISTORY.parent/"split.json"
ARCHIVE = HISTORY.parent/"split-checked.json"
FOCUS = "cannon-slime-white"
FIRST = 102


def choose(owner,attacker,rows):
    require(owner in ("white","black") and attacker in ("white","black"),"Unknown sides")
    require(rows and set(rows)<={"won","survives","open"},"Invalid children")
    wanted = "won" if owner==attacker else "survives"
    if wanted in rows: return wanted
    if "open" in rows: return "open"
    return "survives" if wanted=="won" else "won"


def expand(step,answers,states):
    if step["status"]=="completed":
        compare(None,step["state"]["choice"])
        p = step["state"]["position"]
        key = sha(p)
        compare(states.setdefault(key,p),p)
        return dict(position=key,answers=answers)
    compare("pending",step["status"])
    choice = step["state"]["choice"]
    compare(["black","split"],[choice["owner"],choice["kind"]])
    compare(choice["options"],[v["command"]["option"] for v in step["answers"]])
    return dict(owner=choice["owner"],kind=choice["kind"],options=[
        expand(v,answers+[v["command"]["option"]],states) for v in step["answers"]])


def leaves(node):
    if "position" in node:
        yield node
    else:
        for child in node["options"]: yield from leaves(child)


def collapse(node,results):
    if "position" in node: return results[node["position"]]["status"]
    return choose(node["owner"],"white",[collapse(v,results) for v in node["options"]])


def actions(godot,out,boards):
    out.mkdir()
    inputs = [dict(id=k,position=p,lines={}) for k,p in boards.items()]
    rows = integers(all_actions(godot,out,inputs))
    for r in rows:
        compare(boards[r["id"]],r["initial"]["position"])
        compare(r["initial"]["legal"],[v["command"]["action"] for v in r["roots"]])
    return {r["id"]:r["roots"] for r in rows}


def settle(godot,out,initial):
    black = actions(godot,out/"primary",dict(start=initial))["start"]
    choices,states = {},{}
    for a in black:
        key = name(a["command"]["action"])
        require(key not in choices,"Duplicate primary")
        choices[key] = expand(a,[],states)
    boards = {k:v for k,v in states.items() if not v["battle"]["over"]}
    require(all(v["current_turn"]=="white" for v in boards.values()),"Unexpected extra turn")
    replies = actions(godot,out/"attacks",boards)
    formations,prompts,jobs = {},{},[]
    for k,steps in replies.items():
        for a in steps:
            if a["status"]!="pending": continue
            move = dict(a["command"]["action"])
            compare("white",move.pop("color"))
            action = name(move)
            code = k+"/"+action
            require(code not in prompts,"Duplicate contact")
            prompts[code] = expand(a,[],formations)
            jobs.append(dict(id=code,position=boards[k],moves=[move],cost=50))
    (out/"policy").mkdir()
    policy = advance(godot,out/"policy",jobs)
    for r in policy:
        node = prompts[r["id"]]
        turn, = r["turns"]
        options = [v["option"] for v in turn["answers"]]
        hit, = [t for t in leaves(node) if t["answers"]==options]
        compare(formations[hit["position"]],r["position"])
        node["ordinary"] = options
    return choices,states,prompts,formations,sha([black,replies,policy])


def resolve(godot,trial,out,boards,depth):
    results = {}
    tasks = {}
    for k,p in boards.items():
        if p["battle"]["over"]:
            result = p["battle"]["result"]
            results[k] = dict(status="won" if result=="white" else "survives",terminal=result)
        else: tasks[k] = goal(p,"white",True,depth,limit=LIMITS[0])
    labels = list(tasks)
    for i in range(0,len(labels),16):
        jobs = {k:tasks[k] for k in labels[i:i+16]}
        answers = analyze(trial/"analysis",jobs)
        first = {k:dict(work=v["work"],status=v["status"]) for k,v in answers.items()}
        extra = {k:dict(jobs[k],limit=LIMITS[-1]) for k,v in answers.items() if v["status"]=="limit"}
        if extra:
            jobs.update(extra)
            answers.update(analyze(trial/"analysis",extra))
        with TemporaryDirectory(dir=out) as tmp:
            proofs = verify(godot,Path(tmp)/"checked",jobs,answers)
        for k,v in answers.items():
            item = results[k] = dict(status="open",initial=first[k],work=v["work"],final=v["status"])
            if k in proofs:
                proof = proofs[k]
                row = proof["summary"]
                item.update(status=v["status"],certificate=sha(proof),
                            coverage={z:row[z] for z in ("actions","prompts","leaves","results")})
                if proof["side"]==boards[k]["current_turn"]: item["first"] = name(row["roots"][0]["action"])
        print(depth,i,len(proofs),len(jobs),dict(Counter(t["status"] for t in results.values())),flush=True)
    compare(set(results),set(boards))
    return results


def notation(answers):
    return " ".join(coordinate(v) for v in answers)


def contact(node,results):
    outcomes = {notation(t["answers"]):results[t["position"]]["status"] for t in leaves(node)}
    compare(len(outcomes),len(list(leaves(node))))
    status = collapse(node,results)
    ordinary = notation(node["ordinary"])
    return dict(status=status,ordinary=ordinary,policy=outcomes[ordinary],outcomes=outcomes,
                evidence={notation(t["answers"]):t["position"] for t in leaves(node)})


def audit(godot,finder,trial,played,out):
    version = layout(finder,trial)["version"]
    earlier = read(HISTORY)
    compare(earlier["meta"]["version"],version)
    job, = read(played/FOCUS/"in.json")
    stamp,turns = restore(played,FOCUS,job)
    compare(read(BASE)["series"]["games"][FOCUS],stamp)
    compare(107,len(turns))
    p = turns[FIRST-2]["settled"]
    t = turns[FIRST-1]
    compare(["black",-999994],[p["current_turn"],t["forecast"]["value"]])
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        options,states,prompts,children,playback = settle(godot,Path(temp),p)
    before = resolve(godot,trial,out,states,5)
    after = resolve(godot,trial,out,children,4)
    defenses = {k:collapse(node,before) for k,node in options.items()}
    status = choose("black","white",list(defenses.values()))
    prior = earlier["games"][FOCUS]["checked"][str(FIRST)]["status"]
    if prior!="open" and status!="open": compare(prior,status)
    actual = name(t["played"])
    case = options[actual]
    compare(sha(t["settled"]),case["position"])
    incoming = turns[FIRST]
    move = name(incoming["played"]).split("=")[0]
    played = prompts[case["position"]+"/"+move]
    answers = [t["option"] for t in incoming["played"]["choices"]]
    reached, = [v for v in leaves(played) if v["answers"]==answers]
    compare(sha(incoming["settled"]),reached["position"])
    pairs = {}
    for key,tree in options.items():
        for leaf in leaves(tree):
            label = (key+" "+notation(leaf["answers"])).strip()
            active = leaf["position"]
            for tag,node in prompts.items():
                anchor,attack = tag.split("/")
                if anchor!=active: continue
                entry = contact(node,after)
                if before[active]["status"]=="survives":
                    require(entry["status"]!="won","Contradiction in reply strategy")
                pairs[label+"/"+attack] = entry
    record = dict(plan=digest(PLAN),method=digest(Path(__file__)),source=digest(HISTORY),oracle=digest(ORACLE),
                replay=playback,initial=sha(p),status=status,defenses=defenses,choices=options,
                actual=dict(move=actual,response=move,answered=notation(answers)),
                splits=pairs,tests=dict(defense=before,split=after))
    save(out/"boards.json",dict(states=states,children=children))
    save(out/ARCHIVE.name,record)
    print(status,defenses,record["actual"])
    for k,r in pairs.items(): print(k,r["status"],r["ordinary"],r["policy"],Counter(r["outcomes"].values()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","finder","trial","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    audit(*(getattr(args,k).resolve() for k in keys))

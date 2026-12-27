"""Compare forecasts, model reactions and every legal response to a Raise Dead."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_gain_wide import ORACLE
from dupre_native_controls import position, unit
from dupre_supplement import digest, read, require, save, sha
from run_dupre_native_settlement import native
from run_dupre_wraith_targets import integers

ROOT = Path("tools/dupre_engine/raise")
STOP = ROOT.parent/"arena/stopped.json"
CHOICES = ROOT/"choices.gd"
SCORES = ROOT/"placement.gd"
PROTOCOL = ROOT/"protocol.json"
REPORT = ROOT/"placements.json"


def other(c):
    return {"white":"black","black":"white"}[c]


def flip(task):
    """Reverse forward motion, color and squares. IDs remain opaque."""
    def square(q): return [7-q[0],q[1]]
    copy = deepcopy(task)
    p,m = copy["position"],copy["move"]
    require(not p["tile_effects"] and not p["autonomous_entities"] and
            p["lunacy"]==position("white",[])["lunacy"],"Unmapped asymmetric state")
    p["current_turn"] = other(p["current_turn"])
    for a in p["pieces"]:
        require(not a["custom"],"Unmapped custom payload")
        a["color"] = other(a["color"])
        a["coordinate"] = square(a["coordinate"])
    last = p.get("last_move")
    if last:
        for k in ("from","to"): last[k] = square(last[k])
        last["piece_color"] = other(last["piece_color"])
    for k in ("from","target"): m[k] = square(m[k])
    m["color"] = other(m["color"])
    m["path"] = list(map(square,m["path"]))
    return copy


def probe(label,major=None,king=False,extra=(),hp=1,power=1):
    def w(t,r,c,**kw): return unit(t,"white",r,c,has_moved=True,**kw)
    def b(t,r,c,**kw): return unit(t,"black",r,c,has_moved=True,**kw)
    knight = w("knight",5,2)
    pieces = [w("necromancer_king",7,5,current_hp=hp,max_hp=2),knight,
              b("classic_king",0,7),b("bishop",4,4)]
    if major: pieces.extend([w(major,7,3),b("rook",0,3)])
    if king: pieces.append(b("rook",0,5,attack_power=power))
    pieces.extend(extra)
    p = position("white",sorted(pieces,key=lambda a:a["coordinate"]))
    m = {"piece_id":knight["id"],"kind":0,"piece_type":"knight","color":"white",
         "from":[5,2],"path":[[4,4]],"target":[4,4]}
    return dict(id=label,position=p,move=m)


def examples():
    f = read(STOP)["diagnosis"]["observed"]
    original = dict(id="record",move=f["move"],position=f["position"])
    cases = [original,probe("nothing"),probe("rook","rook"),probe("queen","queen"),
             probe("second","queen",extra=[unit("rook","black",7,0)]),
             probe("defended","rook",extra=[unit("bishop","white",6,4)]),
             probe("blocked","queen",extra=[unit("pawn","white",6,3)]),
             probe("occupied","queen",extra=[unit("pawn","white",3,3)]),
             probe("king",king=True),probe("king_queen","queen",True),
             probe("king_rook","rook",True),
             probe("tough","queen",True,hp=2),probe("power","queen",True,hp=2,power=2)]
    mirrored = [dict(flip(t),id=t["id"]+"_flip") for t in cases]
    return cases+mirrored


def expand(godot,folder,tasks,script=None):
    rows = integers(group(godot,folder/"oracle",tasks,script or resource(CHOICES)))
    trees = {r["id"]:r["tree"] for r in rows}
    compare(len(tasks),len(trees))
    return trees


def walk(tree,path=()):
    yield path,tree
    for i,child in enumerate(tree.get("children",[])):
        yield from walk(child,path+(i,))


def options(node):
    return node["state"]["choice"]["options"]


def node_at(tree,path):
    for i in path:
        tree = tree["children"][i]
    return tree


def pending(trees):
    return {(k,path):n for k,t in trees.items() for path,n in walk(t) if "state" in n}


def responses(tree,path):
    out = []
    node = tree
    for i in path:
        c = node["state"]["choice"]
        out.append(dict(owner=c["owner"],kind=c["kind"],option=options(node)[i]))
        node = node["children"][i]
    return out


def notation(q):
    return chr(97+q[1])+str(8-q[0])


def trace(tree,path):
    return " ".join(notation(r["option"]) for r in responses(tree,path))


def pick(tree,label):
    path = ()
    node = tree
    while "state" in node:
        i = options(node).index(node[label])
        path += (i,)
        node = node["children"][i]
    return path


def model(godot,folder,tasks,trees,script=None):
    """One independent game for each prior history. Force only the prefix."""
    by_id = {t["id"]:t for t in tasks}
    jobs = {}
    for k,path in pending(trees):
        forced = [a["option"] for a in responses(trees[k],path)]
        jobs[k,path] = dict(by_id[k],id=sha([k,path]),force=forced)
    actual = integers(group(godot,folder/"model",list(jobs.values()),script or resource(CHOICES),"play"))
    for ((k,prefix),job),row in zip(jobs.items(),actual):
        node = trees[k]
        for j,step in enumerate(row["steps"]):
            c = node["state"]["choice"]
            compare([c["piece_id"],c["owner"],options(node)],
                    [step["caller"],step["owner"],step["options"]],k)
            compare(node.setdefault("live",step["live"]),step["live"])
            compare(job["force"][j] if j<len(prefix) else step["live"],step["used"])
            node = node["children"][options(node).index(step["used"])]
        require(len(row["steps"])>len(prefix),k+" missing live reply")
        compare(node["position"],row["position"],k+" leaf")
    return dict(prompts=len(jobs),calls=sum(len(r["steps"]) for r in actual),
                inputs=sha(list(jobs.values())),outputs=sha(actual))


def judgments(exe,trees,which="ordinary",score="base"):
    nodes = list(pending(trees).values())
    tasks = [dict(id=str(i),state={k:v for k,v in n["state"].items() if k!="legal"})
             for i,n in enumerate(nodes)]
    checks = native(exe,"judgment",tasks)
    for node,j in zip(nodes,checks):
        compare(node[which],j["policy"])
        compare(node["rescue"][score],j["values"])
    return dict(cases=len(nodes),targets=sum(len(options(n)) for n in nodes),
                inputs=sha(tasks),outputs=sha(checks))


def choices(trees):
    for node in pending(trees).values():
        survey = node["rescue"]
        node["shield"] = survey["best"]
        for key in ("base","scores","saved"): compare(len(options(node)),len(survey[key]))
        require(all(o in options(node) for o in (node["ordinary"],node["shield"],node["live"])),
                "Ineligible reaction")
        for a,b,ids in zip(survey["base"],survey["scores"],survey["saved"]):
            costs = {p["id"]:dict(queen=36,rook=20).get(p["type"]) for p in node["state"]["position"]["pieces"]}
            compare(a+100*sum(costs[k] for k in ids),b)


def defense(godot,out,tasks,trees):
    """Every legal primary and its subsequent choices after each synthetic answer."""
    todo,leaves = {},{}
    for task in tasks:
        k = task["id"]
        if k.startswith("record"): continue
        p = task["position"]
        t = trees[k]
        compare(p["current_turn"],t["state"]["choice"]["owner"])
        for i,node in enumerate(t["children"]):
            board = node["position"]
            compare(other(p["current_turn"]),board["current_turn"])
            m = {n:v for n,v in task["move"].items() if n!="piece_type"}
            m.update(choices=responses(t,(i,)),winner="",next=board["current_turn"])
            todo[k,i] = dict(id=sha([k,i]),position=p,played=m)
            leaves[k,i] = board
    results = []
    jobs = list(todo.values())
    for i in range(0,len(jobs),64):
        results.extend(integers(group(godot,out/("defense"+str(i)),jobs[i:i+64],resource(ORACLE))))
    findings = {}
    for (key,task),row in zip(todo.items(),results):
        compare([leaves[key],task["played"]],[row["settled"],row["played"]])
        losses = [r["move"] for r in row["replies"] if not r["grade"]["safe"]]
        compare(int(not losses),row["worst"]["safe"])
        findings[key] = losses
    return findings,dict(tests=len(jobs),opposing=sum(len(r["replies"]) for r in results),
                         choices=sum(r["prompts"] for r in results),leaves=sum(r["leaves"] for r in results),
                         inputs=sha(jobs),outputs=sha(results))


def overview(trees,findings):
    snapshot = {}
    for k,t in trees.items():
        endings = {}
        for label in ("ordinary","live","shield"):
            path = pick(t,label)
            row = dict(route=trace(t,path))
            if len(path)==1:
                row.update(defeats=findings[k,path[0]])
            endings[label] = row
        snapshot[k] = dict(picks=endings,saves=[notation(o) for o,pieces in zip(options(t),t["rescue"]["saved"]) if pieces])
        if k.startswith("record"):
            require(len(options(t))==7 and all(len(options(n))==6 for n in t["children"]),
                    "Incomplete dual raise")
            side = t["state"]["choice"]["owner"]
            compare(other(side),t["state"]["position"]["current_turn"])
            for n in t["children"]: compare(other(side),n["state"]["choice"]["owner"])
            continue
        label = k.removesuffix("_flip")
        compare(label in ("rook","queen","defended","king_queen","king_rook","tough","power"),
                bool(snapshot[k]["saves"]),k+" rescue")
        if label=="occupied":
            require([4 if k.endswith("_flip") else 3,3] not in options(t),k+" illegal square")
        compare([],endings["ordinary"]["defeats"])
        for v in ("live","shield"):
            expected = ("f1f8" if k.endswith("_flip") else "f8f1")
            compare([expected] if label in ("king_queen","king_rook","power") else [],endings[v]["defeats"],k)
    f = read(STOP)["diagnosis"]["observed"]
    compare([f["actual"],f["expected"]],[trees["record"]["live"],trees["record"]["ordinary"]])
    counts = Counter()
    for n in pending(trees).values():
        counts["ordinary_differs"] += int(n["ordinary"]!=n["live"])
        counts["shield_differs"] += int(n["shield"]!=n["live"])
    return dict(comparison=dict(counts),cases=snapshot)


def diagnose(godot,book,out):
    out.mkdir()
    tasks = examples()
    engine,guard,build = players(book)
    with TemporaryDirectory(dir=out) as folder:
        stage = Path(folder)
        trees = expand(godot,stage,tasks)
        judge = judgments(engine/"checks",trees)
        compare(judge,judgments(guard/"checks",trees))
        actual = model(godot,stage,tasks,trees)
        choices(trees)
        facts,stats = defense(godot,stage,tasks,trees)
        result = overview(trees,facts)
    save(out/"trees.json",trees)
    record = dict(phase=read(PROTOCOL)["phase"],source=build["source"],inputs=sha(tasks),tree=sha(trees),
                  checks=judge,players=actual,answers=stats,reports=result,
                  files={str(p):digest(p) for p in (Path("tools")/Path(__file__).name,PROTOCOL,STOP,CHOICES,SCORES,ORACLE)})
    save(out/REPORT.name,record)
    return dict(checks=judge,players=actual,answers=stats,comparison=result["comparison"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(diagnose(args.godot.resolve(),args.book.resolve(),args.out.resolve()))

"""Grade immediate reply exposure with turn ownership taken from the settled game."""
from pathlib import Path

from check_dupre_book_play import safety
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_grants import advance
from dupre_supplement import digest, sha
from run_dupre_wraith_targets import integers

RETAINED = Path("tools/dupre_engine/arena/retained.gd")


def risks(godot,out,items):
    returns,others,keys = {},{},{}
    for k,v in items.items():
        p,t,_ = v
        child = t["settled"]
        if child["battle"]["over"] or child["current_turn"]!=p["current_turn"]:
            others[k] = v
            continue
        key = sha([p,t["played"]])
        keys[k] = key
        returns[key] = dict(id=key,position=p,played=t["played"])
    facts,meta = safety(godot,out,others)
    todo = list(returns.values())
    checked = {}
    for i in range(0,len(todo),32):
        batch = group(godot,out/("returned"+str(i)),todo[i:i+32],resource(RETAINED))
        for r in integers(batch): checked[r["id"]] = r
    compare(list(returns),list(checked))
    for k,key in keys.items():
        p,t,_ = items[k]
        row = checked[key]
        compare([t["played"],t["settled"]],[row["played"],row["settled"]])
        a,b = row["start"],row["after"]
        facts[k] = dict(hp=b["hp"]-a["hp"],safe=b["safe"],material=b["material"]-a["material"],winner="")
    for k,r in facts.items(): r["retained"] = k in keys
    compare(set(items),set(facts))
    return facts,dict(meta,retained=len(checked),additional=sha(checked),judge=digest(RETAINED))


def first(godot,out,starts):
    folder = out/"first"
    folder.mkdir()
    turns = advance(godot,folder,list(starts.values()))
    questions,positions = {},{}
    for r in turns:
        k = r["id"]
        p = starts[k]["position"]
        m, = starts[k]["moves"]
        t, = r["turns"]
        compare(p["current_turn"],t["actor"])
        choices = [{f:v for f,v in a.items() if f!="searched"} for a in t["answers"]]
        action = {f:v for f,v in m.items() if f not in ("promotion","grant")}
        child = positions[k] = r["position"]
        action.update(color=t["actor"],choices=choices,winner=r["result"],next=child["current_turn"])
        questions[k] = p,dict(played=action,settled=child),0
    facts,meta = risks(godot,out,questions)
    return facts,meta,positions

"""Scheduled Wraith threats. All positions are authored controls."""
from copy import deepcopy

from dupre_wraith_play import defenses
from dupre_wraith_worker import ROOT as WORKER

ROOT = WORKER.parent/"horizon"


def board(side,length):
    p = deepcopy(defenses()["delay."+side])
    w, = p["autonomous_entities"]
    def at(r,c):
        return [r if side=="black" else 7-r,c]
    if length==6:
        marks = [(1,6)]
        w["custom"]["next_move_turn"] += 1
    elif length==8:
        w["coordinate"] = at(3,7)
        w["custom"]["next_move_turn"] -= 1
        marks = [(1,6),(1,5),(2,5)]
    else:
        raise ValueError("unexpected horizon")
    for i,sq in enumerate(marks):
        p["tile_effects"].append(dict(type="cursed_mark",id="effect_"+str(i+30),custom={},
            coordinate=at(*sq),owner_color=w["owner_color"],source_piece_id=w["source_piece_id"]))
    return p


def build(folder,arm,*,deep=False,patch=None,sanitize=False):
    from check_dupre_native import compare
    from dupre_native_depth import compile_checks
    from dupre_supplement import read
    from dupre_wraith_targets import apply, fingerprint, prior
    from dupre_wraith_worker import ARMS
    folder.mkdir()
    create,lock = ARMS[arm]
    src = create(folder)
    old = read(lock)["build"]
    compare(old["source"],fingerprint(src))
    if deep:
        # Diagnostic upper bound on the tiny authored boards only.
        header = src/"search.hpp"
        prior.substitute(header,header,[("int max_depth = 5;","int max_depth = 8;")])
    if patch:
        apply(src,ROOT/"urgency.patch")
        if patch=="strong":
            model = src/"judgment.cpp"
            prior.substitute(model,model,[("? -50 : 50;","? -100 : 100;"),
                ("Use one HP of evaluation","Use two HP of evaluation")])
        elif patch!="risk":
            raise ValueError("unknown score")
    exe,compiler = compile_checks(folder,src,sanitize)
    if not (deep or patch or sanitize): compare(old["compiler"],compiler)
    if sanitize: del compiler["binary"]
    return exe,dict(source=fingerprint(src),compiler=compiler)


def cases():
    inputs = {}
    for side in ("white","black"):
        for length in (6,8):
            pos = board(side,length)
            key = f"{length}.{side}"
            inputs[key] = pos
            shifted = deepcopy(pos)
            shifted["autonomous_entities"][0]["custom"]["next_move_turn"] += -1 if length==6 else 1
            inputs[key+".shift"] = shifted
            inputs[key+".clear"] = dict(pos,tile_effects=[])
    return inputs


def proofs(godot,out,inputs):
    from run_dupre_native_search import group
    tasks = []
    for k,p in inputs.items():
        length = int(k[0])
        t = dict(id=k,position=p,horizon=length)
        if k.count(".")==1:
            tasks.append(t)
        bait = "a2b3" if p["current_turn"]=="white" else "a7b6"
        if k.count(".")==1:
            tasks.append(dict(t,id=k+".prior",capture=bait,horizon=length-1))
            tasks.append(dict(t,id=k+".capture",capture=bait,shuffle=True))
        else:
            tasks.append(dict(t,capture=bait))
    rows = group(godot,out/"proof",tasks,"res://"+str(ROOT/"proof.gd"))
    return {r["id"]:r for r in rows}


def earlier(folder):
    """Reuse only Godot records matching the frozen trial, with no move labels sent to search."""
    from check_dupre_native import compare
    from dupre_supplement import read, sha
    from dupre_wraith_worker import CONTROL, LIMITS, boards_for_play
    inventory = {r["id"]:r for r in read(folder/"inventory/grade.out")}
    panel,_ = boards_for_play(inventory)
    truth = {r["id"]:r for r in read(folder/"safety/grade.out")}
    compare(read(CONTROL)["reference"]["oracle"],sha(truth))
    extra = read(folder/"ordering/safety/grade.out")
    compare(read(LIMITS/"order.json")["extra"],sha(extra))
    truth.update({r["id"]:r for r in extra})
    return inventory,panel,truth


def expensive_bait():
    """Stress the weight, independently of additional attacks from the bait."""
    panel = {}
    for side in ("white","black"):
        for length in (6,8):
            p = board(side,length)
            bait, = [u for u in p["pieces"] if u["type"]=="knight"]
            bait.update(type="queen",stunned=True,stun_timer=6)
            panel[f"{length}.{side}.queen"] = p
    return panel

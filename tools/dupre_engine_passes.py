"""Pure-core oracles and native settlement tests for reactions inside forced passes."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path

from build_dupre_engine import ROOT as ENGINE, checked
from check_dupre_native import compare
from dupre_native_controls import position, unit
from dupre_native_slime import cargo
from dupre_settlement_controls import shot
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith import walk
from dupre_wraith_limits import boundaries
from dupre_wraith_pursuit import ROOT as PURSUIT, extended
from run_dupre_mixed import probe
from run_dupre_native_search import group
from run_dupre_native_settlement import native
from run_dupre_wraith_pursuit import replay

ROOT = ENGINE/"passes"
ORACLE = PURSUIT/"oracle.gd"
LOCK = ROOT/"protocol.json"
ARCHIVE = ROOT/"rules.json"


def controls():
    rows = [dict(id=k,position=p,lines={}) for k,p in boundaries().items()]
    for side,enemy in (("white","black"),("black","white")):
        def at(r,c): return [r if side=="white" else 7-r,c]

        def asleep(kind,color,r,c,hp=3,**fields):
            return unit(kind,color,*at(r,c),max_hp=hp,current_hp=hp,stunned=True,stun_timer=8,**fields)

        def king(kind,color,r,**fields):
            if kind=="slime": fields.setdefault("custom",cargo())
            return asleep(kind+"_king",color,r,7,**fields)

        def add(label,own,other,*pieces,late=False,shots=(),remote=False):
            # Exactly one move. The opposing army cannot act. Its pass
            # advances the clock so the mortar lands on return to this side.
            # For a second pass the pawn disappears on the last rank.
            pawn = unit("bone_pawn",side,*at(1 if late else 5,0),has_moved=True)
            army = sorted([own,other,pawn,*pieces],key=lambda p:p["coordinate"])
            state = position(side,army)
            owner = enemy if late else side
            due = 12 + int(late and side=="black")
            anchor = (0 if side=="white" else 6) if remote else (6 if side=="white" else 0)
            state["autonomous_entities"] = [*shots,shot(owner,due,[anchor,6])]
            rows.append(dict(id=label+"."+side,position=state,lines={}))

        slime = king("slime",side,7)
        classic = king("classic",enemy,0)
        necro = king("necromancer",enemy,0)
        knight = asleep("knight",side,6,7,1)
        add("split",slime,classic)
        add("remote",king("classic",side,7),king("slime",enemy,0),remote=True)
        add("raise",king("necromancer",side,7),necro,knight)
        add("mixed",slime,necro,knight)
        add("later",king("classic",side,7),king("slime",enemy,0),late=True,remote=True)
        add("terminal",king("slime",side,7,hp=1),classic)
        add("closed",slime,classic,*(asleep("bone_pawn",side,r,c) for r,c in ((6,6),(7,6),(6,7))))
        captive = unit("knight",enemy,*at(5,6),has_moved=True)
        add("release",king("slime",side,7,custom=cargo(captive,1)),classic)
        # First answer a Split before the forced switch. The mortar then
        # interrupts that resumed completion. These are distinct contexts.
        wraith = king("wraith",enemy,0)
        chase = dict(type="wraith",id="entity_50",coordinate=at(6,7),owner_color=enemy,
                     source_piece_id=wraith["id"],target_piece_id=slime["id"],custom=dict(next_move_turn=11))
        add("resumed",slime,wraith,shots=[chase])
    return rows


def oracle(godot,out):
    initial = group(godot,out/"primary",controls(),"res://"+str(ORACLE))
    # Reconstruct the exact second turn of the reported refusals without
    # telling the native resolver what any subsequent choice should be.
    secondary = []
    for r in initial:
        if not r["id"].startswith("boundary."): continue
        first, = r["roots"]
        compare("completed",first["status"])
        secondary.append(dict(id=r["id"].replace("boundary","continuation"),
                              position=first["state"]["position"],lines={}))
    compare(2,len(secondary))
    later = group(godot,out/"continuation",secondary,"res://"+str(ORACLE))
    return initial+later


def describe(rows):
    summaries = {}
    for r in rows:
        k = r["id"]
        steps = list(walk(r["roots"]))
        queues = [s["state"] for s in steps if s["status"]=="pending"]
        events = [e for s in steps for e in s["events"]]
        stats = Counter(e["kind"] for e in events)
        report = dict(actions=len(r["roots"]),transitions=len(steps),events=len(events),
                      passes=stats["turn_passed"],finished=stats["action_finished"],
                      impacts=stats["arc_mortar_impact"],draws=sum(
                          s["state"]["position"]["battle"]["result"]=="draw" for s in steps),
                      prompts=dict(Counter(s["choice"]["kind"] for s in queues)),
                      queued=sum(bool(s["queue"]) for s in queues),
                      owners=dict(Counter(s["choice"]["owner"] for s in queues)),
                      interrupted=sum(s["context"].get("completion_interrupted",False) for s in queues))
        if not k.startswith("boundary."):
            require(report["impacts"] and report["passes"],"Missed pass or impact "+k)
        if k.startswith(("split.","remote.","mixed.","later.","continuation.")):
            active = r["initial"]["position"]["current_turn"]
            for s in queues:
                context = s["context"]
                require("primary_piece_id" not in context and "completion_interrupted" not in context,k)
                require(s["passes"]>0 and context["turn_switched"] and context["wraith_phase_resolved"],k)
                require(context["action_owner"]!=s["position"]["current_turn"],k)
            require(report["prompts"].get("split",0)>0,"No split "+k)
            require(any(e["kind"]=="action_finished" and e["data"]["color"]==active
                        for e in r["roots"][0]["events"]),"Missing primary completion "+k)
        if k.startswith("resumed."):
            require(0<report["interrupted"]<len(queues),"Expected two kinds of interruption "+k)
        if k.startswith("mixed."): require(report["queued"]>0 and len(report["owners"])==2,k)
        if k.startswith("raise."): require(len(report["owners"])==2,k)
        if k.startswith("release."): require(report["prompts"].get("engulf_release",0)>0,k)
        if k.startswith(("terminal.","closed.")): compare([],queues)
        summaries[k] = report
    return summaries


def rollbacks(exe,rows):
    cases,expected = [],[]
    for row in rows:
        if not row["id"].startswith(("split.","raise.","mixed.","later.")): continue
        state = deepcopy(row["initial"])
        state["sequence"] = 2147483647
        root, = row["roots"]
        cases.append(probe(state,[root]))
        expected.append([dict(command=root["command"],events=[],status="unsupported",unchanged=True)])
    compare(8,len(cases))
    compare(expected,native(exe,"samples",cases))
    return sha(cases)


def sources():
    paths = [LOCK,Path("tools/dupre_engine_passes.py"),ORACLE,PURSUIT.parent/"oracle.gd",
             PURSUIT.parents[1]/"slime/oracle.gd",PURSUIT.parents[1]/"rules.gd",
             Path("scripts/core/pure/classic_chess_core.gd")]
    return {str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths}


def grade(engine,rows):
    info = checked(engine)
    exe = engine/"replay"
    return dict(flags=info["drivers"]["replay"]["flags"],report=replay(exe,rows),rollback=rollbacks(exe,rows))


def check(godot,engine,sanitized,out):
    out.mkdir()
    rows = oracle(godot,out)
    save(out/"rules.json",rows)
    counts = describe(rows)
    data = dict(sources=sources(),inputs=sha(controls()),cases=counts,optimized=grade(engine,rows))
    print(data["optimized"]["report"]["transitions"],"steps",flush=True)
    compare(checked(engine)["source"],checked(sanitized)["source"])
    data["source"] = checked(engine)["source"]
    data["sanitized"] = grade(sanitized,rows)
    for k in ("report","rollback"): compare(data["optimized"][k],data["sanitized"][k])
    # Preserve every earlier Wraith schedule, including the promoted pawn.
    old = group(godot,out/"earlier",extended(),"res://"+str(ORACLE))
    data["previous"] = replay(sanitized/"replay",old)
    if ARCHIVE.exists():
        prior = read(ARCHIVE)
        for k in ("inputs","cases","optimized","sanitized","previous"): compare(prior[k],data[k])
    save(out/"checks.json",data)
    return data


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","sanitized","out"): parser.add_argument("--"+k,required=True,type=Path)
    args = parser.parse_args()
    result = check(*(p.resolve() for p in (args.godot,args.engine,args.sanitized,args.out)))
    print(result["optimized"]["report"])

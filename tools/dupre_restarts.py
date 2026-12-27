"""Describe progress through a Wraith pursuit without changing any rule identities."""
from collections import Counter
from pathlib import Path

from build_dupre_variant import WRAITH
from check_dupre_native import compare
from check_dupre_pairs import comparable, repetition
from dupre_supplement import digest,require,save,sha
from play_dupre_pairs import restore, series

SCRIPT = Path(__file__)
PLAN = WRAITH/"protocol.json"
ARCHIVE = WRAITH/"baseline.json"
ARMS = ("restart","dismiss")


def chase_state(p):
    """Diagnostic identity only. Keep age, order, source, target and location."""
    board = dict(p)
    if any(e["type"]=="wraith" for e in p["autonomous_entities"]):
        board.pop("next_state_id")
        board["autonomous_entities"] = [dict(e,id="") if e["type"]=="wraith" else e
                                        for e in p["autonomous_entities"]]
    return comparable(board)


def owned(p):
    return [s for s in p["autonomous_entities"] if s["type"]=="wraith" and s["owner_color"]==p["current_turn"]]


def launch(p,move):
    if move["kind"]!=1: return False
    source, = [a for a in p["pieces"] if a["id"]==move["piece_id"]]
    return source["type"]=="wraith_king"


def deferred(arm,p,move):
    shots = owned(p)
    if len(shots)<2 or not launch(p,move): return False
    require(arm in ARMS,"Unknown Wraith trial")
    if arm=="dismiss": return True
    target, = [a for a in p["pieces"] if a["coordinate"]==move["target"]]
    return shots[0]["coordinate"]==move["from"] and shots[0]["target_piece_id"]==target["id"]


def track(start,turns):
    board = start
    states = [chase_state(start)]
    counts,timers,ages = Counter(),Counter(),Counter()
    issued,seen = {},set()
    record = []
    for i,t in enumerate(turns,1):
        end = t["settled"]
        move = t["played"]
        compare(board["current_turn"],move["color"])
        actor = board["current_turn"]
        shots = owned(board)
        require(len(shots)<=2,"Too many active summons")
        after = {e["id"]:e for e in end["autonomous_entities"] if e["type"]=="wraith"}
        before = {e["id"]:e for e in board["autonomous_entities"] if e["type"]=="wraith"}
        if len(shots)==2: counts["at_capacity"] += 1
        if launch(board,move):
            counts["casts"] += 1
            fresh = [s for key,s in after.items() if key not in before and s["owner_color"]==actor]
            # A cast can settle into a forced pass sequence before capture.
            require(len(fresh)<=1,"Duplicate Wraith")
            if fresh: issued[fresh[0]["id"]] = board["global_turn_number"]
            if len(shots)==2:
                previous = shots[0]
                key = previous["id"]
                require(key not in after,"Replacement left the older entity active")
                due = previous["custom"]["next_move_turn"]-board["global_turn_number"]
                age = board["global_turn_number"]-issued[key] if key in issued else None
                reset = deferred("restart",board,move)
                counts["dismissals"] += 1
                counts["restarts"] += int(reset)
                counts["early"] += int(age is not None and age<3)
                counts["restarts_before_step"] += int(reset and age is not None and age<3)
                timers[str(due)] += 1
                ages[str(age)] += 1
                record.append(dict(n=i,owner=actor,target=previous["target_piece_id"],remaining=due,
                                   age=age,progressed=key in seen,restart=reset))
        for key,shot in before.items():
            if key in after and shot["coordinate"]!=after[key]["coordinate"]:
                counts["moved_surviving"] += 1
                seen.add(key)
        counts["active_turns"] += int(bool(before))
        board = end
        states.append(chase_state(board))
    require(not seen.difference(issued) or start["autonomous_entities"],"Unobserved caster")
    return dict(totals=dict(counts),timers=dict(timers),ages=dict(ages),resets=record,
                recurrence=repetition(states),states=sha(states),actions=len(turns),
                winner=board["battle"]["result"] or "unfinished")


def schedule(jobs):
    return {k:v for k,v in jobs.items() if any(p["type"]=="wraith_king" for p in v["position"]["pieces"])}


def examine(jobs,source):
    selected = schedule(jobs)
    compare(4,len(selected))
    data = {k:track(t["position"],restore(source,k,t)[1]) for k,t in selected.items()}
    counts = sum((Counter(r["totals"]) for r in data.values()),Counter())
    return dict(matches=data,totals=dict(counts))


def original(book,direct,source,out):
    seal,jobs = series(book,direct,source)
    evidence = examine(jobs,source)
    out.mkdir()
    save(out/ARCHIVE.name,dict(script=digest(SCRIPT),plan=digest(PLAN),series=sha(seal),**evidence))
    return evidence["totals"]


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("book","direct","source","out")
    for name in keys: parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    print(original(*(getattr(args,k).resolve() for k in keys)))

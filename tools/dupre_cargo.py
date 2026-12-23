"""Public positions and comparison rules for the Slime material trial."""
from pathlib import Path

from check_dupre_native import compare
from dupre_native_controls import position, unit
from dupre_native_coverage import notation, request, route_key
from dupre_native_slime import PACKED, ROOT as SLIME, cargo, controls, queen_controls
from dupre_supplement import digest, read, require, sha

ROOT = SLIME.parent/"cargo"
ARMS = ("control","trial")
CAP = 840


def fresh():
    """Coordinates describe White at the bottom. Mirror ranks and both colors together."""
    boards = {}
    for side, enemy in (("white","black"),("black","white")):
        def piece(kind, at, color=side, hp=1, stun=0, **extra):
            rank = int(at[1])
            row = 8-rank if side=="white" else rank-1
            return unit(kind,color,row,ord(at[0])-97,has_moved=True,max_hp=hp,current_hp=hp,
                        stunned=bool(stun),stun_timer=stun,**extra)

        def slime(at, hp=3, held=None, turns=0):
            return piece("slime_king",at,hp=hp,custom=cargo(held,turns),
                         current_cooldown=3 if held else 0)

        def add(name, variant, king, *army, rival="h8", actor=side):
            pieces = [king,*army,piece("classic_king",rival,enemy,4)]
            require(len({tuple(p["coordinate"]) for p in pieces})==len(pieces),"Overlap "+name)
            k = ".".join([name,variant,side])
            require(k not in boards,"Duplicate "+k)
            boards[k] = position(actor,sorted(pieces,key=lambda p:p["coordinate"]))

        for i in (0,1):
            # A knight can take the queen. In one variant she can move herself.
            add("rescue",("awake","stunned")[i],slime("e4"),
                piece("queen","d5",stun=2*i),piece("knight","b6",enemy),piece("pawn","a3"))
            # Swallowing the ally now may delay a promotion.
            add("delay",("near","far")[i],slime("d6"),piece("pawn",("e7","e5")[i]),
                piece("rook","a7",enemy),piece("pawn","c3"))
            # A direct hit may or may not take the enemy rook off the board.
            add("rook",("fragile","armored")[i],slime("e4"),piece("rook","d4",enemy,1+i),
                piece("bishop","g7",enemy),piece("pawn","f3"))
            # The queen covers every corner escape. Only Engulf can remove
            # the two-HP attacker in a single action.
            add("corner",("capture","engulf")[i],slime("a1",1),piece("queen","b1",enemy,1+i),
                piece("pawn","a2",stun=2),piece("pawn","b2",stun=2))
            # Taking the queen away can expose the Slime to a second attacker.
            add("exposed",("covered","open")[i],slime("d4",1),piece("queen","d5",enemy,2),
                piece("rook","d8",enemy),piece("pawn",("d6","c6")[i]))
            # The future release square can give either side a promotion.
            add("promotion",("own","theirs")[i],slime("c7",3,piece("pawn","c7",(side,enemy)[i]),1),
                piece("pawn","d3"),piece("knight","a6",enemy))
            add("opposite",("own","theirs")[i],slime("c2",3,piece("pawn","c2",(side,enemy)[i]),1),
                piece("pawn","g3"),piece("knight","d4",enemy))
            # With Black to move in the White layout, the next Slime turn
            # will either release the rook or have to wait for a vacancy.
            add("blocked",("gap","sealed")[i],slime("a1",3,piece("rook","a1",enemy),1),
                piece("pawn","a2"),piece("pawn","b2"),piece("knight",("c3","b1")[i]),
                piece("pawn","h6",enemy),actor=enemy)
            # Changing the HP changes whether a rook hit triggers Split.
            add("shield",("lethal","split")[i],slime("d4",1+i,piece("bishop","d4"),1),
                piece("rook","d8",enemy),piece("pawn","g2"),actor=enemy)
            # Voluntary release or play a waiting move while the carrier is exposed.
            add("pursuit",("ally","hostile")[i],slime("c4",2,piece("queen","c4",(side,enemy)[i]),1),
                piece("rook","c8",enemy),piece("pawn","h2"))
            # Releasing the same pawn now or after a reply may enable an attack.
            add("timer",("due","later")[i],slime("f2",3,piece("pawn","f2",enemy),1+i),
                piece("knight","c3",enemy),piece("pawn","e3"),actor=enemy)
            # The carried knight has extra movement in only one of these cases.
            add("grant",("plain","upgraded")[i],slime("f4",3,piece("knight","f4",
                granted_movement_types=["rook"] if i else []),1),
                piece("pawn","g3"),piece("bishop","b7",enemy))
    require(len(boards)==48 and len({sha(v) for v in boards.values()})==48,"Incomplete panel")
    return boards


def panels(slime):
    ref = read(SLIME/"checks.json")
    saved = read(slime/"checks.json")
    for field in ("rules","search","sources"):
        compare(ref[field],saved[field],field)
    rules = read(slime/"rules/grade.out")
    compare(ref["rules"]["transcript"],sha(rules))
    packed = {r["id"]:r["initial"]["position"] for r in rules if r["id"] in PACKED}
    compare(list(PACKED),list(packed))
    old = {t["id"]:t["position"] for t in controls()
           if t["id"].startswith(("split_","lethal_","forced_","release_","spit_","edge_"))}
    queens = {t["id"]:t["position"] for t in queen_controls()}
    return dict(fresh=fresh(),queens=queens,guards=old,packed=packed)


def freeze(groups):
    return dict(design=digest(ROOT/"design.json"),panels={k:sha(v) for k,v in groups.items()})


def short_tasks(boards):
    return [dict(request(k,p,work=CAP),id=arm+"."+k,trial=arm=="trial")
            for arm in ARMS for k,p in boards.items()]


def forecasts(boards, results):
    tasks = []
    for name,p in boards.items():
        lines = []
        for arm in ARMS:
            full = results[arm]["normal"][name]
            short = results[arm]["short"][name]
            lines.append(dict(label=arm+".cap",moves=short["line"],value=short["value"],trial=arm=="trial"))
            for it in full["iterations"]:
                lines.append(dict(label=arm+"."+str(it["depth"]),moves=it["line"],
                                  value=it["score"],trial=arm=="trial"))
        tasks.append(dict(id=name,position=p,roots=True,lines=lines))
    return tasks


def children(slime):
    """Secondary check only. Preserve every route into a new public decision."""
    rows = read(slime/"rules/grade.out")
    compare(read(SLIME/"checks.json")["rules"]["transcript"],sha(rows))
    starts = {}
    for row in rows[:2]:
        require(row["id"] in PACKED,"Missing Slime middlegame")
        for i,step in enumerate(row["roots"]):
            p = step["state"]["position"]
            require(step["status"]=="completed" and not p["battle"]["over"] and
                    p["current_turn"]!=row["initial"]["position"]["current_turn"],"Unsettled child")
            starts[row["id"]+"."+str(i)] = dict(position=p,previous=step["command"]["action"])
    require(len(starts)==len({sha(s["position"]) for s in starts.values()})==98,"Child duplication")
    return starts


def pick(result, level):
    if level=="cap":
        return result["short"]["line"][0]
    return result["normal"]["iterations"][int(level)-1]["line"][0]


def comparisons(groups, results, replays):
    """Check prompt safety with the chosen policy and with both owners free to choose."""
    pairs, starts = [], {}
    safety = {}
    for row in replays:
        k = row["id"]
        label, = [group for group,boards in groups.items() if k in boards]
        depth = len(results["control"]["normal"][k]["iterations"])
        compare(depth,len(results["trial"]["normal"][k]["iterations"]),k)
        safe = {route_key(r["move"]) for r in row["roots"] if r["safe"]}
        if k.startswith("corner.engulf."):
            only, = [t for t in row["roots"] if t["safe"]]
            require(only["move"]["kind"]==1,"Missing forced Engulf")
        levels = ["cap"]+[str(d+1) for d in range(depth)]
        searches = [{kind:results[arm][kind][k] for kind in ("short","normal")} for arm in ARMS]
        for level in levels:
            actions = [pick(r,level) for r in searches]
            first = [row["lines"][a+"."+level]["first"] for a in ARMS]
            if level in ("cap",str(depth)):
                # The root proof lets each owner choose. The second proof fixes
                # the actual policy responses to this primary, then plays out
                # the reply with all prompt owners free to choose again.
                protected = []
                for a,child in zip(actions,first):
                    protected.append(route_key(a) in safe and child["safe"])
                safety[k+"."+level] = protected
            if actions[0]==actions[1]:
                compare(first[0],first[1],k)
                continue
            keys = []
            for child in first:
                key = sha(child["position"])
                starts[key] = child["position"]
                keys.append(key)
            pairs.append(dict(id=k,group=label,level=level,side=groups[label][k]["current_turn"],
                              moves=[notation(a) for a in actions],positions=keys,
                              prompts=[child["picks"] for child in first]))
    return pairs,starts,safety


def consensus(deltas):
    if min(deltas)>0: return "gain"
    if max(deltas)<0: return "loss"
    if deltas==[0,0]: return "equal"
    return "uncertain"


def judge(pairs,starts,defenses):
    """The first action may win, draw, pass or leave the original actor on turn."""
    report = []
    for pair in pairs:
        side = pair["side"]
        scores,lines = {},{}
        for arm in ARMS:
            scores[arm],lines[arm] = [],[]
            for key in pair["positions"]:
                p = starts[key]
                if p["battle"]["over"]:
                    winner = p["battle"]["result"]
                    value = 0 if winner=="draw" else 1000000 if winner==side else -1000000
                    line = []
                else:
                    reply = defenses[arm][key]
                    value = reply["value"] * (1 if p["current_turn"]==side else -1)
                    line = [notation(move) for move in reply["line"]]
                scores[arm].append(int(value))
                lines[arm].append(line)
        deltas = [v[1]-v[0] for v in scores.values()]
        danger = any(a>-900000 and b<=-900000 for a,b in scores.values())
        report.append(dict(pair,scores=scores,replies=lines,result=consensus(deltas),new_loss=danger))
    return report


def verdict(rows,safety):
    failures = []
    improved = {r["id"] for r in rows if r["group"]=="fresh" and r["level"]=="5" and r["result"]=="gain"}
    if not any(k.endswith(".white") and k[:-5]+"black" in improved for k in improved):
        failures.append("no mirrored full-depth gain")
    if any(r["group"] in ("fresh","packed") and r["level"]=="5" and r["result"]=="loss" for r in rows):
        failures.append("full-depth regression")
    short = [r["result"] for r in rows if r["group"]=="fresh" and r["level"]=="cap"]
    if short.count("loss")>short.count("gain"):
        failures.append("negative short balance")
    if any(before and not after for before,after in safety.values()):
        failures.append("lost defense")
    if any(r["new_loss"] for r in rows):
        failures.append("new terminal loss")
    return failures

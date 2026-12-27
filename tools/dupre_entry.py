"""Independent first and second actions for entering exact Classic positions."""
from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from build_dupre_entry import ROOT
from check_dupre_ending_trial import identify, score
from check_dupre_endings import back, encode, value
from check_dupre_native import compare
from dupre_engine_cases import resource
from dupre_grants import name
from dupre_native_controls import position, unit
from dupre_supplement import require, sha
from run_dupre_native_search import group
from run_dupre_wraith_targets import integers

ORACLE = ROOT/"boundary.gd"
TYPES = ("queen","rook","bishop","knight","pawn")
SEED = 24122303


def cases():
    rng = Random(SEED)
    templates = {}
    def add(key,a,b,own,x,rival,y,*,fixed=(),previous=None):
        parts = (("classic_king",a),("classic_king",b),(own,x),(rival,y))
        compare(4,len({sq for _,sq in parts}))
        for turn,enemy,flip in (("white","black",0),("black","white",7)):
            army = []
            for i,(kind,sq) in enumerate(parts):
                rank,file = divmod(sq,8)
                army.append(unit(kind,turn if i%2==0 else enemy,rank^flip,file,has_moved=i not in fixed))
            h = None
            if previous is not None:
                h = {"piece_type":"pawn","piece_color":enemy,"to":[y//8^flip,y%8],
                     "from":[previous^flip,y%8]}
            p = position(turn,sorted(army,key=lambda m:m["coordinate"]),history=h)
            templates[turn+"/"+key] = p
    for own in TYPES:
        for rival in TYPES:
            for style in ("king","piece"):
                y = 28
                main = 43 if style=="piece" and own=="knight" else 36 if style=="piece" and own=="rook" else 35
                pool = [sq for sq in range(8,56) if sq not in (main,y)]
                spare,b = rng.sample(pool,2)
                a,x = (main,spare) if style=="king" else (spare,main)
                add(".".join((style,own,rival)),a,b,own,x,rival,y)
    add("passant",60,4,"pawn",27,"pawn",28,previous=1)
    add("expired",60,4,"pawn",27,"pawn",28,previous=2)
    add("promote.queen",61,7,"pawn",10,"queen",1)
    add("promote.rook",58,3,"pawn",9,"rook",0)
    add("promote.knight",20,0,"pawn",14,"knight",7)
    add("castle.long",60,4,"rook",56,"bishop",51,fixed=(0,2))
    add("castle.short",60,2,"rook",63,"knight",52,fixed=(0,2))
    add("castle.lost",60,2,"rook",63,"knight",52)
    add("initial",50,0,"pawn",48,"rook",41,fixed=(2,))
    add("moved",50,0,"pawn",48,"rook",41)
    add("adjacent",18,19,"queen",38,"knight",55)
    add("race",4,59,"pawn",12,"pawn",50)
    add("corner",63,46,"rook",56,"queen",62)
    add("loose",43,45,"bishop",11,"knight",20)
    compare(128,len(templates))
    return templates


def adjusted(distance,actor,side,ply):
    # Return to the root perspective before charging elapsed primaries.
    v = distance if side==actor else -distance
    return int(score(v+ply if v>0 else v-ply if v<0 else 0))


def endpoint(row,cells,side,ply):
    if "position" not in row: return row["estimate"]
    p = row["position"]
    compare([False,p["current_turn"]],[bool(row["result"]),row["actor"]])
    return adjusted(value(cells,p),row["actor"],side,ply)


def first_choices(cells,q,r):
    side = q["position"]["current_turn"]
    result = []
    for row in r["roots"]:
        first = endpoint(row,cells,side,1)
        second = first
        if "replies" in row:
            replies = [endpoint(v,cells,side,2) for v in row["replies"]]
            require(replies,"Missing replies")
            second = (max if row["actor"]==side else min)(replies)
        else: require(row["result"],"Missing result")
        v = dict(action=row["action"],scores=[first,second])
        if "position" in row:
            # For a direct capture, the exact answer must agree with
            # recomputing every possible reply, including all promotions.
            compare(first,second,q["id"]+"/"+name(row["action"]))
            p = row["position"]
            compare(False,p["current_turn"]==side)
            v.update(key=encode(p),distance=back(value(cells,p)),board=sha(p))
            compare(first,int(score(v["distance"])))
        if row["result"]: v.update(terminal=row["result"])
        result.append(v)
    require(result and len({sha(v["action"]) for v in result})==len(result),"Duplicate action")
    return result


def reference(godot,out,cells,boards):
    tasks = [dict(id=k,position=p) for k,p in boards.items()]
    answers = {}
    counts = Counter()
    signatures = []
    for start in range(0,len(tasks),8):
        part = tasks[start:start+8]
        with TemporaryDirectory(dir=out) as tmp:
            rows = integers(group(godot,Path(tmp)/"rules",part,resource(ORACLE)))
        compare([q["id"] for q in part],[r["id"] for r in rows])
        signatures.append(sha(rows))
        for q,r in zip(part,rows):
            choices = first_choices(cells,q,r)
            answers[q["id"]] = choices
            counts["roots"] += len(choices)
            counts["replies"] += sum(len(v.get("replies",[])) for v in r["roots"])
            counts["prompts"] += r["prompts"]
            counts["work"] += r["work"]
            for v in choices:
                if "key" in v: counts[identify(v["distance"])] += 1
                if "terminal" in v: counts["terminal"] += 1
        print("Verified exchanges",start+len(rows),flush=True)
    compare(counts["work"],counts["roots"]+counts["replies"]+counts["prompts"])
    return answers,dict(positions=len(tasks),counts=counts,answers=sha(answers),transcripts=sha(signatures))

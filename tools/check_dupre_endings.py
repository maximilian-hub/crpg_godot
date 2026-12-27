"""Test Classic lookup eligibility and solved distances against Godot's complete replies."""
import argparse
from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from build_dupre_engine import build,checked
from check_dupre_native import compare
from dupre_engine_cases import ORACLE,all_actions
from dupre_grants import name
from dupre_native_controls import position,unit
from dupre_supplement import digest,read,require,save,sha
from run_dupre_extended_depth import endings
from run_dupre_wraith_pursuit import replay
from solve_dupre_endings import ARCHIVE as TABLE,BANDS,INVALID,ROOT,SIZE,STRIP,table,verified

ARCHIVE = ROOT/"rules.json"
SIDES = ("white","black")
PROMOTIONS = ("queen","rook","bishop","knight")
SEED = 23122401


def decode(key,black=False):
    require(0<=key<SIZE,"Key range")
    band,address = divmod(key,STRIP)
    bits,actor = divmod(address,2)
    own,enemy = divmod(bits,64)
    colors = SIDES[::-1] if black else SIDES

    def put(kind,n,i=0,moved=True):
        y,x = divmod(n,8)
        return unit(kind,colors[i],7-y if black else y,x,has_moved=moved)
    group = next(k for k,(a,b) in BANDS.items() if a<=band<b)
    index = band-BANDS[group][0]
    pieces = [put("classic_king",own,moved=group!="castle"),put("classic_king",enemy,1)]
    if group in PROMOTIONS: pieces.append(put(group,index))
    if group=="pawn": pieces.append(put("pawn",index+8))
    if group=="initial": pieces.append(put("pawn",index+48,moved=False))
    if group=="castle":
        compare(60,own)
        pieces.append(put("rook",(56,63)[index],moved=False))
    require(len({tuple(p["coordinate"]) for p in pieces})==len(pieces),"Overlapping pieces")
    return position(colors[actor],sorted(pieces,key=lambda p:p["coordinate"]))


def encode(p):
    if p["battle"]["over"] or p["tile_effects"] or p["autonomous_entities"]: return
    pieces = p["pieces"]
    if len(pieces) not in (2,3): return
    kings = {m["color"]:m for m in pieces if m["type"]=="classic_king"}
    if set(kings)!=set(SIDES): return
    if any(m["type"] not in (*PROMOTIONS,"pawn","classic_king") or m["granted_movement_types"] or
           m["stunned"] or m["stun_timer"] or m["current_cooldown"] or m["custom"] or
           m["cooldown_reset_pending"] or m["initial_cooldown_turn_pending"] or
           (m["current_hp"],m["attack_power"],m["max_hp"])!=(1,1,1) for m in pieces): return
    extra = [m for m in pieces if m["type"]!="classic_king"]
    if len(extra)!=len(pieces)-2: return
    side = extra[0]["color"] if extra else "white"
    other = SIDES[side=="white"]
    def square(m):
        y,x = m["coordinate"]
        require(0<=x<8 and 0<=y<8,"Out of range")
        return (7-y if side=="black" else y)*8+x
    if len({square(m) for m in pieces})!=len(pieces): return
    h = square(kings[side])
    group = "bare"
    offset = 0
    if extra:
        m, = extra
        group = m["type"]
        offset = square(m)
        if group=="pawn":
            if not 8<=offset<=55: return
            if m["has_moved"]: offset -= 8
            else:
                if offset<48: return
                group,offset = "initial",offset-48
        if group=="rook" and not (m["has_moved"] or kings[side]["has_moved"]) and h==60 and offset in (56,63):
            group,offset = "castle",int(offset==63)
    return (BANDS[group][0]+offset)*STRIP + (64*h+square(kings[other]))*2 + (side!=p["current_turn"])


def value(cells,p):
    key = encode(p)
    require(key is not None and cells[key]!=INVALID,"Unsolved board")
    return cells[key]


def back(v):
    return -v-1 if v>0 else 1-v if v<0 else 0


def rank(v):
    # Every forced win beats holding. Every hold beats a forced defeat.
    return (1,-v) if v>0 else (-1,-v) if v<0 else (0,0)


def leaves(row):
    compare(row["initial"]["legal"],[t["command"]["action"] for t in row["roots"]])
    for step in row["roots"]:
        action = dict(step["command"]["action"])
        compare(row["initial"]["position"]["current_turn"],action.pop("color"))
        if step["status"]=="pending":
            compare("promotion",step["state"]["choice"]["kind"])
            compare(list(PROMOTIONS),[a["command"]["option"] for a in step["answers"]])
            for answer in step["answers"]:
                compare("completed",answer["status"])
                yield dict(action,promotion=answer["command"]["option"]),answer["state"]["position"]
        else:
            compare("completed",step["status"])
            yield action,step["state"]["position"]


def decisions(row,cells):
    p = row["initial"]["position"]
    grade = value(cells,p)
    choices = []
    for action,child in leaves(row):
        if child["battle"]["over"]:
            compare(child["battle"]["result"],p["current_turn"])
            v = 1
        else:
            require(child["current_turn"]!=p["current_turn"],"Unexpected retained turn")
            v = back(value(cells,child))
        choices.append((action,v))
    compare(grade,max((v for _,v in choices),key=rank),row["id"])
    return grade,choices


def scan(cells,record):
    chosen = {}
    def add(key,tag):
        if key not in chosen: chosen[key] = tag
    random = Random(SEED)
    for label,(low,high) in BANDS.items():
        for side,items in record["table"]["summary"][label].items():
            for n in items["examples"]: add(n,label+"."+side+".extreme")
            for sign in (-1,0,1):
                if not any((int(k)>0)-(int(k)<0)==sign for k in items["distribution"]): continue
                # Sample the first occurrence under a fixed cyclic offset.
                n = random.randrange(low*STRIP,high*STRIP)//2*2+int(side=="other")
                for _ in range((high-low)*STRIP//2):
                    v = cells[n]
                    if v!=INVALID and (v>0)-(v<0)==sign:
                        add(n,label+"."+side+".sign")
                        break
                    n += 2
                    if n>=high*STRIP: n -= (high-low)*STRIP
            candidates = []
            for band in range(low,high):
                if label=="castle": start = band*STRIP+60*128
                else: start = band*STRIP+128*random.randrange(64)
                candidates.extend(start+2*d+int(side=="other") for d in range(64))
            for n in random.sample([k for k in candidates if cells[k]!=INVALID],4):
                add(n,label+"."+side+".sample")
    for label,p in endings():
        if label=="rook.white": add(encode(p),"original")
    # Castling rights with a blocker and an open lane, promotion in
    # one primary, and adjacent kings at opposite ends of the board.
    for band,a,d in [(0,0,1),(0,63,54),(257,56,31),(264,56,31),(313,60,58),
                     (313,60,7),(314,60,61),(314,60,0),(305,60,32),(312,60,39)]:
        for turn in range(2): add(band*STRIP + (64*a+d)*2+turn,"edge")
    for key,tag in chosen.items():
        for flip in (False,True):
            p = decode(key,flip)
            compare(cells[key],value(cells,p))
            if key>=STRIP or not flip: compare(key,encode(p))
            yield dict(id=f"{tag}.{key}.{int(flip)}",position=p,lines={})


def check(godot,book,source,out):
    record = verified(book,source)
    cells = table(source/"classic.bin")
    jobs = list(scan(cells,record))
    out.mkdir()
    scores = {}
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        rows = all_actions(godot,folder,jobs)
        for q,row in zip(jobs,rows):
            compare(q["position"],row["initial"]["position"])
            score,options = decisions(row,cells)
            preferred = [name(a) for a,v in options if v==score]
            scores[q["id"]] = dict(distance=score,actions=len(options),optimal=preferred,
                                  promotions=sum("promotion" in a for a,v in options))
        reports = {}
        for name_,sanitize in (("fast",False),("guard",True)):
            stage = folder/name_
            build(stage,book/"src",drivers=("replay",),sanitize=sanitize)
            info = checked(stage,book/"src")
            compare(record["build"]["source"],info["source"])
            reports[name_] = replay(stage/"replay",rows)
        compare(reports["fast"],reports["guard"])
    return dict(script=digest(Path(__file__)),oracle=digest(ORACLE),table=digest(TABLE),seed=SEED,
                jobs=sha(jobs),results=reports["fast"],tests=scores,
                primary_choices=sum(v["actions"] for v in scores.values()),
                sole=sum(len(v["optimal"])==1 for v in scores.values()),
                categories=dict(Counter("win" if x>0 else "loss" if x<0 else "hold"
                                        for x in (v["distance"] for v in scores.values()))))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = check(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,result)
    print(result["categories"],result["primary_choices"],result["results"])

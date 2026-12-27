"""Public Classic position index and complete move ranking for the four-piece study."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import check_dupre_endings as three
from check_dupre_native import compare
import dupre_classic_four as offline
from dupre_engine_cases import group,resource
from dupre_grants import name
from dupre_native_controls import position,unit
from dupre_supplement import digest,require,sha
from run_dupre_wraith_targets import integers

TYPES = dict(zip(("Q","R","B","N","P"),("queen","rook","bishop","knight","pawn")))
BY_NAME = {v:k for k,v in TYPES.items()}
OCTANT = tuple(8*r+c for r in range(4) for c in range(r+1))
BLACK_PAWNS = tuple(8*r+c for r in range(6,0,-1) for c in range(4))
WHITE_PAWNS = tuple(8*r+c for r in range(1,7) for c in range(4))
OTHERS = tuple(8*r+c for r in range(6,0,-1) for c in range(8))
STRIP = offline.STRIP
COLORS = ("white","black")


def encode(p):
    if (p["battle"]["over"] or p["battle"]["defeated_king_colors"] or p["autonomous_entities"] or
        p["tile_effects"] or p.get("pending_choice") or len(p["pieces"])!=4 or
        p.get("board")!=dict(rows=8,columns=8,type="default") or p["current_turn"] not in COLORS): return
    kings,types,extras = {},{},{}
    for u in p["pieces"]:
        side = u["color"]
        if (side not in COLORS or u["granted_movement_types"] or u["stunned"] or u["stun_timer"] or
            u["current_cooldown"] or u["custom"] or u["cooldown_reset_pending"] or
            u["initial_cooldown_turn_pending"] or
            (u["current_hp"],u["attack_power"],u["max_hp"])!=(1,1,1)): return
        r,c = u["coordinate"]
        if not (0<=r<8 and 0<=c<8): return
        at = 8*r+c
        if u["type"]=="classic_king":
            if side in kings or not u["has_moved"]: return
            kings[side] = at
        else:
            kind = BY_NAME.get(u["type"])
            if not kind or side in types: return
            if kind=="P" and (not u["has_moved"] or at<8 or at>=56): return
            types[side],extras[side] = kind,at
    if len(kings)!=2 or len(types)!=2 or len(set(kings.values())|set(extras.values()))!=4: return
    own,enemy = COLORS
    family = types[own]+types[enemy]
    if family not in offline.FAMILIES:
        own,enemy = enemy,own
        family = family[::-1]
    mask = 56 if own=="black" else 0
    a,b,x,y = [s^mask for s in (kings[own],kings[enemy],extras[own],extras[enemy])]
    if family=="PP":
        last = p["last_move"]
        if last and abs(last["from"][0]-last["to"][0])==2 and \
            last["to"][0]*8+last["to"][1] in (x,y): return
        if x%8>3: a,b,x,y = [v^7 for v in (a,b,x,y)]
        band = WHITE_PAWNS.index(x)*48+OTHERS.index(y)
    elif family.endswith("P"):
        if y%8>3: a,b,x,y = [v^7 for v in (a,b,x,y)]
        band = BLACK_PAWNS.index(y)*64+x
    else:
        # Reflect the second extra onto the triangle. Preserve the orientation
        # on its diagonal, which has two equally valid representations.
        reflect = (56 if y//8>=4 else 0)|(7 if y%8>=4 else 0)
        a,b,x,y = [v^reflect for v in (a,b,x,y)]
        if y not in OCTANT: a,b,x,y = [(v%8)*8+v//8 for v in (a,b,x,y)]
        band = OCTANT.index(y)*64+x
    return family,band*STRIP+128*a+2*b+int(p["current_turn"]==enemy)


def decode(family,key,reverse=False):
    require(0<=key<offline.shape(family)[0],"Bad index")
    band,index = divmod(key,STRIP)
    a,b = divmod(index//2,64)
    if family=="PP":
        x,y = WHITE_PAWNS[band//48],OTHERS[band%48]
    else:
        x = band%64
        y = (BLACK_PAWNS if family.endswith("P") else OCTANT)[band//64]
    require(len({a,b,x,y})==4,"Overlapping coordinates")
    colors = COLORS[::-1] if reverse else COLORS
    pieces = []
    for i,(kind,at) in enumerate(zip(("classic_king","classic_king",TYPES[family[0]],TYPES[family[1]]),(a,b,x,y))):
        r,c = divmod(at^(56 if reverse else 0),8)
        pieces.append(unit(kind,colors[i%2],r,c,has_moved=True))
    return position(colors[index%2],sorted(pieces,key=lambda u:u["coordinate"]))


def tables(folder,source,proof):
    compare(proof["build"]["version"]["three"],digest(source/"classic.bin"))
    result = {"three":offline.base.table(source/"classic.bin")}
    for tag,meta in proof["families"].items():
        path = folder/(tag+".bin")
        compare(meta["binary"],digest(path))
        values = memoryview(path.read_bytes()).cast("b")
        compare(offline.shape(tag)[0],len(values))
        result[tag] = values
    return result


def value(tables,p):
    if len(p["pieces"])<=3: return three.value(tables["three"],p)
    pair = encode(p)
    require(pair is not None and pair[0] in tables,"Uncovered position")
    family,key = pair
    d = tables[family][key]
    require(d!=offline.INVALID,"No data for position")
    return d


def decisions(tables,row):
    """Godot supplies all commands, answers and resulting positions."""
    p = row["initial"]["position"]
    root = value(tables,p)
    options = {}
    for move,child in three.leaves(row):
        if child["battle"]["over"]:
            compare(p["current_turn"],child["battle"]["result"])
            d = 1
        else:
            require(child["current_turn"]!=p["current_turn"],"Unexpected retention")
            d = three.back(value(tables,child))
        label = name(move)
        require(label not in options,"Ambiguous move "+label)
        options[label] = (d,move,child)
    require(options,"Unexpected forced pass")
    compare(root,max((v for v,_,_ in options.values()),key=three.rank),row["id"])
    return root,options


def inspect(godot,folder,tables,positions,consume):
    jobs = [dict(id=k,position=p,lines={}) for k,p in positions.items()]
    total = Counter()
    proofs = {}
    # Do not keep hundreds of complete reply trees on a small disk.
    for start in range(0,len(jobs),40):
        part = jobs[start:start+40]
        with TemporaryDirectory(dir=folder) as tmp:
            rows = integers(group(godot,Path(tmp)/"boards",part,resource(three.ORACLE)))
        compare([q["id"] for q in part],[r["id"] for r in rows])
        for q,r in zip(part,rows):
            k,p = q["id"],q["position"]
            d,options = decisions(tables,r)
            compare(value(tables,p),d,k)
            if len(p["pieces"])==4: compare(encode(p),encode(r["initial"]["position"]),k)
            consume(k,d,options)
            proofs[k] = sha(r)
            total["positions"] += 1
            total["options"] += len(options)
            for _,m,child in options.values():
                if child["battle"]["over"]: total["terminal"] += 1
                if "promotion" in m: total["promotions"] += 1
                if len(child["pieces"])==3: total["three"] += 1
    return dict(inputs=sha(jobs),outputs=sha(proofs),counts=total,oracle=digest(three.ORACLE))

"""Select a decision test from the solved part of the four-piece graphs."""
from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from check_dupre_ending_trial import group, resource, table, verified
from check_dupre_endings import leaves, SIDES, unit, position, ORACLE, value
from check_dupre_native import compare
from check_dupre_trade_proof import ARCHIVE as TRADE, KINDS, ROOT, STRIP, INVALID, key
from dupre_grants import name
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"four.json"
SEED = 24122401
SAMPLES = 96
COUNT = 24
DRIVER = Path(__file__)


def graphs(folder):
    evidence = read(TRADE)
    compare(evidence,read(folder/TRADE.name))
    games = {}
    for kind in KINDS:
        path = folder/(("bishop-strong" if kind=="bishop" else kind)+".bin")
        label = "refined" if kind=="bishop" else kind
        compare(evidence["graphs"][label]["binary"],digest(path))
        games[kind] = memoryview(path.read_bytes()).cast("b")
    return games


def bounds(t,k):
    require(0<=k<len(t)//2,"Key outside family")
    a,b = t[k],t[k+len(t)//2]
    require(min(a,b)!=INVALID,"Illegal key")
    return [b,a] if k%2 else [a,b]


def decode(kind,k,flip):
    band,i = divmod(k,STRIP)
    a,b = divmod(i//2,64)
    if kind=="pawn":
        x,y = 12+band%6*8,12+band//6*8
    else:
        slot,x = divmod(band,64)
        if kind=="rook":
            y = [r*8+c for r in range(4) for c in range(r+1)][slot]
        else: y = 28+slot*8
    colors = SIDES[::-1] if flip else SIDES
    pieces = []
    for j,(t,sq) in enumerate((("classic_king",a),("classic_king",b),(kind,x),
                               ("bishop" if kind=="rook" else "pawn",y))):
        r,c = divmod(sq,8)
        pieces.append(unit(t,colors[j%2],7-r if flip else r,c,has_moved=True))
    compare(4,len(set(tuple(p["coordinate"]) for p in pieces)))
    p = position(colors[i%2],sorted(pieces,key=lambda u:u["coordinate"]))
    compare((kind,k),key(p,colors[0]))
    return p,colors[0]


def candidates(games):
    rng = Random(SEED)
    result = {}
    for kind in KINDS:
        t = games[kind]
        for v in (1,0):
            accepted = set()
            for _ in range(200000):
                k = rng.randrange(len(t)//2)
                if k in accepted or t[k]!=v or t[k+len(t)//2]!=v: continue
                p,side = decode(kind,k,len(accepted)%2)
                label = kind+"."+str(v)
                code = label+"."+str(k)
                result[code] = dict(kind=kind,side=side,root=v,position=p,group=label,key=k)
                accepted.add(k)
                if len(accepted)==SAMPLES: break
            compare(SAMPLES,len(accepted),kind)
    return result


def outcome(cells,games,meta,move,q):
    p = meta["position"]
    if q["battle"]["over"]:
        compare(q["battle"]["result"],p["current_turn"])
        return [1,1]
    require(q["current_turn"]!=p["current_turn"],"Retained move")
    if len(q["pieces"])==3:
        v = value(cells,q)
        return [(v<0)-(v>0)]*2
    compare(4,len(q["pieces"]))
    side = meta["side"]
    if "promotion" in move:
        if meta["kind"]!="bishop" or move["promotion"]!="rook": return [-1,1]
        # The new rook's moved flag need not be true. Castling rights
        # were irrevocably lost because both kings already moved.
        side = p["current_turn"]
        require(all(u["has_moved"] for u in q["pieces"] if u["type"]=="classic_king"),"Castling rights")
        q = dict(q,pieces=[dict(u,has_moved=True) if u["type"]=="rook" else u for u in q["pieces"]])
    kind,i = key(q,side)
    low,high = bounds(games[kind],i)
    return [-high,-low]


def options(meta,row,cells,games):
    p = row["initial"]["position"]
    compare(key(meta["position"],meta["side"]),key(p,meta["side"]))
    immediate = False
    choices = []
    for move,q in leaves(row):
        result = outcome(cells,games,meta,move,q)
        immediate |= q["battle"]["over"]
        choices.append(dict(action=move,bounds=result))
    compare([meta["root"]]*2,[max(x["bounds"][i] for x in choices) for i in (0,1)],row["id"])
    require(len({sha(x["action"]) for x in choices})==len(choices),"Duplicate choice")
    good = [name(x["action"]) for x in choices if x["bounds"][0]==meta["root"]]
    bad = [name(x["action"]) for x in choices if x["bounds"][1]<meta["root"]]
    return dict(choices=choices,good=good,bad=bad,immediate=immediate)


def build(godot,book,source,proof,out):
    out.mkdir(exist_ok=True)
    solution = verified(book,source)
    cells = table(source/"classic.bin")
    games = graphs(proof)
    pool = candidates(games)
    header = dict(proof=digest(TRADE),values=solution["table"]["values"],ruling=digest(ORACLE),
                  plan=digest(PLAN),script=digest(DRIVER),positions=sha(pool))
    path = out/"four-inputs.json"
    if not path.exists():
        jobs = [dict(id=k,position=x["position"],lines={}) for k,x in pool.items()]
        seen,counts,kept,hashes = {},Counter(),Counter(),[]
        for start in range(0,len(jobs),32):
            part = jobs[start:start+32]
            with TemporaryDirectory(dir=out) as temp:
                rows = group(godot,Path(temp)/"game",part,resource(ORACLE))
            compare([j["id"] for j in part],[r["id"] for r in rows])
            hashes.append(sha(rows))
            for row in rows:
                k = row["id"]
                meta = pool[k]
                label = meta["group"]
                test = options(meta,row,cells,games)
                counts["choices"] += len(test["choices"])
                counts["promotions"] += sum("promotion" in r["action"] for r in test["choices"])
                if test["immediate"]: counts["immediate"] += 1
                elif not test["bad"]: counts["no_known_error"] += 1
                elif kept[label]>=COUNT: counts["excess"] += 1
                else:
                    kept[label] += 1
                    seen[k] = dict(meta,**test)
            print("Complete",start+len(part),len(seen),flush=True)
        sample = dict(pool=len(pool),checked=sha(hashes),selected=len(seen),groups=kept,
                      decisions=sha(seen),counts=counts)
        save(path,dict(header=header,boards=seen,sample=sample))
    data = read(path)
    compare(header,data["header"])
    compare(data["sample"]["decisions"],sha(data["boards"]))
    return data

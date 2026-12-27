"""Reserve genuinely new four-piece families for a frozen move-order comparison."""
import argparse
from collections import Counter
from math import gcd
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_horizon import replace
from check_dupre_lessons import ARCHIVE as PRACTICE, ROOT, layout
from check_dupre_native import compare
from check_dupre_trade_proof import DRIVER, FLAGS, KINDS, STRIP
import dupre_four as four
import dupre_four_transfer as old
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"confirmation.json"
ARCHIVE = ROOT/"challenge-inputs.json"
FAMILIES = ("RN","ab","de","bd","cg","RB","aa","ee")
OCTANT = [8*r+c for r in range(4) for c in range(r+1)]


def instantiate(source,tag):
    require(tag in FAMILIES,"Unknown graph")
    if tag=="RN":
        rule = "own==Type::rook ? Type::bishop : Type::pawn"
        compare(2,source.count(rule))
        return source.replace(rule,"own==Type::rook ? Type::knight : Type::pawn")
    if tag=="RB": return source
    x,y = (ord(c)-97 for c in tag)
    source = replace(source,"x=12+(k/strip%6)*8;",f"x={8+x}+(k/strip%6)*8;")
    source = replace(source,"y=12+(k/strip/6)*8;",f"y={8+y}+(k/strip/6)*8;")
    source = replace(source,"x%8==4 && y%8==4 && x>=12 && y>=12 && x<=52 && y<=52",
        f"x%8=={x} && y%8=={y} && x>={8+x} && y>={8+y} && x<={48+x} && y<={48+y}")
    # Different files may give a direct capture. Every capture leads
    # to the same solved three-piece exit checked in the original graph.
    return source


def prepare(book,source,proof,extra,out):
    summary,earlier,saved = old.prepare(book,source,proof,extra)
    prior = read(old.ARCHIVE)["header"]
    compare(prior["graphs"],summary)
    compare(prior["earlier"],digest(four.TRADE))
    checks = four.verified(book,source)
    src = book/"src"
    compiler = os.environ.get("CXX","clang++")
    version = subprocess.check_output([compiler,"--version"],text=True).splitlines()[0]
    compare(read(four.TRADE)["inputs"]["compiler"],version)
    out.mkdir(exist_ok=True)
    graphs = {"RB":saved["rook"],"aa":earlier["pawn","a"],"ee":saved["pawn"]}
    records = {}
    for tag in FAMILIES:
        if tag in graphs: continue
        folder = out/tag
        folder.mkdir(exist_ok=True)
        code = instantiate(DRIVER.read_text(),tag)
        path = folder/"trial.cpp"
        if not path.exists(): path.write_text(code)
        compare(code,path.read_text())
        kind = "rook" if tag=="RN" else "pawn"
        header = dict(parent=digest(DRIVER),trial=digest(path),compiler=version,flags=FLAGS,
                      rules=checks["build"]["source"],base=checks["table"]["values"],family=tag)
        exe,dest,seal = folder/"solver",folder/"graph.bin",folder/"verified.json"
        if not seal.exists():
            print("Solving",tag,flush=True)
            subprocess.run([compiler,*FLAGS,"-I",DRIVER.parent,"-I",src,path,
                            src/"moves.cpp",src/"resolve.cpp","-o",exe],check=True,timeout=180)
            v = subprocess.check_output([exe,source/"classic.bin",str(KINDS.index(kind)),dest],
                                        text=True,timeout=1800)
            stats = dict(zip(("states","edges","terminals","captures","promotions","unknown"),map(int,v.split())))
            compare(6,len(stats))
            if kind=="rook":
                compare(read(four.TRADE)["graphs"]["rook"]["states"],stats["states"])
                compare([0,0],[stats["promotions"],stats["unknown"]])
            else:
                compare(36*62*61*2,stats["states"])
            save(seal,dict(header=header,counts=stats,solver=digest(exe),values=digest(dest)))
        mark = records[tag] = read(seal)
        compare([header,digest(exe),digest(dest)],[mark["header"],mark["solver"],mark["values"]])
        graphs[tag] = memoryview(dest.read_bytes()).cast("b")
        compare(len(saved[kind]),len(graphs[tag]))
    return records,graphs,earlier,saved


def encode(p,side,tag):
    a,b,c,d = old.squares(p,side)
    if tag in ("RB","RN"):
        if d//8>=4: a,b,c,d = (i^56 for i in (a,b,c,d))
        if d%8>=4: a,b,c,d = (i^7 for i in (a,b,c,d))
        if d//8 < d%8: a,b,c,d = (i%8*8+i//8 for i in (a,b,c,d))
        band = OCTANT.index(d)*64+c
    else:
        x,y = (ord(u)-97 for u in tag)
        require(c%8==x and d%8==y and min(c,d)>=8 and max(c,d)<56,"Pawn left graph")
        band = 6*(d//8-1)+c//8-1
    return band*STRIP+(a*64+b)*2+int(p["current_turn"]!=side)


def decode(tag,index,flip):
    band,ids = divmod(index,STRIP)
    a,b = divmod(ids//2,64)
    if tag in ("RN","RB"):
        c,d = band%64,OCTANT[band//64]
        kinds = ("rook","knight" if tag=="RN" else "bishop")
    else:
        x,y = (ord(u)-97 for u in tag)
        c,d = (band%6+1)*8+x,(band//6+1)*8+y
        kinds = ("pawn","pawn")
    colors = old.SIDES[::-1] if flip else old.SIDES
    units = []
    for i,(kind,sq) in enumerate(zip(("classic_king","classic_king",*kinds),(a,b,c,d))):
        r,c = divmod(sq,8)
        units.append(old.unit(kind,colors[i%2],7-r if flip else r,c,has_moved=True))
    compare(4,len(set(tuple(u["coordinate"]) for u in units)))
    p = old.position(colors[ids%2],sorted(units,key=lambda v:v["coordinate"]))
    compare(index,encode(p,colors[0],tag))
    return p,colors[0]


def signature(p):
    extras = sorted(v["type"] for v in p["pieces"] if v["type"]!="classic_king")
    if "rook" in extras: return tuple(extras)+old.rook_signature(p)
    compare(["pawn","pawn"],extras)
    # Exchange player names *and* reverse the ranks. Independent file
    # reflection also preserves pawn direction and the absence of rights.
    return tuple(extras)+min(tuple(i^mask for i in old.squares(p,side))+(int(p["current_turn"]!=side),)
                              for side in old.SIDES for mask in (0,7))


def excluded(earlier,saved):
    before = four.candidates(saved)
    recent = old.candidates(earlier,saved)
    compare(read(old.ARCHIVE)["header"]["positions"],sha(recent))
    used = {signature(v["position"]) for v in (*before.values(),*recent.values()) if v["kind"] in ("rook","pawn")}
    for p in old.entry.cases().values():
        types = sorted(v["type"] for v in p["pieces"] if v["type"]!="classic_king")
        if types in (["pawn","pawn"],["bishop","rook"],["knight","rook"]): used.add(signature(p))
    return used


def pool(graphs,earlier,saved):
    spec = read(PLAN)
    compare(list(FAMILIES),spec["new"]+spec["familiar"])
    used = excluded(earlier,saved)
    start = len(used)
    rng = Random(spec["seed"])
    candidates = {}
    for tag in FAMILIES:
        cells = graphs[tag]
        size = len(cells)//2
        for outcome in (1,0):
            count = 0
            offset = rng.randrange(size)
            stride = rng.randrange(1,size,2)
            while gcd(stride,size)!=1: stride = (stride+2)%size
            for n in range(size):
                i = (offset+n*stride)%size
                if cells[i]!=outcome or cells[i+size]!=outcome: continue
                p,side = decode(tag,i,count%2)
                mark = signature(p)
                if mark in used: continue
                used.add(mark)
                group = tag+"."+str(outcome)
                kind = "rook" if tag in ("RN","RB") else "pawn"
                candidates[group+"."+str(i)] = dict(key=i,root=outcome,kind=kind,tag=tag,
                      family="new" if tag in spec["new"] else "familiar",position=p,side=side,group=group)
                count += 1
                if count==96: break
            print("Reserved",tag,outcome,count,flush=True)
    compare(start+len(candidates),len(used))
    return candidates


def evaluate(meta,row,graphs,cells):
    side,tag,p = meta["side"],meta["tag"],meta["position"]
    compare(meta["key"],encode(row["initial"]["position"],side,tag))
    choices = []
    immediate = False
    for move,q in old.leaves(row):
        immediate |= q["battle"]["over"]
        if q["battle"]["over"] or len(q["pieces"])==3 or "promotion" in move:
            interval = four.outcome(cells,{},meta,move,q)
        else:
            require(q["current_turn"]!=p["current_turn"],"Unexpected retention")
            lo,hi = four.bounds(graphs[tag],encode(q,side,tag))
            interval = [-hi,-lo]
        choices.append(dict(action=move,bounds=interval))
    compare(len(choices),len({sha(c["action"]) for c in choices}))
    compare([meta["root"]]*2,[max(c["bounds"][i] for c in choices) for i in (0,1)],row["id"])
    return dict(immediate=immediate,choices=choices,
            good=[old.name(v["action"]) for v in choices if v["bounds"][0]==meta["root"]],
            bad=[old.name(v["action"]) for v in choices if v["bounds"][1]<meta["root"]])


def reserve(godot,book,source,proof,extra,entry_build,fit,candidate,out):
    version = layout(entry_build,fit,candidate)
    compare(read(PRACTICE)["version"],version)
    records,graphs,earlier,saved = prepare(book,source,proof,extra,out)
    candidates = pool(graphs,earlier,saved)
    jobs = [dict(id=k,position=r["position"],lines={}) for k,r in candidates.items()]
    header = dict(practice=digest(PRACTICE),previous=digest(old.ARCHIVE),plan=digest(PLAN),
                  script=digest(Path(__file__)),driver=digest(DRIVER),rules=digest(four.ORACLE),
                  graphs=records,candidates=sha(candidates))
    booked,counts,quota,hashes = {},Counter(),Counter(),[]
    cells = four.table(source/"classic.bin")
    for i in range(0,len(jobs),32):
        packet = jobs[i:i+32]
        stamp = sha([header,packet])
        path = out/("trial-"+str(i)+".json")
        if not path.exists():
            with TemporaryDirectory(dir=out) as tmp:
                rows = old.group(godot,Path(tmp)/"input",packet,old.resource(four.ORACLE))
            compare([j["id"] for j in packet],[r["id"] for r in rows])
            grades = {r["id"]:evaluate(candidates[r["id"]],r,graphs,cells) for r in rows}
            save(path,dict(session=stamp,observed=sha(rows),grades=grades,sealed=sha(grades)))
        observed = read(path)
        compare([stamp,observed["sealed"]],[observed["session"],sha(observed["grades"])])
        hashes.append(digest(path))
        for k,grade in observed["grades"].items():
            meta = candidates[k]
            group = meta["group"]
            counts["choices"] += len(grade["choices"])
            counts["promotions"] += sum("promotion" in t["action"] for t in grade["choices"])
            if grade["immediate"]: counts["immediate"] += 1
            elif not grade["bad"]: counts["uncontested"] += 1
            elif quota[group]>=32: counts["excess"] += 1
            else:
                quota[group] += 1
                booked[k] = dict(meta,**grade)
        print(i+len(packet),len(booked),flush=True)
    compare(len(candidates),len(booked)+sum(counts[k] for k in ("immediate","uncontested","excess")))
    sample = dict(pool=len(candidates),choices=counts,quota=quota,n=len(booked),ids=sha(booked),
                  records=sha(hashes),available=Counter(v["group"] for v in candidates.values()))
    save(out/"boards.json",booked)
    save(out/ARCHIVE.name,dict(header=header,sample=sample))
    print(sample,flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","proof","extra","entry_build","fit","candidate","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    reserve(*(getattr(args,k).resolve() for k in keys))

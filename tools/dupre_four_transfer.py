"""Build independent Classic tests on three other files and unseen rook endings."""
import argparse
from collections import Counter
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_horizon import replace
from check_dupre_entry_cases import entry
from check_dupre_native import compare
from check_dupre_trade_proof import DRIVER, FLAGS, key
import dupre_four as four
from dupre_four import INVALID, KINDS, ROOT, SIDES, STRIP, group, leaves, name, position, resource, unit
from dupre_supplement import digest, read, require, save, sha

PLAN = ROOT/"confirmation.json"
ARCHIVE = ROOT/"transfer-inputs.json"
SEED = 24122407
FILES = ("a","b","c")
KINDS_BY_FILE = ("bishop","knight","pawn")


def instantiate(source,x):
    # Vary only the pawn file in the already checked solver. Ranks,
    # promotion exits and the fully known rook domain are unchanged.
    require(x in range(3),"New file required")
    source = replace(source,"x=12+(k/strip%6)*8;",f"x={8+x}+(k/strip%6)*8;")
    source = replace(source,"y=12+(k/strip/6)*8;",f"y={8+x}+(k/strip/6)*8;")
    source = replace(source,"else y=28+k/stride*8;",f"else y={24+x}+k/stride*8;")
    source = replace(source,"x%8==4 && y%8==4 && x>=12 && y>=12 && x<=52 && y<=52",
        f"x%8=={x} && y%8=={x} && x>={8+x} && y>={8+x} && x<={48+x} && y<={48+x}")
    return replace(source,"y%8==4 && y>=28 && y<=52",f"y%8=={x} && y>={24+x} && y<={48+x}")


def prepare(book,source,proof,out):
    checks = four.verified(book,source)
    saved = four.graphs(proof)
    prior = read(four.TRADE)
    compare(prior["inputs"]["driver"],digest(DRIVER))
    compiler = os.environ.get("CXX","clang++")
    version = subprocess.check_output([compiler,"--version"],text=True).splitlines()[0]
    compare(prior["inputs"]["compiler"],version)
    out.mkdir(exist_ok=True)
    src = book/"src"
    graphs = {("rook","all"):saved["rook"]}
    summary = {}
    for x,label in enumerate(FILES):
        path = out/label
        path.mkdir(exist_ok=True)
        text = instantiate(DRIVER.read_text(),x)
        trial = path/"trade.cpp"
        if not trial.exists(): trial.write_text(text)
        compare(text,trial.read_text())
        exe = path/"solve"
        for kind in KINDS_BY_FILE:
            dest = path/(kind+".bin")
            report = path/(kind+".json")
            header = dict(parent=digest(four.TRADE),code=digest(trial),rules=checks["build"]["source"],
                          table=checks["table"]["values"],compiler=version,flags=FLAGS,kind=kind,file=label)
            if not report.exists():
                print("Solving",label,kind,flush=True)
                if not exe.exists():
                    subprocess.run([compiler,*FLAGS,"-I",ROOT,"-I",src,trial,src/"moves.cpp",src/"resolve.cpp",
                                   "-o",exe],check=True,timeout=120)
                arg = [proof/"rook.bin"] if kind=="bishop" else []
                counts = subprocess.check_output([exe,source/"classic.bin",str(KINDS.index(kind)),dest,*arg],
                                                text=True,timeout=1800)
                fields = dict(zip("states edges terminals captures promotions unknown".split(),map(int,counts.split())))
                compare(6,len(fields))
                compare(prior["graphs"][kind]["states"],fields["states"])
                save(report,dict(header=header,stats=fields,binary=digest(exe),table=digest(dest)))
            record = read(report)
            compare([header,digest(exe),digest(dest)],[record["header"],record["binary"],record["table"]])
            view = memoryview(dest.read_bytes()).cast("b")
            compare(len(saved[kind]),len(view))
            graphs[kind,label] = view
            summary[kind+"."+label] = record
    return summary,graphs,saved


def squares(p,side):
    slots = {}
    for u in p["pieces"]:
        r,c = u["coordinate"]
        kind = u["type"]
        i = (2 if kind!="classic_king" else 0)+int(u["color"]!=side)
        require(i not in slots,"Multiple extras")
        slots[i] = (r if side=="white" else 7-r)*8+c
    compare(4,len(set(slots.values())))
    return [slots[i] for i in range(4)]


def rook_signature(p):
    side, = [u["color"] for u in p["pieces"] if u["type"]=="rook"]
    coords = squares(p,side)
    variants = []
    for mask in (0,7,56,63):
        row = tuple(i^mask for i in coords)
        variants.extend((row,tuple(i%8*8+i//8 for i in row)))
    return min(variants)+(int(side!=p["current_turn"]),)


def excluded(saved):
    rook = {rook_signature(v["position"]) for v in four.candidates(saved).values() if v["kind"]=="rook"}
    for p in entry.cases().values():
        if sorted(u["type"] for u in p["pieces"])==["bishop","classic_king","classic_king","rook"]:
            rook.add(rook_signature(p))
    return rook


def encode(p,side,kind,file):
    if kind=="rook": return key(p,side)[1]
    x = FILES.index(file)
    a,b,c,d = squares(p,side)
    require(d%8==x and 8<=d<56,"Pawn changed file")
    if kind=="pawn":
        require(c%8==x and 8<=c<56,"Pawn changed file")
        band = (d//8-1)*6+c//8-1
    else:
        require(d//8>=3,"Pawn changed rank backwards")
        band = (d//8-3)*64+c
    return band*STRIP+(64*a+b)*2+int(side!=p["current_turn"])


def decode(kind,file,k,flip):
    if kind=="rook": return four.decode(kind,k,flip)
    x = FILES.index(file)
    band,i = divmod(k,STRIP)
    a,b = divmod(i//2,64)
    own,other = (8*(1+band%6)+x,8*(1+band//6)+x) if kind=="pawn" else (band%64,8*(3+band//64)+x)
    colors = SIDES[::-1] if flip else SIDES
    army = []
    for j,(t,sq) in enumerate((("classic_king",a),("classic_king",b),(kind,own),("pawn",other))):
        r,c = divmod(sq,8)
        army.append(unit(t,colors[j%2],7-r if flip else r,c,has_moved=True))
    p = position(colors[i%2],sorted(army,key=lambda u:u["coordinate"]))
    compare(k,encode(p,colors[0],kind,file))
    return p,colors[0]


def candidates(graphs,saved):
    rng = Random(SEED)
    rook = excluded(saved)
    results = {}
    for (kind,file),t in graphs.items():
        for value in (1,0):
            accepted = set()
            n = 192 if kind=="rook" else 96
            for _ in range(250000):
                k = rng.randrange(len(t)//2)
                if k in accepted or t[k]!=value or t[k+len(t)//2]!=value: continue
                p,side = decode(kind,file,k,len(accepted)%2)
                if kind=="rook":
                    signature = rook_signature(p)
                    if signature in rook: continue
                    rook.add(signature)
                accepted.add(k)
                label = kind+"."+file+"."+str(value)
                results[label+"."+str(k)] = dict(root=value,kind=kind,file=file,
                                       side=side,position=p,key=k,group=label)
                if len(accepted)==n: break
            compare(n,len(accepted))
    compare(2112,len(results))
    return results


def evaluate(meta,row,cells,graphs):
    p = meta["position"]
    side,kind,file = meta["side"],meta["kind"],meta["file"]
    compare(meta["key"],encode(row["initial"]["position"],side,kind,file))
    choices = []
    immediate = False
    for move,q in leaves(row):
        immediate |= q["battle"]["over"]
        if q["battle"]["over"] or len(q["pieces"])==3 or "promotion" in move:
            interval = four.outcome(cells,{"rook":graphs["rook","all"]},meta,move,q)
        else:
            require(q["current_turn"]!=p["current_turn"],"Unexpected retained play")
            i = encode(q,side,kind,file)
            l,h = four.bounds(graphs[kind,file],i)
            interval = [-h,-l]
        choices.append(dict(action=move,bounds=interval))
    require(len({sha(x["action"]) for x in choices})==len(choices),"Duplicate promotion")
    compare([meta["root"]]*2,[max(r["bounds"][i] for r in choices) for i in (0,1)],row["id"])
    return dict(immediate=immediate,choices=choices,
                good=[name(r["action"]) for r in choices if r["bounds"][0]==meta["root"]],
                bad=[name(r["action"]) for r in choices if r["bounds"][1]<meta["root"]])


def produce(godot,book,source,proof,out):
    summary,graphs,saved = prepare(book,source,proof,out)
    pool = candidates(graphs,saved)
    header = dict(script=digest(Path(__file__)),plan=digest(PLAN),earlier=digest(four.TRADE),
                  driver=digest(four.DRIVER),rules=digest(four.ORACLE),positions=sha(pool),graphs=summary)
    jobs = [dict(id=k,position=r["position"],lines={}) for k,r in pool.items()]
    cells = four.table(source/"classic.bin")
    evidence,selected,counts,kept = [],{},Counter(),Counter()
    for start in range(0,len(jobs),32):
        part = jobs[start:start+32]
        mark = sha([header,part])
        path = out/("cases-"+str(start)+".json")
        if not path.exists():
            with TemporaryDirectory(dir=out) as tmp:
                rows = group(godot,Path(tmp)/"game",part,resource(four.ORACLE))
            compare([t["id"] for t in part],[v["id"] for v in rows])
            answers = {r["id"]:evaluate(pool[r["id"]],r,cells,graphs) for r in rows}
            save(path,dict(mark=mark,rules=sha(rows),answers=answers,decisions=sha(answers)))
        block = read(path)
        compare([mark,sha(block["answers"])],[block["mark"],block["decisions"]])
        evidence.append(digest(path))
        for k,verdict in block["answers"].items():
            r = pool[k]
            label = r["group"]
            counts["choices"] += len(verdict["choices"])
            counts["promotions"] += sum("promotion" in x["action"] for x in verdict["choices"])
            if verdict["immediate"]: counts["immediate"] += 1
            elif not verdict["bad"]: counts["uncontested"] += 1
            elif kept[label]>=(54 if r["kind"]=="rook" else 18): counts["excess"] += 1
            else:
                kept[label] += 1
                selected[k] = dict(r,**verdict)
        print(start+len(part),len(selected),flush=True)
    compare(len(jobs),len(selected)+sum(counts[k] for k in ("immediate","uncontested","excess")))
    record = dict(header=header,sample=dict(pool=len(pool),counts=counts,kept=kept,decisions=sha(selected),
                   n=len(selected),transcripts=sha(evidence)))
    save(out/"boards.json",selected)
    save(out/ARCHIVE.name,record)
    print(record["sample"],flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","proof","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    produce(*(getattr(args,k).resolve() for k in keys))

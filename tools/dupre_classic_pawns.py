"""Extend the restricted proof experiment to Classic pawns on both sides, preserving history."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_dupre_native import compare
import dupre_classic_proof as base
from dupre_native_controls import unit,position
from dupre_supplement import digest, read, require, save, sha
import review_dupre_classic_pressure as pressure
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp


def replace(src,a,b):
    compare(1,src.count(a))
    return src.replace(a,b)


def expand(cpp,gd):
    """Keep the older experiment byte-for-byte reproducible. Only a two-rank
    last move can affect future options. Keep even irrelevant two-rank moves."""
    cpp = replace(cpp,"    std::optional<Side> pawns;\n","")
    cpp = replace(cpp,"                ensure(!pawns || *pawns == p.side);\n                pawns = p.side;\n","")
    cpp = replace(cpp,"// There can never be an enemy pawn for en passant. Keep ordered identities",
                  "// Retain a possible two-rank history and all ordered identities")
    cpp = replace(cpp,"    append(b.sequence,4);",'''    append(b.sequence,4);
    const auto &h = b.last;
    if (h.from != absent && h.to != absent && std::abs(row(h.from)-row(h.to))==2) {
        append(h.from,1);
        append(h.to,1);
        append(h.id,2);
        append(static_cast<unsigned>(h.type),1);
        append(static_cast<unsigned>(h.side),1);
    } else append(absent,1);''')
    gd = replace(gd,'\tvar pawns := ""\n','')
    gd = replace(gd,'\t\telif p.type_id == &"pawn":\n\t\t\tif not pawns.is_empty() and pawns != p.color: return false\n\t\t\tpawns = p.color\n','')
    gd = replace(gd,"# No pair of enemy pawns exists, so last_move cannot grant en passant.",
                 "# Preserve the full history of any possible two-rank move.")
    gd = replace(gd,"\treturn var_to_bytes(fields)",'''	if not s.last_move.is_empty():
		var before: Vector2i = s.last_move["from"]
		var after: Vector2i = s.last_move["to"]
		if absi(before.x-after.x) == 2: fields.append(s.last_move)
	return var_to_bytes(fields)''')
    # Settle even a possible en passant capture in the final-position shortcut.
    gd = replace(gd,"if full or (pawn and a.target.x in [0,7]):",
                 "if full or (pawn and (a.target.x in [0,7] or (victim == null and a.from.y != a.target.y))):")
    return cpp,gd


def build(godot,folder):
    earlier = folder.parent/"pressure"
    source = pressure.build(godot,earlier)
    generated = expand((earlier/"pressure.cpp").read_text(),base.REFEREE.read_text())
    files = [folder/n for n in ("pawn.cpp","verify.gd")]
    cache = folder/"versions.json"
    if not cache.exists():
        folder.mkdir(parents=True,exist_ok=True)
        for path,data in zip(files,generated): path.write_text(data)
        units = ["-I",base.SRC,*(base.SRC/n for n in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),files[0]]
        binaries = {}
        for label,guard in (("probe",False),("sanitized",True)):
            _,binaries[label] = base.compile_driver(folder,guard,sources=units,name=label)
        save(cache,dict(parent=source,binaries=binaries))
    record = read(cache)
    compare(source,record["parent"])
    for path,data in zip(files,generated): compare(data,path.read_text())
    for label,info in record["binaries"].items(): compare(info["binary"],digest(folder/label))
    return dict(identity=record,extension=digest(Path(__file__)),code=digest(files[0]),judge=digest(files[1]))


def judge(godot,folder,items):
    with TemporaryDirectory(dir=folder) as tmp:
        a,b = Path(tmp)/"in.json",Path(tmp)/"out.json"
        save(a,items)
        size = sum(len(item["tokens"]) for item in items)
        r = subprocess.run([godot,"--headless","--path",".","--log-file",Path(tmp)/"grade.log",
                            "--script",folder/"verify.gd","--","grade",a,b],text=True,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=max(900,size//110))
        require(r.returncode==0 and "SCRIPT ERROR" not in r.stdout and b.is_file(),r.stdout[-1200:])
        results = integers(read(b))
    compare([t["id"] for t in items],[r["id"] for r in results])
    return {r["id"]:r for r in results}


def questions():
    jobs = {}
    for side,enemy,row in (("white","black",3),("black","white",4)):
        victim = unit("pawn",enemy,row,4,has_moved=True)
        pieces = [unit("classic_king","white",7,7,has_moved=True),unit("classic_king","black",0,7,has_moved=True),
                  unit("pawn",side,row,3,has_moved=True),victim]
        extra = pieces+[unit("pawn",enemy,1 if row==3 else 6,1),unit("pawn",side,6 if row==3 else 1,6)]
        for label,gap in (("fresh",2),("stale",1),("missing",0)):
            effect = {"piece_type":"pawn","piece_color":enemy,"to":[row,4],
                      "from":[row+(-1 if row==3 else 1)*gap,4]} if gap else None
            for n in (1,2,3,5):
                b = base.clean(position(side,extra if n==5 else pieces,history=effect))
                key = "-".join([side,label,str(n)])
                player = side if n%2 else enemy
                jobs[key] = base.goal(b,player,True,n,limit=2_000_000)
    return jobs


def calibrate(godot,finder,resist,folder):
    version = build(godot,folder)
    jobs = questions()
    reference = base.layout(finder,resist)["version"]
    answers = base.propose(folder/"probe",jobs)
    compare(answers,base.propose(folder/"sanitized",jobs))
    with TemporaryDirectory(dir=folder) as temp:
        ordinary,_ = base.defense.resolve(godot,resist,Path(temp),jobs)
    tests = {k:base.proposal(k,q,answers[k],True) for k,q in jobs.items()}
    checked = judge(godot,folder,list(tests.values()))
    evidence = {}
    for k,v in answers.items():
        proof = base.confirmed(k,v,checked[k])
        compare(ordinary[k]["status"],proof["status"])
        require(proof["extra"] >= proof["routes"],"Missing settlement")
        evidence[k] = dict(proof,previous=ordinary[k],work=v["work"])
    bad = []
    for side in ("white","black"):
        for n,field in ((1,"routes"),(3,"branches")):
            values = [evidence[side+"-"+mode+"-"+str(n)][field] for mode in ("fresh","stale","missing")]
            compare([values[1]+1,values[1],values[1]],values)
        for x,y in (("fresh","missing"),("missing","fresh")):
            a,b = [tests[side+"-"+mode+"-3"] for mode in (x,y)]
            bad.append(dict(a,position=b["position"]))
    errors = judge(godot,folder,bad)
    require(all(v["error"]=="missing alternatives" for v in errors.values()),"History ignored")
    require(any(v["references"] for v in evidence.values()),"No reuse")
    stamp(folder/"pawn-checked.json",dict(version,verifier=reference,inputs=sha(jobs),results=evidence,
                                        rejected={k:v["error"] for k,v in errors.items()}),True)
    print(len(checked),"controls",len(errors),"rejected",flush=True)


def checked(godot,folder):
    version = build(godot,folder)
    control = folder/"pawn-checked.json"
    ref = read(control)
    compare(version,{k:ref[k] for k in version})
    compare(sha(questions()),ref["inputs"])
    return dict(version,validation=digest(control))


def verify(godot,folder,header,label,q,answer):
    key = sha([header,q,answer])
    path = folder/(key+"-checked.json")
    if not path.exists():
        checked = judge(godot,folder,[base.proposal(label,q,answer)])
        fact = base.confirmed(label,answer,checked[label])
        save(path,dict(version=key,result=fact,signature=sha(fact)))
    proof = read(path)
    compare([key,sha(proof["result"])],[proof["version"],proof["signature"]])
    return proof["result"]


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out","finder","resist"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    calibrate(args.godot,args.finder,args.resist,args.out)

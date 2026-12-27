"""Prove the enlarged search limit safe before testing any claimed improvement."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from build_dupre_horizon import MAX, PLAN, ROOT, board, layout
from check_dupre_book import direct
from check_dupre_native import compare
from dupre_deeper import clock_boards
from dupre_engine_baseline import verified
from dupre_grants import replay
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds, run_search
from dupre_repertoire import REPORT
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper import verify_line
from run_dupre_native_search import group
from run_dupre_wraith_play import bare, scores
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"limits.json"
ORACLE = ROOT/"clock.gd"


def normalized(row):
    if "memo" in row: return dict(row,memo={k:v for k,v in row["memo"].items() if k!="bytes"})
    return row


def equal(old,new):
    compare(normalized(old),normalized(new))
    values = [r.get("memo",{}).get("bytes",0) for r in (old,new)]
    if any(values): require(0<values[0]<=values[1],"Invalid table sizes")
    return tuple(values)


def inputs(boards,dataset):
    compare(193,len(boards))
    for work in read(PLAN)["work"]:
        for k,p in boards.items(): yield request(k,p,7,work=work)
    rows = integers(read(dataset/"players/grade.out"))
    compare(read(REPORT)["starting"],sha(rows))
    for row in rows:
        white,black,*rest = row["id"].split(".")
        if white==black and rest==["start"]:
            k,move,q = next(direct([row]))
            yield dict(q,id=k+"."+move,work=300000,depth=7)


def parity(control,engine,boards,dataset):
    jobs = list(inputs(boards,dataset))
    compare(587,len(jobs))
    signatures,storage,by_limit = [],set(),{}
    for i in range(0,len(jobs),16):
        part = jobs[i:i+16]
        a,b = [run_search(exe,part) for exe in (control,engine)]
        for q,x,y in zip(part,a,b):
            storage.add(equal(x,y))
            key = str(q["work"])
            by_limit.setdefault(key,Counter())[x.get("stop") or x["status"]] += 1
        signatures.append(sha(a))
        print("Checked",i+len(part),len(jobs),flush=True)
    require(len(storage)==2 and (0,0) in storage,"Unexercised table storage")
    return dict(cases=len(jobs),inputs=sha(jobs),decisions=sha(signatures),limits=by_limit,memo=max(storage))


def clocks():
    """Two uninterrupted pawn choices for each actor through ten primaries."""
    tests = {}
    for key,p in clock_boards().items():
        hit,side,mode = key.split(".")
        for piece in p["pieces"]:
            if piece["type"]=="pawn":
                piece["coordinate"][0] = 6 if piece["color"]=="white" else 1
        p["autonomous_entities"][0]["custom"]["next_move_turn"] += 1
        tests[f"{int(hit)+2}.{side}.{mode}"] = p
    return tests


def bounds(godot,out,engine,sanitized):
    tasks = []
    alternatives = {}
    lines = {}
    for key,p in clocks().items():
        hit,side,mode = key.split(".")
        impact = int(hit)+(2 if mode=="late" else 0)
        q = dict(request(key,p,10),exact=True)
        with_extension,ordinary = run_search(engine,[q,dict(q,witness=False)])
        compare([with_extension,ordinary],run_search(sanitized,[q,dict(q,witness=False)]))
        for result,witness in ((with_extension,True),(ordinary,False)):
            verify_line(result,10,witness)
            for it in result["iterations"]:
                lines[sha([p,it["score"],it["line"]])] = p,it,False
                due = impact<=it["depth"]+int(witness)
                if due:
                    score = (1000000.0-impact)*(1 if impact%2 else -1)
                    compare([score,impact],[it["score"],len(it["line"])])
                else: require(abs(it["score"])<990000,"Premature win claim")
        for d in (8,9,10):
            r, = run_search(engine,[request(key,p,d)])
            require(r["depth"]==d or r["verification"]=="strategy_win","Unaccounted short search")
            compare([it["score"] for it in with_extension["iterations"][:r["depth"]]],
                    [it["score"] for it in r["iterations"]])
            if r["depth"]==d:
                ref = dict(with_extension,tables=with_extension["tables"][:d])
                compare_bounds(r,ref)
            limit = d+int(impact==d+1)
            label = key+"/"+str(d)
            tasks.append(dict(id=label,position=p,cost=50,horizon=limit))
            alternatives[label] = scores(with_extension["tables"][d-1])
    results = integers(group(godot,out/"clock",tasks,"res://"+str(ORACLE.relative_to(Path.cwd()))))
    compare([j["id"] for j in tasks],[r["id"] for r in results])
    for r in results:
        compare(2,len(r["roots"]))
        compare(r["id"] in ("9.white.late/10","9.black.late/10"),r["promotions"]>0)
        compare({sha(bare(t["move"])):t["score"] for t in r["roots"]},alternatives[r["id"]],r["id"])
    return dict(tests=len(results),roots=sum(len(r["roots"]) for r in results),
                oracle=digest(ORACLE),promotions=sum(r["promotions"] for r in results),
                transitions=sum(r["work"] for r in results),inputs=sha(tasks),exhaustive=sha(results)),lines


def invalid(control,engine,sanitized):
    start = board("white")
    old = [request("",start,d) for d in range(8,MAX+1)]
    compare([dict(status="unsupported")]*len(old),run_search(control,old))
    bad = [request("bad",start,d) for d in (0,-1,MAX+1,1.5,True,False,"10",None,2**32)]
    bad.append({k:v for k,v in request("incomplete",start).items() if k!="depth"})
    for exe in (engine,sanitized):
        compare([dict(status="unsupported")]*len(bad),run_search(exe,bad))
    return dict(previous=len(old),invalid=len(bad))


def verify(godot,baseline,book,direct,trial,out):
    verified(baseline)
    stamp = layout(trial,book)
    out.mkdir()
    control = players(book)[0]/"checks"
    engine,sanitizer = [trial/k/"checks" for k in ("engine","guard")]
    parsers = invalid(control,engine,sanitizer)
    print("Boundaries",parsers,flush=True)
    checked,lines = bounds(godot,out,engine,sanitizer)
    print("Exhaustive",checked,flush=True)
    for side in ("white","black"):
        p = board(side)
        q = request(side,p,MAX)
        r, = run_search(engine,[q])
        compare([r],run_search(sanitizer,[q]))
        verify_line(r,MAX)
        compare([MAX,MAX,1,MAX*(MAX+1)//2],[r["depth"],len(r["line"]),len(r["root_rows"]),r["resolutions"]])
        for it in r["iterations"]:
            lines[sha([p,it["score"],it["line"]])] = p,it,False
    forecasts = replay(godot,out,lines)
    tests = parity(control,engine,read(baseline/"boards.json"),direct)
    return dict(build=stamp,script=digest(Path(__file__)),plan=digest(PLAN),parsers=parsers,
                clock=checked,replay=forecasts,regression=tests)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    paths = ("godot","baseline","book","direct","trial","out")
    for name in paths: parser.add_argument("--"+name,type=Path,required=True)
    args = parser.parse_args()
    report = verify(*(getattr(args,k).resolve() for k in paths))
    save(args.out/ARCHIVE.name,report)
    print(report["regression"])

"""Check every root value, prompt and exclusion in the Classic lookup trial."""
import argparse
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_ending_trial import PLAN,layout
from check_dupre_endings import ARCHIVE as RULES, decisions,decode,encode,name,scan,table,value,verified
from check_dupre_horizon import inputs
from check_dupre_native import compare
from dupre_engine_baseline import verified as baseline_check
from dupre_engine_cases import ORACLE,group,resource
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_supplement import digest,read,require,save,sha
from solve_dupre_endings import ROOT,STRIP

ARCHIVE = ROOT/"player.json"


def score(distance):
    return (1_000_000.0 if distance>0 else -1_000_000.0)-distance if distance else 0.0


def identify(distance):
    return "win" if distance>0 else "loss" if distance<0 else "hold"


def inspect(r,cells,p,answers=None):
    d = value(cells,p)
    expect = dict(status="completed",stop="",verification="tablebase",depth=0,attempted=0,
                  tables=[],iterations=[],root_rows=[],value=score(d))
    for k,v in expect.items(): compare(v,r[k],k)
    t = r["tablebase"]
    compare([identify(d),abs(d),len(t["routes"])],[t["outcome"],t["distance"],t["options"]])
    if answers:
        compare([dict(action=a,bound="exact",value=score(v)) for a,v in answers],t["routes"])
    compare([r["value"],r["line"]],[max(x["value"] for x in t["routes"]),
            [next(x["action"] for x in t["routes"] if x["value"]==r["value"])]])
    promotes = sum("promotion" in x["action"] for x in t["routes"])
    require(promotes in (0,4),"Incomplete promotion")
    compare([t["options"],t["options"]+promotes//4],[r["leaves"],r["resolutions"]])
    compare(dict(prompts=promotes//4,choices=promotes,pruned=0),r["promotion_work"])
    return dict(distance=d,selected=name(r["line"][0]),options=t["options"],work=r["resolutions"])


def samples(godot,folder,source,jobs,cells,engines):
    # Compare full move identities against the same independent Godot
    # reference. The archived summary only contains printable names.
    report = read(RULES)
    compare(sha(jobs),report["jobs"])
    rows = []
    for i in range(0,len(jobs),64):
        rows.extend(group(godot,folder/str(i),jobs[i:i+64],resource(ORACLE)))
    compare(report["results"]["transcripts"],sha(rows))
    compare([t["id"] for t in jobs],[r["id"] for r in rows])
    cases,roots,signatures = {},{},[]
    for i in range(0,len(jobs),24):
        block = rows[i:i+24]
        questions = [request(v["id"],v["initial"]["position"],7) for v in block]
        tests = [run_search(exe,questions) for exe in engines]
        compare(*tests)
        signatures.append(sha(tests[0]))
        for q,row,r in zip(questions,block,tests[0]):
            k = row["id"]
            distance,opts = decisions(row,cells)
            v = cases[k] = inspect(r,cells,q["position"],opts)
            compare([distance,report["tests"][k]["optimal"][0]],[v["distance"],v["selected"]])
            roots[k] = opts
    save(source/"roots.json",roots)
    return dict(positions=len(cases),choices=sum(v["options"] for v in cases.values()),
                work=sum(v["work"] for v in cases.values()),answers=sha(signatures),
                cases=sha(cases),moves=sha(roots))


def batches(exe,requests):
    rows = []
    for i in range(0,len(requests),24): rows.extend(run_search(exe,requests[i:i+24]))
    compare(len(requests),len(rows))
    return rows


def regression(baseline,direct,cells,engines):
    baseline_check(baseline)
    jobs = list(inputs(read(baseline/"boards.json"),direct))
    compare(587,len(jobs))
    a,b = [batches(e,jobs) for e in engines]
    changed = {}
    for i,(q,x,y) in enumerate(zip(jobs,a,b)):
        if x==y:
            require("tablebase" not in y,"Unexpected table signal")
            continue
        require(q["work"]>0 and "opening" not in q,"Unrequested override")
        changed[str(i)] = dict(inspect(y,cells,q["position"]),case=q["id"],work_limit=q["work"],
                               different=x["line"][0]!=y["line"][0])
    return dict(tests=len(jobs),inputs=sha(jobs),prior=sha(a),trial=sha(b),changed=changed)


def excluded():
    board = decode(65*STRIP+(60*64+4)*2)
    for k,v in (("current_hp",2),("stunned",True),("attack_power",2),("granted_movement_types",["rook"]),
                ("type","quarterly_initiative_king")):
        p = deepcopy(board)
        m, = [m for m in p["pieces"] if m["color"]=="black"]
        m[k] = v
        if k=="current_hp": m["max_hp"] = 2
        if k=="stunned": m["stun_timer"] = 2
        if k=="type": m["current_hp"] = m["max_hp"] = 2
        yield request(k,p,3,840)
    p = decode(257*STRIP+(60*64+4)*2)
    next(m for m in p["pieces"] if m["type"]=="pawn")["has_moved"] = False
    yield request("off_rank",p,3,840)
    yield dict(request("ordinary",board,3,840),exact=True)


def limits(engines,cells):
    original,quick,guard = engines
    jobs = list(excluded())
    for q in jobs:
        if not q.get("exact"): compare(None,encode(q["position"]))
    for i in (257,1,313):
        p = decode(i*STRIP+(60*64+4)*2)
        base = request("limit",p,7)
        answer, = run_search(quick,[base])
        inspect(answer,cells,p)
        n = len(answer["tablebase"]["routes"])
        if answer["promotion_work"]["prompts"]: n -= 3
        jobs.extend(dict(base,work=work) for work in (0,1,n,n+3))
        arrived, = run_search(quick,[dict(base,work=n+4)])
        compare(answer,arrived)
        clock, = run_search(quick,[dict(base,ms=0)])
        require(clock.get("stop")=="clock" and "tablebase" not in clock and not clock["iterations"],"Deadline credit")
    a,b,c = [batches(e,jobs) for e in engines]
    compare(a,b)
    compare(b,c)
    require(not any("tablebase" in row for row in b),"False eligibility")
    return dict(excluded=len(jobs),inputs=sha(jobs),results=sha(a),clocks=3)


def audit(godot,book,baseline,direct,source,trial,out):
    record = verified(book,source)
    build = layout(trial,book)
    cells = table(source/"classic.bin")
    jobs = list(scan(cells,record))
    engines = [players(book)[0]/"checks",trial/"engine/checks",trial/"guard/checks"]
    limits_check = limits(engines,cells)
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        evidence = samples(godot,Path(temp),out,jobs,cells,engines[1:])
    controls = regression(baseline,direct,cells,engines[:2])
    return dict(script=digest(Path(__file__)),trial=build,plan=digest(PLAN),rules=digest(RULES),
                sample=evidence,limits=limits_check,controls=controls)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","baseline","direct","source","trial","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    report = audit(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,report)
    print(report["sample"],report["limits"],len(report["controls"]["changed"]))

"""Audit the combined candidate before using its worker under a real deadline."""
from pathlib import Path

from build_dupre_combined import ROOT, engines
from check_dupre_native import compare
from check_dupre_root_order import inspect
from check_dupre_strategy import align, failed, stop
from dupre_combined import SETS, args_of, arguments, prove, roster, sealed
from dupre_deeper_order import run, trial
from dupre_grants import advance, extra, name, replay
from dupre_lab_play import replay as certificates
from dupre_native_coverage import request
from dupre_root_order import CONTROL, ROOT as EARLIER, load
from dupre_strategy import LABEL
from dupre_supplement import digest, read, require, save, sha
from measure_dupre_grants import ordinary, quarterly, record
from run_dupre_deeper_timed import immediate
from time_dupre_grants import panel

ARCHIVE = ROOT/"checks.json"


def compare_windows(r):
    require(r["status"]=="completed","Incomplete comparison")
    compare([r["depth"]]*3,[len(r["tables"]),len(r["iterations"]),r["attempted"]])
    legal = inspect(r["tables"][0],r["iterations"][0])
    for it,tab in zip(r["iterations"],r["tables"]):
        require(legal==inspect(tab,it),"Lost a route between iterations")
    compare([r["line"],r["value"]],[r["iterations"][-1]["line"],r["iterations"][-1]["score"]])


def compare_version(tests,results,sweep):
    prior = read(EARLIER/"screen.json")["index"]
    compare(prior,read(sweep/"index.json"))
    log,starts = {},{}
    for key,rs in results.items():
        if key=="extras": continue
        compare(prior["cases"][key],sha(tests[key]))
        before = load(sweep,key,CONTROL)
        ordered = load(sweep,key,"late")
        new = {}
        valid = 0
        for k,r in rs.items():
            p = tests[key][k]
            if before[k]["status"]=="unsupported":
                compare(before[k],r)
                continue
            valid += 1
            a = ordered[k]
            if not quarterly(p) and not r.get("strategy_work"):
                compare(ordinary(a),ordinary(r),k)
            if not quarterly(p):
                for x,y in zip(a["iterations"],r["iterations"]):
                    compare([x["line"],x["score"]],[y["line"],y["score"]])
            old = before[k]
            if (old["line"][0],old["depth"],old["value"])==(r["line"][0],r["depth"],r["value"]): continue
            new[k] = entries = []
            for legacy,s in ((True,old),(False,r)):
                m = s["line"][0]
                tag = sha([p,m,legacy])
                starts[tag] = dict(id=tag,position=p,moves=[m],cost=50,old=legacy)
                entries.append(dict(record(s),safety=tag))
        def cost(a): return sum(t.get("resolutions",0) for t in a.values())
        log[key] = dict(total=len(rs),supported=valid,inputs=sha(tests[key]),
                        work=[cost(before),cost(ordered),cost(rs)],changes=new)
    return log,starts


def compare_proof(reference,engine,guard,tests,results,out):
    # Every new stop must equal an ordinary search at the last published
    # depth. Cover complete choice lists and bound labels, including ties.
    boards = tests["five"]
    compare(results["five"],trial(guard/"checks",boards))
    claims = {}
    for key,rows in results.items():
        for k,r in rows.items():
            if not r.get("depth"): continue
            compare_windows(r)
            extra(r)
            if key!="extras" and not r.get("strategy_work"): continue
            p = tests[key][k]
            tag = sha([p,r["depth"],r["line"],r.get("strategy")])
            claims[tag] = p,r
    # Existing short and retained-turn certificates are tried below
    # the cap. Give all controls without a proof attempt their original cap.
    jobs = [request(k,p,a["depth"] if a.get("strategy_work") else 7) for k,(p,a) in claims.items()]
    ref = run(reference,jobs)
    for (p,a),b in zip(claims.values(),ref): align(b,a)
    inputs = [request(k,p,7) for k,p in tests["extras"].items()]
    debug = run(guard,inputs)
    compare(list(results["extras"].values()),debug)
    save(out/"no_proof.json",ref)
    representatives = {k:t for k,t in claims.items() if t[1]["verification"]==LABEL}
    require(all(any(v<0 for v in a["strategy"]) for p,a in representatives.values()),"No opposing action")
    cuts = stop(engine,representatives)
    compare(cuts,stop(guard,representatives))
    return dict(reference=sha(ref),ordinary=len(ref),debug=[len(boards),len(debug)],cuts=cuts),claims


def verify_safety(godot,out,starts,log):
    verdicts = advance(godot,out,list(starts.values()))
    questions = {r["id"]:dict(id=r["id"],position=r["position"],actor=starts[r["id"]]["position"]["current_turn"])
                 for r in verdicts}
    checks = immediate(godot,out,questions)
    for k,r in checks.items():
        r["lost"] = bool(r["losses"] or (r["winner"] and r["winner"] not in ("draw",questions[k]["actor"])))
    issues = []
    for key,t in log.items():
        for k,(a,b) in t["changes"].items():
            if not checks[a["safety"]]["lost"] and checks[b["safety"]]["lost"]: issues.append([key,k])
    return checks,issues


def question_results(rows):
    report = {}
    for k,item in panel().items():
        r = rows[k]
        play = name(r["line"][0])
        if "safe" in item:
            success = play in item["safe"]
        else:
            success = (play==item["name"] and r["verification"]==LABEL and r["value"]==1000000-item["depth"])
        report[k] = dict(success=success,**record(r))
    return report


def check(folder,baseline,corner,public,out,godot,sweep,grade):
    grade.mkdir()
    reference,engine,guard = engines(folder)
    tests = roster(baseline,corner,public)
    results = sealed(folder,tests,out)
    log,critical = compare_version(tests,results,sweep)
    for tag,x in log.items(): print(tag,x["work"],len(x["changes"]),flush=True)
    comparisons,claims = compare_proof(reference,engine,guard,tests,results,grade)
    print("Compared",comparisons,flush=True)
    trees = prove(godot,grade/"positive",claims)
    invalid = failed(godot,grade/"negative",claims)
    lines,proofs = {},{}
    for key,rs in results.items():
        for k,r in rs.items():
            p = tests[key][k]
            if r.get("verification")=="reply_win": proofs[sha([p,r["proof"]])] = p,r
            for it in r.get("iterations",[]):
                lines[sha([p,it["line"],it["score"]])] = p,it,False
    defended = certificates(godot,grade,proofs,{})
    safety = grade/"safety"
    safety.mkdir()
    answers,issues = verify_safety(godot,safety,critical,log)
    questions = question_results(results["extras"])
    verified = replay(godot,grade,lines)
    report = dict(source=read(folder/"builds.json")["source"],index=read(out/"index.json"),
                  script=digest(Path(__file__)),reference=digest(EARLIER/"screen.json"),
                  results=log,comparisons=comparisons,strategies=trees,rejected=invalid,certificates=defended,
                  safety=answers,losses=issues,studies=questions,lines=verified)
    save(grade/ARCHIVE.name,report)
    print(len(trees),"strategies",len(answers),"decision checks",issues,
          [k for k,r in questions.items() if not r["success"]],verified)


if __name__=="__main__":
    parser = arguments(__doc__)
    for k in ("godot","sweep","grade"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    check(*args_of(args),args.godot.resolve(),args.sweep.resolve(),args.grade.resolve())

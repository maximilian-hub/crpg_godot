"""Propose optional attacks with the frozen Advanced rule engine. Grade only by game replay."""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import ROOT as ENGINE, SRC, compile_driver, files
from check_dupre_native import compare
from dupre_advanced_package import TESTED, output, rules
from dupre_classic_proof import BOARDS, tasks
from dupre_grants import name
import dupre_proofs as general
from dupre_supplement import digest, read, require, save, sha
from review_dupre_advanced_records import clean
from time_dupre_advanced_regular import stamp

ROOT = ENGINE / "forcing"
PLAN = ROOT / "plan.json"
DRIVER = ROOT / "driver.cpp"
HEADER = ROOT / "strategy.hpp"


def settings():
    p = read(PLAN)
    steps = p["steps"]
    compare([3, 5, 7, 9, 11], [s[0] for s in steps])
    compare([63488, 65536, 250000, 3], [p[f] for f in ("budget", "comparison", "usec", "rounds")])
    require(all(type(d) is int and type(n) is int and n > 0 for d,n in steps), "Invalid stages")
    compare(p["budget"],sum(n for d,n in steps))
    return p


def build(godot, out, create=False):
    release = read(TESTED)
    inputs = dict(engine=sha(files(SRC)), driver=digest(DRIVER), header=digest(HEADER))
    compare([release["version"]["source"],release["godot"],release["rules"]],
            [inputs["engine"],output(godot,"--version"),rules()])
    record = out/"build.json"
    if create and not record.exists():
        out.mkdir(parents=True,exist_ok=True)
        units = ["-I",SRC,*(SRC/f for f in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),DRIVER]
        binaries = {}
        for label,guard in (("probe",False),("sanitized",True)):
            _,binaries[label] = compile_driver(out,guard,sources=units,name=label)
        if not (out/"general").exists(): general.build(out/"general")
        save(record,dict(inputs=inputs,binaries=binaries,finder=general.checked(out/"general")))
    data = read(record)
    compare([inputs,general.checked(out/"general")],[data["inputs"],data["finder"]])
    for label in ("probe","sanitized"):
        compare(digest(out/label),data["binaries"][label]["binary"])
    return dict(build=data,release=digest(TESTED),plan=digest(PLAN),judge=digest(general.JUDGE),
                verification=digest(Path(general.__file__)),script=digest(Path(__file__)))


def schedule(p, board):
    compare(clean(board),board)
    steps = [dict(depth=d,limit=n) for d,n in p["steps"]]
    return dict(general.goal(board,board["current_turn"],True,steps[-1]["depth"],limit=p["budget"]),steps=steps)


def validate(q, r):
    attempts = r["attempts"]
    stages = q.get("steps", [q])
    require(0 < len(attempts) <= len(stages), "Missing stages")
    moves = 0
    for i,(s,a) in enumerate(zip(stages,attempts)):
        compare(s["depth"],a["depth"])
        require(0 <= a["prompts"] <= a["work"] <= s["limit"], "Resolution budget")
        require(0 <= a["hits"] <= a["nodes"] and 0 <= a["excluded"] <= a["examined"], "Invalid counts")
        require(0 <= a["deepest"] <= s["depth"], "Unbounded search")
        moves += a["work"]
        if a["status"] == "limit":
            compare(a["work"],s["limit"])
        if i+1 < len(attempts):
            require(a["status"] in ("limit","unknown") and a["work"] > 0,"Unexpected restart")
    compare([attempts[-1]["status"], moves],[r["status"],r["work"]])
    require(moves <= q["limit"] and r["us"] >= 0,"Exceeded request")
    stop = r["status"]
    require(stop in ("candidate","limit","unknown","interrupted","unsupported"), "Unexpected status")
    if stop == "candidate":
        require(r["tokens"] and r["tokens"][0]>0, "Missing selection")
        require(sum(max(1,-v) for v in r["tokens"])<=attempts[-1]["work"],"Underreported search")
    else:
        compare([],r["tokens"])
    if stop in ("limit","unknown") and len(attempts)<len(stages):
        compare(0,attempts[-1]["work"])
    if "usec" in q and r["us"] >= q["usec"]:
        compare("interrupted",stop)


def probe(exe, jobs, *, timed=False):
    result = subprocess.run([exe],input=json.dumps(list(jobs.values())),capture_output=True,text=True,timeout=900)
    require(result.returncode==0 and not result.stderr.strip(),result.stderr[-900:] or "No answer")
    rows = json.loads(result.stdout)
    compare(len(jobs),len(rows))
    for q,r in zip(jobs.values(),rows):
        validate(q,r)
        if not timed: r.pop("us")
    return dict(zip(jobs,rows))


def certify(godot, folder, jobs, rows):
    compare(list(jobs),list(rows))
    yes = {k:r for k,r in rows.items() if r["status"]=="candidate"}
    if not yes: return {}
    tests = {}
    for k,r in yes.items():
        # A certificate must stand at the depth actually tried, even when
        # the full request would have allowed several more actions.
        d = r["attempts"][-1]["depth"] if "attempts" in r else jobs[k]["depth"]
        tests[k] = dict(jobs[k],depth=d)
    with TemporaryDirectory(dir=folder) as tmp:
        verified = general.verified(godot,Path(tmp)/"replay",tests,yes)
    proofs = {}
    for k,r in verified.items():
        s = r["summary"]
        root, = s["roots"]
        compare([s["latest"],s["leaves"]],[root["latest"],root["leaves"]])
        proofs[k] = dict(action=root["action"],first=name(root["action"]),tokens=sha(r["tokens"]),
                         **{v:s[v] for v in ("latest","actions","leaves","prompts","answers")})
    return proofs


def reject(godot, out, job, answer):
    valid = answer["tokens"]
    at = next(i for i,n in enumerate(valid) if n < -1)
    defects = dict(short=valid[:-1],long=valid+[1],incomplete=valid[:at]+[valid[at]+1]+valid[at+1:],
                   illegal=[0]+valid[1:])
    items = [general.question(k,job,v) for k,v in defects.items()]
    items.append(dict(general.question("late",job,valid),depth=1))
    with TemporaryDirectory(dir=out) as tmp:
        tests = general.judge(godot,Path(tmp)/"false",items)
    require(all(v["error"] for v in tests.values()),"Accepted a defective claim")
    return {k:v["error"] for k,v in tests.items()}


def calibrate(godot,out):
    version = build(godot,out,True)
    p = settings()
    jobs = {k:dict(q,limit=p["comparison"]) for k,q in tasks().items()}
    groups = dict(selective=jobs,uncached={k:dict(q,reuse=False) for k,q in jobs.items()},
                  wide={k:dict(q,wide=True) for k,q in jobs.items()},
                  schedule={k:schedule(p,q["position"]) for k,q in jobs.items()})
    evidence = {}
    for mode,g in [("finder",jobs),*groups.items()]:
        if mode == "finder":
            results = general.propose(out/"general",g)
        else:
            results = probe(out/"probe",g)
            compare(results,probe(out/"sanitized",g))
        positives = certify(godot,out,g,results)
        for k,row in results.items():
            row.pop("tokens")
            if k in positives: row["proof"] = positives[k]
        evidence[mode] = results
        print(mode,{k:(r["status"],r["work"],r.get("proof",{}).get("latest")) for k,r in results.items()},flush=True)
    compare({"60424-control","60424-departure"},
            {k for k,v in evidence["schedule"].items() if v["status"]=="candidate"})
    sample = jobs["60424-control"]
    checks = dict(cancel=dict(sample,cancel=True),deadline=dict(sample,usec=0),zero=dict(sample,limit=0),
                  one=dict(sample,limit=1),beyond=dict(sample,depth=25),none=dict(sample,depth=0))
    stops = probe(out/"probe",checks)
    compare(stops,probe(out/"sanitized",checks))
    compare(["interrupted","interrupted","limit","limit","unsupported","unsupported"],
            [v["status"] for v in stops.values()])
    answer = probe(out/"probe",dict(check=sample))["check"]
    compare(evidence["selective"]["60424-control"]["proof"]["tokens"],sha(answer["tokens"]))
    rejected = reject(godot,out,sample,answer)
    stamp(out/"controls.json",dict(version,boards=digest(BOARDS),inputs=sha(groups),results=evidence,
                                     stops=stops,rejections=rejected),True)
    print("Verified",sum("proof" in r for rows in evidence.values() for r in rows.values()),"claims",rejected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("godot","out"): parser.add_argument("--"+arg,type=Path,required=True)
    args = parser.parse_args()
    calibrate(args.godot.resolve(),args.out.resolve())

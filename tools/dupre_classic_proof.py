"""Build and test a compact offline Classic proof. No game worker uses this code."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import ROOT as ENGINE, SRC, compile_driver, files
from build_dupre_resistance import layout
from check_dupre_native import compare
from dupre_advanced_package import TESTED, output, rules
from dupre_engine_cases import resource
from dupre_grants import name
from dupre_native_controls import position, unit
from dupre_proofs import goal
from dupre_supplement import digest, read, require, save, sha
import review_dupre_advanced_counterplay as counter
import review_dupre_advanced_defenses as defense
from review_dupre_advanced_records import clean
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp

ROOT = ENGINE / "classic_proof"
SOURCE = ROOT / "propose.cpp"
REFEREE = ROOT / "verify.gd"
PLAN = ROOT / "plan.json"
BOARDS = ROOT / "boards.json"
EARLIER = ENGINE / "advanced" / "forks-mirrors.json"
NEGATIVE = -1000000
EXACT = ("won", "survives")


def original():
    prior = read(EARLIER)
    jobs = {}
    for row in prior["rows"].values():
        for arm, case in row["tests"].items():
            label = row["game"].split("-")[1] + "-" + arm
            jobs[label] = (case, row["target"], row["finish"]-1)
    compare(4, len(jobs))
    return jobs


def tasks():
    boards, old = read(BOARDS), original()
    compare(set(old), set(boards))
    jobs = {}
    for k, (code, side, d) in old.items():
        cell = boards[k]
        compare([code, clean(cell["board"])], [cell["case"], cell["board"]])
        jobs[k] = goal(cell["board"], side, True, d, limit=read(PLAN)["work"])
    return jobs


def reproduce(godot, root, book, build):
    """Regenerate the four inputs from the actual earlier trajectories, without shipping private streams."""
    _, raw = counter.requests(godot, root, book, build)
    compare(read(BOARDS), {k: dict(case=code, board=clean(raw[code]["position"]))
                           for k, (code, _, _) in original().items()})


def setup(godot, folder):
    folder.mkdir(parents=True, exist_ok=True)
    receipt = read(TESTED)
    compare([receipt["godot"], receipt["rules"]], [output(godot, "--version"), rules()])
    inputs = dict(source=digest(SOURCE), engine=sha(files(SRC)))
    versions = folder / "binaries.json"
    if not versions.exists():
        units = ["-I", SRC, *(SRC / n for n in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")), SOURCE]
        compilers = {}
        for name, guard in (("probe", False), ("sanitized", True)):
            _, compilers[name] = compile_driver(folder, guard, sources=units, name=name)
        save(versions, dict(inputs=inputs, compilers=compilers))
    record = read(versions)
    compare(inputs, record["inputs"])
    for mode in ("probe", "sanitized"):
        compare(digest(folder/mode), record["compilers"][mode]["binary"])
    return dict(record, judge=digest(REFEREE), script=digest(Path(__file__)), boards=digest(BOARDS),
                tested=digest(TESTED), earlier=digest(EARLIER), plan=digest(PLAN))


def propose(exe, jobs):
    p = subprocess.run([exe], input=json.dumps(list(jobs.values())), text=True, capture_output=True, timeout=5400)
    require(p.returncode == 0 and not p.stderr.strip(), p.stderr[-1000:] or "No proposal")
    rows = json.loads(p.stdout)
    compare(len(jobs), len(rows))
    limits = read(PLAN)
    for q, row in zip(jobs.values(), rows):
        require(0 <= row["work"] <= q["limit"] and row["entries"] <= limits["entries"], "Work exceeded")
        require(row["status"] in (*EXACT, "limit", "unsupported"), "Unknown outcome")
        if row["status"] not in EXACT:
            compare([], row["tokens"])
        else:
            require(len(row["tokens"]) <= limits["tokens"], "Oversize proof")
    return dict(zip(jobs, rows))


def proposal(k, q, row, full=False):
    require(row["status"] in EXACT, "Unfinished proposal " + k)
    return dict(id=k, position=q["position"], side=q["side"], depth=q["depth"],
                tokens=row["tokens"], win=row["status"] == "won", full=full)


def judge(godot, folder, items):
    count = sum(len(j["tokens"]) for j in items)
    with TemporaryDirectory(dir=folder) as tmp:
        base = Path(tmp)
        a, b = base/"in.json", base/"out.json"
        save(a, items)
        process = subprocess.run([godot, "--headless", "--path", ".", "--log-file", base/"check.log",
                    "--script", resource(REFEREE), "--", "grade", a, b], timeout=max(900, count//110),
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        require(process.returncode == 0 and "SCRIPT ERROR" not in process.stdout and b.is_file(),
                process.stdout[-1200:])
        rows = integers(read(b))
    compare([q["id"] for q in items], [r["id"] for r in rows])
    return {r["id"]: r for r in rows}


def confirmed(k, answer, check):
    require(not check["error"], k + " " + check["error"])
    counts = check["summary"].copy()
    roots = [name(m) for m in counts.pop("roots")]
    compare([answer["commands"], answer["references"], answer["safe"]],
            [counts["actions"] + counts["prompts"], counts["references"], counts["safe"]])
    compare(1 + answer["commands"], len(answer["tokens"]) + counts["leaves"])
    require(counts["leaves"] + counts["safe"] > 0, "Missing evidence")
    return dict(status=answer["status"], first=roots[0] if len(roots) == 1 else "",
                branches=len(roots), tree=sha(answer["tokens"]), **counts)


def controls():
    cases = {k + "-" + str(d): dict(q, depth=d) for k, q in tasks().items() for d in (1, 3, 5)}
    a = unit("classic_king","white",7,4,has_moved=True)
    b = unit("classic_king","black",0,4,has_moved=True)
    for side in ("white", "black"):
        enemy = "black" if side == "white" else "white"
        row = 1 if side == "white" else 6
        for kind, piece in (("promotion",unit("pawn",side,row,0,has_moved=True)),
                           ("capture",unit("rook",side,row,4,has_moved=True)),
                           ("promote-attack",unit("pawn",side,row,3,has_moved=True))):
            p = clean(position(side,[a,b,piece]))
            for acting, n in ((side,1), (side,3), (enemy,2)):
                tag = side + "-" + kind + "-" + str(n)
                cases[tag] = goal(p, acting, True, n, limit=2000000)
    return cases


def negative(items):
    tests = {}
    def change(k, source, **values):
        tests[k] = dict(items[source], id=k, **values)
    base = "60421-control-3"
    leaf = "60421-control-1"
    change("early_leaf",base,tokens=[NEGATIVE])
    change("forward",base,tokens=[0])
    change("omitted",base,tokens=items[base]["tokens"][:-1])
    change("subset",base,tokens=[-1])
    change("trailing",leaf,tokens=[NEGATIVE, NEGATIVE])
    change("unsafe", "black-capture-1", tokens=[NEGATIVE],win=False)
    change("bad_choice", "white-capture-1", tokens=[900])
    reference = "60421-control-5"
    tokens = items[reference]["tokens"].copy()
    tokens[1] = 0
    change("unseen",reference,tokens=tokens)
    for field, value in (("has_moved",False),("max_hp",2),("current_cooldown",1)):
        p = deepcopy(items[leaf]["position"])
        next(u for u in p["pieces"] if u["type"]=="classic_king")[field] = value
        change(field,leaf,position=p)
    p = deepcopy(items["white-promotion-1"]["position"])
    p["pieces"].append(unit("pawn","black",1,7))
    change("both_pawns","white-promotion-1",position=p)
    return list(tests.values())


def receipt(header, **results):
    require(not header.keys() & results.keys(), "Cannot replace the build identity with trial results")
    return dict(header, **results)


def calibrate(godot, finder, resist, folder, header):
    known = layout(finder,resist)
    jobs = controls()
    answers = propose(folder/"probe",jobs)
    compare(answers, propose(folder/"sanitized",jobs))
    with TemporaryDirectory(dir=folder) as tmp:
        regular, _ = defense.resolve(godot,resist,Path(tmp),jobs)
    items = {k:proposal(k,q,answers[k],True) for k,q in jobs.items()}
    checks = judge(godot,folder,list(items.values()))
    results = {}
    for k,v in answers.items():
        row = confirmed(k,v,checks[k])
        compare(regular[k]["status"], row["status"])
        require(row["extra"] >= row["routes"], "Skipped final settlement")
        results[k] = dict(row, work=v["work"], previous=regular[k])
    invalid = negative(items)
    rejected = judge(godot,folder,invalid)
    require(all(r["error"] for r in rejected.values()), "False proof accepted")
    bad = {i["id"]:goal(i["position"],i["side"],True,1) for i in invalid[-4:]}
    bad["exhausted"] = dict(next(iter(jobs.values())),limit=0,depth=4)
    refused = propose(folder/"probe",bad)
    compare(refused,propose(folder/"sanitized",bad))
    compare(["unsupported"]*4+["limit"],[r["status"] for r in refused.values()])
    require(sum(v["references"] for v in results.values())>0, "No reuse tested")
    stamp(folder/"controls.json", receipt(header, verifier=known["version"], questions=sha(jobs),
          checked=results, rejections={k:v["error"] for k,v in rejected.items()}, limits=refused), True)
    print(len(results),"verified",len(invalid),"rejected",len(refused),"unanswered",flush=True)


def attempt(folder, header, job, label):
    code = sha([header, job])
    path = folder / (code + ".json")
    if not path.exists():
        row = propose(folder/"probe", {label:job})[label]
        save(path, dict(key=code, answer=row, signature=sha(row)))
    cached = read(path)
    answer = cached["answer"]
    compare([code, sha(answer)], [cached["key"], cached["signature"]])
    return answer


def verify(godot, folder, header, label, q, answer):
    code = sha([header, q, answer])
    path = folder / (code + "-checked.json")
    if not path.exists():
        checks = judge(godot,folder,[proposal(label,q,answer)])
        fact = confirmed(label,answer,checks[label])
        save(path, dict(version=code, result=fact, signature=sha(fact)))
    proof = read(path)
    compare([code,sha(proof["result"])],[proof["version"],proof["signature"]])
    return proof["result"]


def costs(result):
    return {k:v for k,v in result.items() if k!="tokens"}


def review(godot, finder, folder, header, labels, stage):
    jobs = tasks()
    for label in labels:
        job = jobs[label]
        a = attempt(folder, header, job, label)
        print(label, costs(a), flush=True)
        needs_split = a["status"] not in EXACT or a["commands"] > 900000
        trials, partition, checked = {}, {}, {}
        if needs_split:
            partition, children = counter.split(godot,finder,folder,job,job["limit"])
            # Try the earlier verified attack first on both boards. The
            # order can accelerate a win. Survival still needs every move.
            earlier = "h4f6" if label.startswith("60424-") else "f5c8"
            hint = {e["child"] for e in partition["edges"] if name(e["action"]) == earlier}
            for i,k in enumerate(sorted(children,key=lambda code:code not in hint),1):
                q = children[k]
                part = attempt(folder, header, q, k)
                trials[k] = costs(part)
                print(label,"proposal",i,len(children),k[:10],trials[k],flush=True)
                if part["status"]=="won":
                    break
        if stage == "scan":
            continue
        control = read(folder/"controls.json")
        for k,v in header.items(): compare(v,control[k])
        if not needs_split:
            checked[label] = verify(godot,folder,header,label,job,a)
            status = checked[label]["status"]
        else:
            wins = [k for k,v in trials.items() if v["status"]=="won"]
            required = wins or counter.needed(partition["edges"],trials)
            for i,k in enumerate(required,1):
                q = children[k]
                checked[k] = verify(godot,folder,header,k,q,attempt(folder,header,q,k))
                print(label,"verified",i,len(required),checked[k]["status"],flush=True)
            status = counter.outcome(partition["edges"],checked)
        report = receipt(header, controls=digest(folder/"controls.json"), job=sha(job), input=label,
                      proposal=costs(a), split=partition, candidates=trials, proofs=checked, status=status)
        stamp(folder/(label+".json"),report,True)
        print(label,status,"proofs",len(checked),flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=("controls","scan","review","reproduce"))
    cli.add_argument("--cases",nargs="+",choices=list(original()))
    for field in ("godot","finder","resist","out","root","book","build"):
        cli.add_argument("--"+field,type=Path,required=field in ("godot","finder","resist","out"))
    opt = cli.parse_args()
    for field, val in vars(opt).items():
        if isinstance(val,Path): setattr(opt,field,val.resolve())
    if opt.stage=="reproduce":
        if not all((opt.root,opt.book,opt.build)): cli.error("Rebuilding positions needs --root, --book and --build")
        reproduce(opt.godot,opt.root,opt.book,opt.build)
    else:
        version = setup(opt.godot,opt.out)
        if opt.stage=="controls":
            calibrate(opt.godot,opt.finder,opt.resist,opt.out,version)
        else:
            review(opt.godot,opt.finder,opt.out,version,opt.cases or list(original()),opt.stage)

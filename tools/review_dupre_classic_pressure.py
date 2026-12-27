"""Compare the complete Classic strategy search with one change to move ordering."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_native import compare
import dupre_classic_proof as base
from dupre_proofs import verified
from dupre_supplement import digest, read, require, save, sha
from time_dupre_advanced_regular import stamp

ORDER = base.ROOT / "pressure.inc"
PLAN = base.ROOT / "pressure.json"
CONTROL = base.ROOT / "controls.json"


def build(godot, out):
    old = read(CONTROL)
    versions = old["inputs"]
    exe = out / "versions.json"
    compare([versions["engine"], versions["source"], old["judge"], old["script"], old["boards"]],
            [sha(base.files(base.SRC)), digest(base.SOURCE), digest(base.REFEREE),
             digest(Path(base.__file__)), digest(base.BOARDS)])
    record = read(base.TESTED)
    compare([record["godot"], record["rules"]], [base.output(godot,"--version"),base.rules()])
    code = base.SOURCE.read_text()
    anchor = "            auto kill = std::find_if("
    compare(1, code.count(anchor))
    generated = code.replace(anchor, ORDER.read_text().rstrip()+"\n"+anchor)
    src = out / "pressure.cpp"
    if not exe.exists():
        out.mkdir(parents=True, exist_ok=True)
        src.write_text(generated)
        units = ["-I",base.SRC,*(base.SRC/n for n in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),src]
        binaries = {}
        for label, guard in (("probe",False),("sanitized",True)):
            _,binaries[label] = base.compile_driver(out,guard,sources=units,name=label)
        save(exe, dict(versions, compiled=digest(src), binaries=binaries))
    compare(generated,src.read_text())
    identities = read(exe)
    for k,v in versions.items(): compare(v,identities[k])
    compare(digest(src),identities["compiled"])
    for label in ("probe","sanitized"): compare(identities["binaries"][label]["binary"],digest(out/label))
    return dict(build=identities, method=digest(Path(__file__)), plan=digest(PLAN), order=digest(ORDER),
                controls=digest(CONTROL), release=digest(base.TESTED))


def calibrate(godot, out):
    cases = base.controls()
    earlier = read(CONTROL)
    compare(sha(cases), earlier["questions"])
    proposals = base.propose(out/"probe",cases)
    compare(proposals,base.propose(out/"sanitized",cases))
    items = [base.proposal(k,q,proposals[k]) for k,q in cases.items()]
    reviews = base.judge(godot,out,items)
    findings = {}
    for k,a in proposals.items():
        proof = base.confirmed(k,a,reviews[k])
        compare(earlier["checked"][k]["status"], proof["status"])
        findings[k] = dict(work=a["work"],proof=proof)
    return findings


def questions():
    rows = {}
    roots = base.tasks()
    plan = read(PLAN)["horizons"]
    compare(set(plan),set(roots))
    for k,horizons in plan.items():
        compare(roots[k]["depth"],max(horizons))
        for depth in horizons:
            key = k+"-"+str(depth)
            require(key not in rows and depth > 0,"Invalid deadline")
            rows[key] = dict(roots[k],depth=depth)
    return rows


def exact(results):
    cases = {}
    for k, depths in read(PLAN)["horizons"].items():
        scopes = {d:results[k+"-"+str(d)]["proof"]["status"] for d in depths}
        wins = [d for d,v in scopes.items() if v=="won"]
        defenses = [d for d,v in scopes.items() if v=="survives"]
        upper, lower = min(wins,default=None), max(defenses,default=None)
        if upper and lower: require(upper>lower, "Inconsistent proofs")
        cases[k] = dict(wins_by=upper, holds_through=lower,
                        earliest=upper if upper and lower==upper-1 else None)
    return cases


def review(godot,out):
    version = build(godot,out)
    checks = calibrate(godot,out)
    print("Compared",len(checks),"controls",flush=True)
    results = {}
    jobs = questions()
    # Verify the small winning proposals first. Leave even the larger
    # one-shorter defenses in the same review for an exact-distance claim.
    proposals = {}
    for label,q in jobs.items():
        a = base.attempt(out,version,q,label)
        compare(a,base.propose(out/"sanitized",{label:q})[label])
        require(a["status"] in base.EXACT,"Incomplete proposal "+label)
        proposals[label] = a
        print(label,base.costs(a),flush=True)
    for label in sorted(jobs,key=lambda k: proposals[k]["commands"]):
        q,a = jobs[label],proposals[label]
        proof = base.verify(godot,out,version,label,q,a)
        result = dict(input=sha(q),trial=base.costs(a),proof=proof)
        if proof["status"]=="won" and not proof["references"]:
            # These trees also fit the unmodified general verifier.
            with TemporaryDirectory(dir=out) as tmp:
                single = dict(a,status="candidate")
                other = verified(godot,Path(tmp)/"ordinary",{label:q},{label:single})[label]["summary"]
            compare([proof["actions"],proof["prompts"],proof["leaves"]],
                    [other["actions"],other["prompts"],other["leaves"]])
            result["plain"] = dict(actions=other["actions"],latest=other["latest"],leaves=other["leaves"])
        results[label] = result
        print("Verified",label,proof,flush=True)
    summary = exact(results)
    stamp(out/"pressure-checked.json",dict(version,calibration=checks,results=results,summary=summary),True)
    print(summary)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("godot","out"): cli.add_argument("--"+field, type=Path,required=True)
    opt = cli.parse_args()
    review(opt.godot.resolve(),opt.out.resolve())

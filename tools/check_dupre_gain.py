"""Compare wall time to outcomes that both players actually achieved in the original audit."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import geometric_mean, median

from check_dupre_native import compare
from dupre_native_coverage import notation
from dupre_supplement import digest, read, require, save, sha
from time_dupre_planning import ROOT as LAB, SEAL, PROTOCOL as M4

ROOT = LAB.parent/"gain"
POLICY = ROOT/"protocol.json"
AUDIT = Path("tools/dupre_audit_results.json")
FACTS = Path("tools/dupre_planning_baseline.json")
EXAM = Path("tools/dupre_planning_exam.json")
TRIALS = ("seven1","seven2","seven3")


def old(spec):
    audit = read(AUDIT)
    facts = read(FACTS)
    compare(spec["reference"],digest(AUDIT))
    for data in (facts,audit): compare(sha(read(EXAM)),data["build"]["manifest_sha256"])
    rows = audit["incumbent"]
    compare(set(spec["objectives"]) | set(spec["separate"]),set(rows))
    outcomes = {}
    for k,run in rows.items():
        # The historical referee recorded the complete commands and
        # replayed outcomes. Bind them to the timed choices, not status.
        attempts = [run[key] for key in TRIALS]
        moves = [r["chosen"] for r in facts["rows"] if r["case"]==k and r["run"] in TRIALS]
        compare(3,len(moves))
        for m,r in zip(moves,attempts):
            compare([notation(m),m["path"]],[r["move"].replace("-",""),r["path"]])
            compare(moves[0],m)
        actual = notation(moves[0])
        checked, = [s for s in facts["immediate_audit"][k] if s["move"]==attempts[0]["move"]]
        require(not checked["unsettled"] and not checked["loss"],k)
        solved = None
        if k in ("race","win44"):
            solved = checked["win"]
        if k=="cannon158":
            proof, = [p for p in facts["challenges"][k] if notation(p["roots"][0]["action"])==actual]
            solved = proof["status"]=="holds all setups"
            require(solved or proof["status"]=="refuted","Unknown result")
        if k=="quarterly100":
            proof, = [p for p in facts["challenges"][k] if notation(p["action"])==actual]
            solved = proof["survive_to_impact"]==1
        outcomes[k] = dict(move=actual,verified=solved,queen=bool(checked["floor"][1]) if k=="wraith42" else None,
                           seconds=[r["think_us"]/1e6 for r in attempts],
                           think_us=median(r["think_us"] for r in attempts),
                           outer_us=median(r["elapsed_us"] for r in attempts))
    return outcomes


def result(k,row):
    require(row["safe"] and row["on_time"] and not row["immediate_loss"],"Failed safety "+k)
    if k in ("race","win44"): return row["immediate_win"] and row["actor"]==row["winner"]
    if k=="quarterly100": return row["survival"]==1
    if k=="cannon158":
        return (row["sound"] and row["defense"]["unresolved"]==0 and row["adapted"]
                and row["follow"]["on_time"] and row["follow"]["move"] in row["defense"]["holding"])
    if k in ("wraith42","cannon34"): return None
    raise ValueError("Not an original audit board")


def new(folder,depth):
    cases = read(EXAM)["cases"]
    report,inputs = read(folder/"results.json"),read(folder/SEAL)
    compare(inputs.get("original_sha256",digest(folder/SEAL)),report["initial"])
    compare(digest(folder/"responses.json"),report["followups"])
    compare(digest(M4),inputs["protocol"][str(M4.resolve().relative_to(Path.cwd()))])
    outcomes = {}
    for c in cases:
        k = c["id"]
        compare(c["position_sha256"],inputs["positions"][k])
        attempts = [report["games"][str(depth)+"/trial"+str(i)][k] for i in range(3)]
        scores = [result(k,row) for row in attempts]
        compare([scores[0]]*3,scores)
        evidence = {}
        if k=="cannon34": evidence["shots"] = sum(r["forecast_ok"] for r in attempts)
        if k=="wraith42": evidence["queen"] = sum(r["queen_held"] for r in attempts)
        outcomes[k] = dict(moves=[r["move"] for r in attempts],depths=[r["depth"] for r in attempts],
            verified=scores[0],commit_us=median(r["commit_us"] for r in attempts),
            max_us=max(r["commit_us"] for r in attempts),think_us=median(r["think_us"] for r in attempts),**evidence)
    return outcomes


def metrics(before,after):
    compare(set(before),set(after))
    for k,row in before.items():
        require((row["verified"] is None)==(after[k]["verified"] is None),"Changed objective")
    own = [k for k in before if before[k]["verified"]]
    later = [k for k in before if after[k]["verified"]]
    common = [k for k in own if k in later]
    require(common,"No common successes")
    losses = [k for k in own if k not in later]
    ratios = {k:round(before[k]["think_us"]/after[k]["commit_us"],4) for k in common}
    duration = [sum(src[k][field] for k in common) for src,field in
                ((before,"think_us"),(after,"commit_us"))]
    return dict(eligible=len([k for k in before if before[k]["verified"] is not None]),
                solved=[len(own),len(later)],both=common,lost=losses,gained=[k for k in later if k not in own],
                ratios=ratios,geomean=round(geometric_mean(ratios.values()),4),total_us=duration,
                gain=round(duration[0]/duration[1],4),tenfold=not losses and duration[0]>=10*duration[1])


def report():
    original = old(read(POLICY))
    paths = [AUDIT,POLICY,FACTS,EXAM,M4,Path(__file__)]
    trials = {}
    for name,folder in (("first",LAB/"first"),("repeat",LAB)):
        paths.extend(folder/p for p in ("results.json",SEAL,"responses.json"))
        for cap in (4,7):
            rows = new(folder,cap)
            trials[name+"/"+str(cap)] = dict(rows=rows,scores=metrics(original,rows))
    return dict(sources={str(p.resolve().relative_to(Path.cwd())):digest(p) for p in paths},
                incumbent=original,trials=trials)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    data = report()
    if args.out: save(args.out,data)
    for k,r in data["trials"].items(): print(k,r["scores"])

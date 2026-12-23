"""Build and verify the separate depth experiment against Godot or its recorded digests."""
import argparse
from collections import Counter
import json
from pathlib import Path

from check_dupre_native import ROOT, compare, frozen
from dupre_native_depth import (BLOCKS, CANNON, DEPTH, ORACLE, PLAYER, PROOF, SNAPSHOTS, authored,
    build_extension, canonical, compile_checks, native_checks, panel, proof_inputs, stage, stops, trials)
from dupre_supplement import digest, read, require, runtime, save, sha
from run_dupre_challenger import stable
from run_dupre_native_search import FILES as PILOT_FILES, group

REPORT = DEPTH/"checks.json"
FILES = PILOT_FILES + [ROOT/"search.json", BLOCKS,
        DEPTH/"engine.patch", DEPTH/"positions.json",
        Path("tools/dupre_native_depth.py"),Path("tools/run_dupre_native_depth.py"),
        *[Path(script[6:]) for script in (CANNON,ORACLE,PLAYER,PROOF,SNAPSHOTS)]]


def protocol(data):
    locked = read(ROOT/"search.json")["protocol"]
    compare(locked["sources"],{str(p):digest(p) for p in PILOT_FILES},"pilot")
    require(runtime()==locked["runtime"],"Changed authoritative game")
    return dict(runtime=locked["runtime"],sources={str(p):digest(p) for p in FILES},
                positions=sha(panel(data)),trials=sha(trials(data)),proofs=sha(proof_inputs(data)))


def control_digest(tasks, rows, results):
    compare([t["id"] for t in tasks],[r["id"] for r in rows])
    expected = {r["id"]:stable(r["search"]) for r in rows}
    for k,r in expected.items():
        compare(r,canonical(results[k]),k)
    return sha(expected)


def prove(data,proofs,cannon):
    cases = {}
    for t,r in zip(proof_inputs(data),proofs):
        name = t["id"]
        require(name==r["id"] and r["rows"],"Missing proof "+name)
        sets = {}
        for i,horizon in enumerate(t["horizons"]):
            sets[str(horizon)] = [row["move"]+("="+row["action"]["promotion"] if "promotion" in row["action"] else "")
                                  for row in r["rows"] if row["proofs"][i]]
        cases[name] = dict(objective="win" if t["win"] else "survive",moves=sets,
                           roots=len(r["rows"]),work=r["work"],prompts=r["prompts"])
    require(len(proofs)==len(cases)==len(panel(data)),"Incomplete proof set")
    for color in ("white","black"):
        white = color=="white"
        net = cases["net_1_"+color]["moves"]
        require(len(net["4"])==3 and not net["6"],"Changed knight trap")
        require(len(cases["net_2_"+color]["moves"]["6"])==9,"Changed HP control")
        require(cases["knight_"+color]["moves"]=={"1":[],"2":["b7b8=knight" if white else "b2b1=knight"]},
                "Changed retained win")
        require(cases["block_2_"+color]["moves"]=={"3":[],"5":["a1b2" if white else "a8b7"]},
                "Changed five-ply win")
        escape = cases["blast_"+color]["moves"]
        require(len(escape["4"])==3 and len(escape["2"])==4,"Changed delayed escape")
    require(cases["cannon158"]["moves"]["4"]==["d3a6"],"Changed Cannon defense")
    defenses = cannon["defenses"]
    require(cannon["id"]=="cannon158" and len({d["defense"] for d in defenses})==len(defenses)==48
            and all(d.get("setup") for d in defenses),"Unproven Cannon refutation")
    counts = dict(Counter(d["setup"] for d in defenses))
    hits = sum(len(d["hits"]) for d in defenses)
    require(hits==454 and counts=={"a6a8":46,"d6d7":1,"d6e7":1},"Changed sixth action")
    return dict(cases=cases,proof_digest=sha(proofs),cannon=dict(work=cannon["work"],defenses=len(defenses),
                setups=counts,final_defenses=hits,proof_digest=sha(cannon)))


def verify_oracles(data,results,observe):
    # Each invocation receives a public board and search limits, never
    # a decision, search tree or label suggesting the preferred move.
    positions = observe(SNAPSHOTS,authored())
    compare(read(DEPTH/"positions.json"),{r["id"]:r["position"] for r in positions})
    tasks = trials(data)+stops(data,results)
    controls = control_digest(tasks,observe(ORACLE,tasks),results)
    proofs = observe(PROOF,proof_inputs(data))
    cannon = observe(CANNON,[dict(id="cannon158",position=panel(data)["cannon158"])])[0]
    evidence = prove(data,proofs,cannon)
    evidence.update(oracle=controls,inputs=sha(tasks),raw_work=sum(r["resolutions"] for r in results.values()),
                    tables=sum(len(r["tables"]) for r in results.values()),
                    root_rows=sum(len(t) for r in results.values() for t in r["tables"]))
    return evidence


def regenerate(godot,folder,data,results):
    def observe(script,tasks):
        label = Path(script).stem
        rows = []
        for t in tasks:
            print(label,t["id"],flush=True)
            rows.extend(group(godot,folder/(label+"."+t["id"]),[t],script))
        return rows
    return verify_oracles(data,results,observe)


def build(godot,folder,refresh):
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use a temporary build")
    folder.mkdir(parents=True)
    data = frozen()
    locked = protocol(data)
    save(folder/"protocol.json",locked)
    src = stage(folder)
    builds = {}
    exe,builds["release"] = compile_checks(folder,src)
    results,summary = native_checks(exe,data)
    print("Native checks",summary,flush=True)
    sanitized,builds["sanitized"] = compile_checks(folder,src,True)
    compare(summary,native_checks(sanitized,data)[1],"sanitized")
    if refresh:
        evidence = regenerate(godot,folder,data,results)
    else:
        archived = read(REPORT)
        compare(archived["protocol"],locked,"changed experiment")
        compare(archived["checks"],summary,"changed search")
        evidence = archived["evidence"]
        require(evidence["oracle"]==sha({k:canonical(v) for k,v in results.items()}),"Oracle mismatch")
    builds["extension"] = build_extension(godot,folder)
    compare(locked,protocol(data),"changed during build")
    report = dict(protocol=locked,builds=builds,checks=summary,evidence=evidence)
    (folder/"checks.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Verified",evidence["root_rows"],"root rows and",len(evidence["cases"]),"boards")


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--refresh",action="store_true",help="regenerate all slow Godot proof and search references")
    args = ap.parse_args()
    build(args.godot,args.out.resolve(),args.refresh)

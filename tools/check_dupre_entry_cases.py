"""Compare every option in a four-piece position at one and two plies with the actual game."""
import argparse
from collections import Counter
from pathlib import Path

import dupre_entry as entry
from build_dupre_entry import ROOT, layout
from check_dupre_native import compare
from dupre_grants import name, primary
from dupre_native_coverage import request
from dupre_native_depth import compare_bounds, run_search
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers
from solve_dupre_endings import table, verified

ARCHIVE = ROOT/"entry-rules.json"


def best(candidates,ply):
    # Resolve each promotion in the order actually offered by the game.
    choices = {}
    for r in candidates:
        key = primary(r["action"])
        if key not in choices or r["scores"][ply-1]>choices[key]["scores"][ply-1]:
            choices[key] = r
    return choices


def reference(godot,out,source,boards):
    cells = table(source/"classic.bin")
    header = dict(positions=sha(boards),rules=digest(entry.ORACLE),
                  driver=digest(Path(entry.__file__)),values=digest(source/"classic.bin"))
    saved = out/"reference.json"
    if not saved.exists():
        answers,info = entry.reference(godot,out,cells,boards)
        save(saved,dict(header=header,info=info,answers=answers))
    record = read(saved)
    compare(header,record["header"])
    compare(record["info"]["answers"],sha(record["answers"]))
    return record


def inspect(k,choices,ordered,wide):
    compare(ordered["depth"],wide["depth"])
    compare(["completed","completed"],[ordered["status"],wide["status"]])
    require(wide["depth"]==2 or wide["verification"]=="won","No reply analysis")
    ties = compare_bounds(ordered,wide)
    checks = 0
    for i,it in enumerate(wide["iterations"]):
        roots = best(choices,i+1)
        rows = wide["tables"][i]
        require(Counter([primary(v["action"]) for v in rows])==Counter(roots.keys()),"Changed legal actions "+k)
        for row in rows:
            expected = roots[primary(row["action"])]
            compare(["exact",expected["action"],expected["scores"][i]],
                    [row["bound"],row["action"],integers(row["value"])],k+"/"+name(row["action"]))
            checks += 1
        winner = max(rows,key=lambda v:v["value"])
        compare([winner["action"],winner["value"]],[it["line"][0],it["score"]])
        if i==0 and not roots[primary(winner["action"])].get("terminal"):
            leader = roots[primary(winner["action"])]
            expected = None
            if "distance" in leader:
                # This wire field is from the side at the endpoint.
                # The separately checked root value includes the capture.
                d = leader["distance"]
                expected = 1-d if d>0 else -1-d if d<0 else 0
            compare(expected,it.get("ending_distance"),k)
    return ties,checks


def check(godot,book,source,trial,entry_build,out):
    solution = verified(book,source)
    version = layout(book,trial,entry_build)
    out.mkdir(exist_ok=True)
    boards = entry.cases()
    source_data = reference(godot,out,source,boards)
    tasks = [request(k,p,2) for k,p in boards.items()]
    engines = [entry_build/d/"checks" for d in ("engine","guard")]
    checks = Counter()
    signatures = []
    positions = {}
    for start in range(0,len(tasks),16):
        part = tasks[start:start+16]
        qs = part+[dict(q,exact=True) for q in part]
        results = [run_search(exe,qs) for exe in engines]
        compare(*results)
        signatures.append(sha(results[0]))
        for q,x,y in zip(part,results[0],results[0][len(part):]):
            k = q["id"]
            choices = source_data["answers"][k]
            ties,seen = inspect(k,choices,x,y)
            checks["ties"] += ties
            checks["verified"] += seen
            checks["short"] += int(x["depth"]==1)
            checks["entries"] += x.get("ending_probes",0)
            entries = {name(v["action"]):v["distance"] for v in choices if "distance" in v}
            positions[k] = dict(first=entries,chosen=name(x["line"][0]),values=[int(r["score"]) for r in x["iterations"]])
        print("Matched",start+len(part),flush=True)
    require(checks["entries"] and checks["short"] and checks["ties"],"Insufficient coverage")
    data = dict(version=version,solution=sha(solution),queries=sha(tasks),driver=digest(Path(__file__)),
                header=source_data["header"],reference=source_data["info"],results=sha(signatures),
                tested=checks,positions=positions)
    save(out/ARCHIVE.name,data)
    print(source_data["info"]["counts"],dict(checks))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","trial","entry_build","out")
    for k in keys: cli.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

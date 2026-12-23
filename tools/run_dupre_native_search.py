"""Compare the offline native player with the filtered search, including interrupted iterations."""
import argparse
import os
from collections import Counter
import json
from pathlib import Path

from check_dupre_native import ROOT, LOCK, REFERENCE, compare, frozen, legal_panel
from dupre_native_controls import targeted, synthetic, position, unit
from dupre_native_extension import CORE, extension
from dupre_supplement import digest, invoke, read, require, runtime, save, sha
from run_dupre_challenger import stable
from run_dupre_native_generator import compile_driver, ORACLE as GENERATOR
from run_dupre_native_settlement import panels, samples, validate_reference, native, ORACLE as SETTLEMENT

JUDGMENT = "res://tools/dupre_native/judgment_oracle.gd"
SEARCH = "res://tools/dupre_native/search_oracle.gd"


def queries(data):
    rows = []
    for r in data["rules"]:
        name, position = r["id"], r["initial"]["position"]
        def add(suffix, pos, work=-1, depth=3):
            rows.append(dict(id=name+suffix, position=pos, depth=depth, work=work, ms=-1))
        add("", position)
        if name.startswith("knight_"):
            after = r["lines"]["forecast"][1]["state"]["position"]
            add(".follow", after)
            add(".verify", after, len(r["lines"]["forecast"][1]["state"]["legal"]))
            for work in (0,1,2,4,6,8,14,30):
                add(f".{work}",position,work)
        if name == "net_1_white":
            for depth in (1,2):
                add(f".depth{depth}", position, depth=depth)
            for work in (0,1,8,9,10,15,27,47,48,49,80,100,150,200,250,300,318,319):
                add(f".{work}",position,work)
        if name == "cannon158":
            for work in (14,35,64,106,300,840):
                add(f".{work}",position,work)
    return rows


SOURCES = CORE + [ROOT/"search_checks.cpp"]


def compare_queries(exe, tasks, expected, out):
    payload = [{k:r[k] for k in ("position","work","depth","ms")} for r in tasks]
    observed = stable(native(exe,"search",payload))
    save(out/"raw.json",observed)
    for task, ref, actual in zip(tasks,expected,observed):
        compare(stable(ref["search"]),actual,task["id"])
    return observed


PLAYER = "res://tools/dupre_native/player.gd"
HANDOFF = "res://tools/dupre_native/handoff.gd"
FILES = SOURCES + [ROOT/p for p in ("board.hpp","codec.hpp","resolve.hpp","judgment.hpp",
         "search.hpp","search_json.hpp","search_wire.hpp","bridge.cpp","rules.gd","scope.json",
         "generator_settlement.json","settlement.json")] + [
         Path(p[6:]) for p in (JUDGMENT,SEARCH,GENERATOR,SETTLEMENT,PLAYER,HANDOFF)] + [
         Path("tools")/p for p in ("dupre_native_extension.py","run_dupre_native_search.py",
         "run_dupre_native_generator.py","run_dupre_native_settlement.py","check_dupre_native.py",
         "dupre_native_controls.py","dupre_supplement.py","dupre_supplement.gd","dupre_challenger.gd",
         "dupre_pair_probe.gd","dupre_win_probe.gd","dupre_combined_probe.gd","dupre_promotion_probe.gd",
         "dupre_danger_probe.gd","dupre_danger_window.gd","dupre_depth_ladder.gd","dupre_terminal_leaf.gd")
         ] + [LOCK,REFERENCE]


def group(godot, folder, rows, script, mode="grade"):
    folder.mkdir()
    return invoke(godot,folder,mode,rows,script=script)


def judgment_inputs(godot, out, data):
    states = legal_panel(data["rules"])[0]
    generated = group(godot,out/"generated",targeted()+synthetic(),GENERATOR)
    controls = [r["state"] for r in generated]
    prior = read(ROOT/"generator_settlement.json")["checks"]
    for key, cohort in (("targeted",controls[:len(targeted())]),("synthetic",controls[len(targeted()):])):
        require(sha(cohort)==prior[key]["inputs"],"Changed "+key)
    interior = group(godot,out/"interior",panels(data)["interior"],SETTLEMENT)
    validate_reference(interior,data)
    sampled = samples(interior)
    inputs = [dict(state=s["state"],commands=[v["command"] for v in s["steps"]]) for s in sampled]
    require(sha(inputs)==read(ROOT/"settlement.json")["checks"]["interior"]["inputs"],"Changed samples")
    states += controls + [s["state"] for s in sampled]
    return [dict(id=str(i),state=s) for i,s in enumerate(states)]


def judgment_counts(rows):
    return dict(positions=len(rows),scores=sum(len(r["scores"]) for r in rows),
                ordered=sum(len(r["ranked"]) for r in rows),squares=sum(len(r["attacks"])*64 for r in rows),
                hits=sum(sum(map(len,r["attacks"])) for r in rows),
                threats=sum(r["screen"] for r in rows),candidates=sum(len(r["candidates"]) for r in rows),
                policies=sum(r["policy"] is not None for r in rows),raise_values=sum(len(r["values"]) for r in rows),
                outputs=sha(rows))


def guards(exe, data):
    positions = [r["initial"]["position"] for r in data["rules"]]
    compare([True]*len(positions),native(exe,"cancel",positions))
    # The opponent can promote by taking a knight and queuing Raise Dead.
    # One completed iteration must not hide an unsupported second iteration.
    nested = position("white",[unit("necromancer_king","white",7,7,current_cooldown=3),
                      unit("classic_king","black",0,4),unit("knight","white",7,3),unit("pawn","black",6,2)])
    request = dict(depth=3,ms=-1,work=-1,position=positions[0])
    one = dict(request,depth=1,position=nested)
    bad = [dict(one,depth=2),dict(request,depth=4),dict(request,depth=1.5),dict(request,work=-2),
           dict(request,ms=True),dict(request,answer=[]),dict(request,position=dict(positions[0],tile_effects=[{}]))]
    first,*rejected = native(exe,"search",[one]+bad)
    require(first["depth"]==1 and first["status"]=="completed","Invalid nested control")
    compare([dict(status="unsupported")]*len(bad),rejected)
    expired = native(exe,"search",[dict(request,position=p,ms=0) for p in positions])
    for r in expired:
        require(r["stop"]=="clock" and r["depth"]==0 and not r["iterations"] and r["value"] is None and
                r["resolutions"]==0 and len(r["line"])==1,"Published incomplete score")
    return dict(cancelled=len(positions),clock=len(expired),rejected=len(bad))


def play_tasks(data):
    return [dict(id=r["id"],position=r["initial"]["position"],native=True,depth=3,work=-1,ms=-1,
                 staged=False,arm="danger",context=dict(seed=90210)) for r in data["rules"]]


def decision(row):
    return stable({k:row[k] for k in ("played","search")})


def cpu_checks(godot, out, data):
    tasks = play_tasks(data)
    rows = group(godot,out/"cpu",tasks,PLAYER,"play")
    actual = {}
    retained = {}
    for row, task in zip(rows,tasks):
        name = row["id"]
        if name in data["search"]:
            compare(task["position"],row["public"],name+".snapshot")
            actual[name] = decision(row)
        else:
            first, follow = row["search"],row["follow"]["search"]
            require(first["depth"]==3 and first["value"]==999998 and first["execution_matches"] and
                    first["line"][0]["choices"][0]["option"]=="knight" and follow["verification"]=="won" and
                    follow["execution_matches"] and follow["depth"]==1 and follow["value"]==999999 and
                    follow["line"]==first["line"][1:], "Failed retained turn "+name)
            retained[name] = sha([decision(row),decision(row["follow"])])
    save(out/"candidate.json",actual)
    compare(data["search"],actual)
    negative = [dict(t,id=t["id"]+"."+fault,fault=fault,promotion=t["id"].startswith("knight"))
                for t in tasks if t["id"] in ("net_1_white","knight_white","knight_black")
                for fault in ("cancel","route","stale","revalidate")]
    blocked = group(godot,out/"blocked",negative,HANDOFF,"play")
    require(all(r["blocked"] for r in blocked),"Unsafe handoff")
    limited = [dict(tasks[2],id="limited."+str(i),work=work,ms=ms)
               for i,(work,ms) in enumerate(((0,-1),(9,-1),(48,-1),(200,-1),(-1,0)))]
    limited_rows = group(godot,out/"limited",limited,PLAYER,"play")
    compare(["unverified_fallback","last_completed","last_completed","partial_comparison","unverified_fallback"],
            [r["search"]["status"] for r in limited_rows])
    require(limited_rows[-1]["search"]["stop"]=="clock" and all(r["search"]["execution_matches"]
            for r in limited_rows),"Interrupted move failed")
    return dict(outputs=sha(actual),retained=retained,blocked=len(blocked),interrupted=len(limited))


def run(godot,out):
    require(Path.cwd() not in out.parents and out != Path.cwd(),"Use a temporary directory")
    out.mkdir(exist_ok=True,parents=True)
    require(not any(out.iterdir()),"Use a fresh directory")
    data = frozen()
    tasks = queries(data)
    protocol = dict(sources={str(p):digest(p) for p in FILES},runtime=runtime(),requests=sha(tasks))
    save(out/"protocol.json",protocol)
    inputs = judgment_inputs(godot,out,data)
    expected = group(godot,out/"judgment",inputs,JUDGMENT)
    observed = group(godot,out/"observed",tasks,SEARCH)
    require(sha(expected)=="ca4ec7757017652ddad3d8c1d4d93585c13192602bcd087e6c3fbf4bc4ccf2c6" and
            sha(stable(observed))=="f2dcfff2d121bdc179d60f7099534787786cffd1ddb64a8ad27a487edd0b3e9f",
            "Changed Godot reference")
    checks = dict(judgment=dict(inputs=sha(inputs),**judgment_counts(expected)))
    builds = {}
    for sanitize in (False,True):
        label = "sanitized" if sanitize else "release"
        exe, builds[label] = compile_driver(out,sanitize,sources=SOURCES,name=label)
        compare(expected,native(exe,"judgment",inputs),label+".judgment")
        results = compare_queries(exe,tasks,observed,out)
        safety = guards(exe,data)
        compare(checks.setdefault("guards",safety),safety)
        print(label,len(results),"matched",safety,flush=True)
    checks["search"] = dict(outputs=sha(results),queries=len(results),oracle=sha(stable(observed)),
        tables=sum(len(r["tables"]) for r in results),rows=sum(len(t) for r in results for t in r["tables"]),
        status=dict(Counter(r["status"] for r in results)),work=sum(r["resolutions"] for r in results))
    config,builds["extension"] = extension(godot,out/"ext")
    os.environ["DUPRE_SEARCH_EXTENSION"] = str(config)
    checks["cpu"] = cpu_checks(godot,out,data)
    compare(protocol["sources"],{str(p):digest(p) for p in FILES})
    require(protocol["runtime"]==runtime(),"Changed runtime")
    report = dict(protocol=protocol,builds=builds,checks=checks)
    (out/"search.json").write_text(json.dumps(report,indent=2)+"\n")
    print(checks)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--godot",required=True)
    args = parser.parse_args()
    run(args.godot,args.out.resolve())

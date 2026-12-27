"""Play each of the five leading shots and the offered d2 line through impact."""
from pathlib import Path
import argparse

from check_dupre_native import compare
from dupre_engine_advance import advance
from dupre_native_coverage import notation
from dupre_supplement import digest, read, require, save, sha
from review_dupre_offense import ARCHIVE as PRESSURE, ROOT, compact, probes, settle, source, transcript
from run_dupre_wraith_targets import integers

ARCHIVE = ROOT/"impact.json"


def observed(row,target):
    hit = False
    damage = []
    for e in row["events"]:
        if e["kind"]=="arc_mortar_impact":
            require(not hit,"Ambiguous concurrent shot")
            hit = e["data"]["entity_id"]==target
        if hit and e["kind"]=="piece_damaged": damage.append(e["data"])
    if hit:
        require(all(e["id"]!=target for e in row["position"]["autonomous_entities"]),"Stale mortar")
        return damage


def resume(trial):
    evidence = read(trial/PRESSURE.name)
    compare(source(),evidence["sources"])
    def table(label):
        return {r["id"]:r for r in integers(read(trial/label/"grade.out"))}
    states = table("responses")
    states.update(table("exit"))
    candidates = {k:evidence["cases"][k] for k in evidence["scores"][-1]["shots"]}
    candidates["offered"] = evidence["offered"]
    boards,targets = {},{}
    for k,case in candidates.items():
        before = states[k]["position"]
        compare(case["result"]["after"],sha(before))
        shot, = [v for v in before["autonomous_entities"] if v["type"]=="arc_mortar"]
        compare("black",shot["owner_color"])
        boards[k] = before
        targets[k] = shot
    return boards,targets


def follow(godot,engine,trial,out):
    from build_dupre_engine import checked
    from dupre_lab_package import version
    compare(version()["source"],checked(engine)["source"])
    boards,targets = resume(trial)
    out.mkdir()
    cases = {k:dict(target=t,steps=[]) for k,t in targets.items()}
    for i in range(6):
        if not boards: break
        decisions = probes(engine,boards,7)
        future = settle(godot,out/("forecast"+str(i)),boards,decisions)
        selected = {k:r["line"][0] for k,r in decisions.items()}
        result = advance(godot,out/("action"+str(i)),{k:(p,[selected[k]]) for k,p in boards.items()})
        remaining = {}
        for k,p in boards.items():
            row = result[k]
            after = row["position"]
            case = cases[k]
            case["steps"].append(dict(forecast=compact(decisions[k]),replay=sha(future[k]),
                                       action=transcript(p,row,selected[k])))
            hit = observed(row,targets[k]["id"])
            if hit is None:
                require(not after["battle"]["over"] and targets[k] in after["autonomous_entities"],"Unresolved shot")
                remaining[k] = after
            else:
                units = {u["id"]:u for u in p["pieces"]+after["pieces"]}
                case["impact"] = [dict(e,unit=units[e["piece_id"]]["type"],side=units[e["piece_id"]]["color"]) for e in hit]
                case["events"] = row["events"]
                case["winner"] = row["result"]
                print(k,case["impact"],flush=True)
        boards = remaining
    require(not boards,"Outstanding damage")
    record = dict(pressure=digest(trial/PRESSURE.name),source=digest(Path(__file__)),cases=cases)
    save(out/ARCHIVE.name,record)
    return record


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","trial","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    follow(args.godot.resolve(),args.engine.resolve(),args.trial.resolve(),args.out.resolve())

"""Follow the newly discovered corner attack and try evacuating its targets."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from dupre_engine_advance import advance
from dupre_lab_package import version
from dupre_native_coverage import notation
from dupre_offense_impact import observed
from dupre_supplement import digest, read, require, save, sha
from review_dupre_offense import ARCHIVE as PRESSURE, ROOT, compact, probes, settle, source, transcript
from run_dupre_wraith_targets import integers

PROTOCOL = ROOT/"corner.json"
ARCHIVE = ROOT/"corner-results.json"
EXIT = {0:"h2h4",2:"h1h3",4:"g1f3"}


def material(p):
    balance = {}
    for piece in p["pieces"]:
        tag = piece["color"]
        units = balance.setdefault(tag,dict(hp=0,units={},material=0))
        kind = piece["type"]
        if kind.endswith("_king"): units["hp"] = piece["current_hp"]
        else:
            units["units"][kind] = units["units"].get(kind,0)+1
            units["material"] += dict(rook=5,knight=3,bishop=3,queen=9).get(kind,1)
    return balance


def source_boards(trial):
    evidence = read(trial/PRESSURE.name)
    compare(source(),evidence["sources"])
    table = {r["id"]:r for r in integers(read(trial/"responses"/"grade.out"))}
    started = {}
    for key,case,move in (("queen","d8d6","d6f6"),("corner","e8e7","@e7g2")):
        start = table[case]["position"]
        actual = evidence["cases"][case]["result"]
        compare([move,sha(start)],[actual["action"],actual["after"]])
        started[key] = start
    compare(["white"]*2,[p["current_turn"] for p in started.values()])
    return started


def study(godot,engine,trial,out):
    compare(version()["source"],checked(engine)["source"])
    boards = source_boards(trial)
    aim, = boards["corner"]["autonomous_entities"]
    compare([[6,6],"arc_mortar"],[aim["coordinate"],aim["type"]])
    out.mkdir()
    boards["evacuate"] = boards["corner"]
    cases = {k:dict(before=material(p),start=sha(p),turns=[]) for k,p in boards.items()}
    for ply in range(6):
        selected = {}
        if ply in EXIT and "evacuate" in boards:
            # The shots start with a recorded legal list only on later plies.
            if ply==0:
                data = integers(read(trial/"responses/grade.json"))
                req, = [r for r in data if r["id"]=="e8e7"]
                replay = advance(godot,out/"legal",dict(evacuate=(req["position"],req["moves"])),legal=True)
                compare(boards["evacuate"],replay["evacuate"]["position"])
            answers = [a for a in replay["evacuate"]["legal"] if notation(a)==EXIT[ply]]
            if len(answers)==1: selected["evacuate"] = answers[0]
            else: cases["evacuate"]["unavailable"] = EXIT[ply]
        unrestricted = {k:p for k,p in boards.items() if k not in selected}
        decisions = probes(engine,unrestricted,7)
        future = settle(godot,out/("forecast"+str(ply)),unrestricted,decisions)
        for k,r in decisions.items():
            if ply==5:
                cases[k]["after"] = material(boards[k])
                cases[k]["assessment"] = compact(r)
                cases[k]["verification"] = r["verification"]
                cases[k]["final"] = sha(boards[k])
                continue
            selected[k] = r["line"][0]
        if ply==5: break
        replay = advance(godot,out/("line"+str(ply)),{k:(boards[k],[m]) for k,m in selected.items()},legal=True)
        remaining = {}
        for k,row in replay.items():
            p = boards[k]
            result = row["position"]
            summary = transcript(p,row,selected[k])
            if k in decisions:
                summary.update(search=compact(decisions[k]),witness=sha(future[k]))
            else:
                compare(["white",EXIT[ply]],[p["current_turn"],summary["action"]])
                summary["offered"] = True
            case = cases[k]
            case["turns"].append(summary)
            hit = observed(row,aim["id"]) if k!="queen" else None
            if hit is not None:
                ids = {u["id"]:u for u in p["pieces"]+result["pieces"]}
                case["impact"] = [dict(e,type=ids[e["piece_id"]]["type"],color=ids[e["piece_id"]]["color"]) for e in hit]
            if row["result"]: case.update(winner=row["result"],after=material(result))
            else: remaining[k] = result
        boards = remaining
        if not boards: break
    for key in ("corner","evacuate"):
        require("winner" in cases[key] or "impact" in cases[key],"Did not see the mortar land")
    result = dict(protocol=digest(PROTOCOL),pressure=digest(trial/PRESSURE.name),script=digest(Path(__file__)),
                  observed=digest(Path("tools/dupre_offense_impact.py")),cases=cases)
    save(out/ARCHIVE.name,result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","trial","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    study(args.godot.resolve(),args.engine.resolve(),args.trial.resolve(),args.out.resolve())

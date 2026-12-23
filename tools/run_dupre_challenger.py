"""Public-snapshot challenger. Run from the project root. Uses only packed fixtures."""
import argparse
import platform
import subprocess
from copy import deepcopy
from pathlib import Path

from dupre_supplement import (LOCK, SCENE, digest, invoke, load_inputs, read, require, runtime,
                              save, sha, validate)
from run_dupre_planning_exam import freeze

BRAIN = "res://tools/dupre_challenger.gd"
TRIALS = [("fixed1", -1, 256), ("fixed2", -1, 256)] + [
    (f"seven{i}", 7000, -1) for i in range(1, 4)]
TOOLS = [BRAIN[6:], SCENE[6:], "tools/dupre_depth_ladder.gd", "tools/dupre_supplement.py",
         "tools/run_dupre_challenger.py", "tools/dupre_last_defense_audit.gd",
         "tools/dupre_previous_defense_audit.gd", "tools/run_dupre_planning_exam.py",
         "tools/dupre_planning_race_control.json", "tools/dupre_m4_protocol.json"]


def build(godot):
    return dict(runtime=runtime(), head=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                godot=subprocess.check_output([godot,"--version"],text=True).strip(),
                host=platform.platform(), machine=platform.machine(), lock=digest(LOCK),
                tools={name:digest(Path(name)) for name in TOOLS})


def prepare(godot, out):
    manifest, inputs = load_inputs(check_local=False)
    playable = validate(godot, out, manifest, inputs)
    for p, c in zip(playable, manifest["cases"]):
        p["depth"] = 3 if c["category"] in ("knight", "queen", "grant", "escape") else 5
    original = out / "original"
    original.mkdir()
    _, fixtures = freeze(original, godot, archive_dir=None)
    corrected = deepcopy(fixtures["race"])
    edit = read("tools/dupre_planning_race_control.json")
    for unit in corrected["position"]["pieces"]:
        unit.update(coordinate=edit["coordinates_by_id"][unit["id"]], has_moved=True)
    require(sha(corrected["position"]) == read("tools/dupre_depth_m3_results.json")["position_sha256"]["promotion"],
            "Changed corrected race")
    fixtures["promotion"] = corrected
    spec = read("tools/dupre_m4_protocol.json")
    for name in spec["panel"]:
        f = fixtures[name]
        save(original / (name+".json"), f)
        playable.append(dict(id=name, position=f["position"], context=f["review_context"], depth=spec["cap"]))
    require(len(playable) == len({p["id"] for p in playable}) == 27, "Incomplete panel")
    return playable


def stable(row):
    if isinstance(row, list):
        return [stable(r) for r in row]
    if isinstance(row, dict):
        return {k:stable(v) for k,v in row.items() if not k.endswith("_us")}
    return row


def play(godot, folder, requests):
    folder.mkdir()
    rows = invoke(godot, folder, "play", requests, script=BRAIN)
    for r,p in zip(rows, requests):
        s = r["search"]
        require(s["stop"] in ("","clock","work") and s["depth"] == len(s["iterations"]), r["id"])
        require(s["depth"] == p["depth"] or s["stop"], "Unreported interruption")
        require(p["work"] == -1 or s["resolutions"] <= p["work"], "Work cap")
        for i, it in enumerate(s["iterations"], 1):
            require(it["depth"] == i and len(it["line"]) <= i and
                    (len(it["line"]) == i or it["line"][-1]["winner"]), "Invalid PV")
            require(p["ms"] == -1 or it["ready_us"] <= p["ms"] * 1000, "Late iteration")
        if s["status"] in ("completed", "last_completed"):
            require(s["line"] == s["iterations"][-1]["line"] and
                    s["value"] == s["iterations"][-1]["score"], "Incomplete answer")
        else:
            require(s["value"] is None, "Fallback has a score")
    save(folder/"commit.json", dict(inputs=sha(requests), outputs=sha(rows), stable=sha(stable(rows))))
    return rows


def requests(panel, ms, work, staged):
    return [dict(p, ms=ms, work=work, staged=staged) for p in panel]


def committed(godot, out):
    spec = read(out/"protocol.json")
    panel = read(out/"panel.json")
    require(spec["build"] == build(godot) and spec["panel"] == sha(panel), "Changed build or fixtures")
    require(spec["trials"] == [list(t) for t in TRIALS], "Changed trial limits")
    runs = {}
    for label, ms, work in TRIALS:
        folder = out/label
        rows = read(folder/"play.out")
        require(read(folder/"commit.json") == dict(inputs=sha(requests(panel,ms,work,spec["staged"])),
                    outputs=sha(rows), stable=sha(stable(rows))), "Changed " + label)
        runs[label] = rows
    require(stable(runs["fixed1"]) == stable(runs["fixed2"]), "Fixed work divergence")
    return spec, panel, runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), "Use a fresh output directory")
    panel = prepare(args.godot, out)
    save(out/"panel.json", panel)
    spec = dict(build=build(args.godot), panel=sha(panel), staged=False, trials=TRIALS)
    save(out/"protocol.json", spec)
    for label, ms, work in TRIALS:
        rows = play(args.godot, out/label, requests(panel, ms, work, spec["staged"]))
        if label == "fixed2":
            require(stable(rows) == stable(read(out/"fixed1/play.out")), "Fixed work divergence")
        require(build(args.godot) == spec["build"], "Build drift")
        print(label, len(rows), "decisions locked", flush=True)


if __name__ == "__main__":
    main()

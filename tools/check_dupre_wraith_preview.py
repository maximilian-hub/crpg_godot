"""Repeat the signed headless release checks after the Wraith rules fixes, in a fresh copy."""
import argparse
import os
from pathlib import Path
import shutil

from dupre_handoff import chains
from dupre_supplement import sha
from dupre_wraith import ROOT, inventory
from refresh_dupre_wraith import (ARCHIVE, CACHE, LEGACY, PREVIOUS, RELEASE, UPDATED, compare,
                                  digest, read, refresh, require, rules, save)
from run_dupre_slime_desktop import ARCHIVE as DESKTOP, STEPS
from run_dupre_slime_release import check_controls, copy_project, loader, play, rollback, trial_rows

REPORT = ROOT/"preview.json"


def cases(coverage):
    packed = inventory(coverage)
    boards = {k: packed[k]["position"] for k in ("slime27", "grant27", "mortar119", "wraith42")}
    boards.update({r["id"]: r["position"] for r in chains() if r["id"] in STEPS | {"mixed_first.white"}})
    compare(read(DESKTOP)["inputs"], sha(boards))
    boards.update({k: packed[k]["position"] for k in ("knight_white", "knight_black", "grant_white")})
    return boards


def verify(game, faults, transitions):
    prior = read(ARCHIVE)
    compare(prior["checks"], faults)
    compare(prior["transitions"], transitions)
    compare(False, game["rendered"])
    check_controls(game["controls"])
    current = rules()
    expected = prior["headless"]["trial"]
    for r in expected:
        if "decision" in r: r["decision"]["rules"] = current
    compare(trial_rows(expected), trial_rows(game["trial"]))
    for row in game["trial"] + game["controls"]:
        if "decision" not in row: continue
        d = row["decision"]
        compare((RELEASE, prior["signed"], current, "development"),
                (d["release"], d["build"], d["rules"], d["study"]))
        if d["player"] != "regular":
            require(all(0 < t <= 7000000 for t in (d["elapsed_us"], row.get("outer_us",1), row.get("think_us",1))),
                    "Late worker decision")
    return dict(release=RELEASE, previous=prior["release"], legacy=UPDATED, signed=prior["signed"],
                rules=current, trial=sha(trial_rows(game["trial"])), controls=len(game["controls"]),
                loader=faults, transitions=transitions)


def run(godot, coverage, out):
    out.mkdir()
    boards = cases(coverage)
    root = copy_project(out, godot)
    src = CACHE/read(ARCHIVE)["release"]
    shutil.copytree(src, root/src)
    legacy = root/PREVIOUS/"build.json"
    if digest(legacy) == UPDATED: shutil.copy2(CACHE/(LEGACY+".json"), legacy)
    compare(LEGACY, digest(legacy))
    # Only the disposable project may have its launcher and inputs perturbed.
    original = Path.cwd()
    try:
        os.chdir(root)
        refresh(godot, True)
        faults = loader(root, out, godot, RELEASE)
        transitions = rollback(root, godot, RELEASE)
        game = play(godot, out/"headless", root, boards, False)
        save(out/"game.json", game)
    finally:
        os.chdir(original)
    checks = verify(game, faults, transitions)
    save(out/"preview.json", checks)
    if REPORT.exists(): compare(read(REPORT), checks)
    print("Wraith rules revalidated on the six-king preview")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path, required=True)
    parser.add_argument("--coverage", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.godot.resolve(), args.coverage, args.out.resolve())

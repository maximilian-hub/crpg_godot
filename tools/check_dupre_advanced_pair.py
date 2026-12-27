"""Exercise the installed controls and both outcomes of the color-swap review.

These four games use scripted clicks. Save only counts in the shared results.
"""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import analyze, index, replay
from check_dupre_native import compare
from dupre_advanced_arena import ROOT
from dupre_advanced_package import CACHE, TESTED
from dupre_supplement import digest, read, require, save
from review_dupre_advanced_pair import review
from review_dupre_advanced_records import survey

SCRIPT = ROOT / "color_swap.gd.in"


def capture(godot, package, release, folder, finish):
    folder.mkdir()
    path = folder / "play.gd"
    path.write_bytes(SCRIPT.read_bytes())
    command = [godot, "--headless", "--path", ".", "--max-fps", "30",
               "--log-file", folder / "play.log", "--script", path, "--",
               package / "preview.tscn", folder]
    if finish:
        command.append("finish")
    run = subprocess.run(command, text=True, timeout=300, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT)
    errors = [line for line in run.stdout.splitlines()
              if any(tag in line for tag in ("ERROR", "leaked", "DISABLED"))
              and 'Condition "ret != noErr"' not in line]
    require(run.returncode == 0 and not errors and "DUPRE ADVANCED READY " + release in run.stdout
            and "COLOR SWAP PASSED" in run.stdout, str(errors[:3]) + run.stdout[-1100:])
    return [folder / (side + ".crpggame") for side in ("white", "black")]


def exercise(godot, package, receipt, driver, folder, finish):
    files = capture(godot, package, receipt["release"], folder, finish)
    stage = folder / "review"
    survey(files, receipt, stage)
    blind = analyze(godot, stage, receipt, driver=driver)
    recorded = survey(files, receipt, stage, reveal=True)
    differences = index(stage, receipt)
    played = replay(godot, stage, receipt, files)
    result = review(stage, files)
    compare(dict(same_conditions=True, completed=finish, search_in_each=finish,
                 complete_development_pair=finish, issues=[]), result["summary"])
    records = read(stage / "played.json")["recordings"]
    for key, game in result["games"].items():
        white = game["advanced"] == "white"
        flags = ([1, 3] if white else [2, 4]) if finish else []
        compare([81073, "reset" if white else "fresh", flags],
                [game["seed"], game["start"], records[key]["flags"]])
        if not finish:
            compare(["unfinished", 4, 2], [game["result"], game["actions"], game["book"]])
    return dict(review=result["summary"], analysis=blind, settings=recorded,
                flags=sum(len(r["flags"]) for r in records.values()),
                differences=differences, replay=played)


def check(godot, driver, package, out):
    receipt = read(TESTED)
    package = (package or CACHE / receipt["release"]).resolve()
    compare(package.name, receipt["release"])
    out.mkdir()
    report = dict(release=receipt["release"], script=digest(SCRIPT), check=digest(Path(__file__)),
                  reviewer=digest(Path(__file__).with_name("review_dupre_advanced_pair.py")))
    for mode in ("partial", "finish"):
        report[mode] = exercise(godot, package, receipt, driver, out / mode, mode == "finish")
        print(mode, report[mode], flush=True)
    save(out / "pair-checked.json", report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot", required=True, type=Path)
    cli.add_argument("--package", type=Path)
    cli.add_argument("--driver", type=Path)
    cli.add_argument("--out", type=Path, help="New scratch directory for these scripted fixtures")
    opts = cli.parse_args()
    with TemporaryDirectory() as tmp:
        check(opts.godot.resolve(), opts.driver, opts.package, opts.out or Path(tmp) / "test")

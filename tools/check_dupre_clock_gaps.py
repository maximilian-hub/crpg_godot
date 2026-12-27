"""Compare original batch file timestamps with the controller's recorded waits.

Run on the original scratch directories before moving them. A timestamp gap
flags an uncertain measurement. It does not identify a cause or prove a late
move. Keep the complete trial and report the sensitivity check separately.
"""
import argparse
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_supplement import read, require, save, sha


def inspect(folder, subfolder, threshold_us):
    session = read(folder / "complete.json")
    batches = session.get("blocks", session["marks"])
    windows = {}
    for label, mark in batches.items():
        arm, pace, tag = label.split("/")
        block = folder / arm / subfolder / pace / tag
        start, end = block / "in.json", block / "out.json"
        jobs, rows = read(start), read(end)
        compare([mark["jobs"], mark["answer"]], [sha(jobs), sha(rows)])
        compare([v["id"] for v in jobs], [v["id"] for v in rows])
        turns = []
        for row in rows:
            turn, = row["turns"]
            turns.append(turn)
        duration = (end.stat().st_mtime_ns - start.stat().st_mtime_ns) // 1000
        recorded = sum(t["commit_us"] for t in turns)
        windows[label] = dict(duration_us=duration, recorded_us=recorded,
                              flagged=abs(duration - recorded) > threshold_us)
    return dict(session=sha(session), windows=windows)


def sensitivity(trial, reuse):
    """Drop the same paired observations from each arm, then the whole board."""
    compare(trial["session"], reuse["stamp"])
    suspect = {k for k, v in trial["windows"].items() if v["flagged"]}
    result = {}
    for arm, group in reuse["results"].items():
        for pace, study in group["paces"].items():
            pairs = []
            for key, sample in study["matched"].items():
                rows = sorted((v for v in reuse["decisions"].values()
                               if v["key"] == key and v["pace"] == pace and v["player"] == "prior"),
                              key=lambda v: v["round"])
                compare(len(rows), 3)
                for i, row in enumerate(rows):
                    labels = ["/".join((player, pace, row["round"])) for player in ("prior", arm)]
                    waits = [reuse["decisions"][label + "/" + key]["us"] for label in labels]
                    compare([seq[i] for seq in sample["us"]], waits)
                    pairs.append((key, waits, any(label in suspect for label in labels)))
            affected = {key for key, _, bad in pairs if bad}
            output = {}
            for rule, kept in (
                ("all", [us for _, us, _ in pairs]),
                ("omit_pairs", [us for _, us, bad in pairs if not bad]),
                ("omit_boards", [us for key, us, _ in pairs if key not in affected]),
            ):
                output[rule] = dict(n=len(kept), total_us=list(map(sum, zip(*kept))),
                                    median_us=list(map(median, zip(*kept))))
            compare(study["same"]["count"] * 3, len(pairs))
            if pairs:
                for metric in ("total_us", "median_us"):
                    compare(study["same"][metric], output["all"][metric])
            result[arm + "/" + pace] = output
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("reuse", "depth", "delay", "review", "out"):
        cli.add_argument("--" + key, type=Path, required=True)
    args = cli.parse_args()
    require(not args.out.exists(), "Choose a fresh report path")
    limit = 15_000_000
    report = dict(threshold_us=limit, reuse=inspect(args.reuse, "seven", limit),
                  depth=inspect(args.depth, "", limit), delay=inspect(args.delay, "twenty", limit))
    report["matched"] = sensitivity(report["reuse"], read(args.review / "timed.json"))
    save(args.out, report)

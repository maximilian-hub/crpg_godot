"""Replay the six frozen gameplay decisions, not the two reserved holdouts."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from review_dupre_matches import fixture, key


def engine(godot, folder, fixture_file, mode, *opts):
    cmd = [godot, "--headless", "--path", ".", "--log-file", str(folder / "engine.log"),
           "--script", "res://tools/benchmark_dupre_fixture.gd", "--",
           "--fixture=" + str(fixture_file), "--mode=" + mode, *opts]
    # Deliberately no external timeout: an interrupted process produces no result.
    run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lines = [s[7:] for s in run.stdout.splitlines() if s.startswith("REVIEW ")]
    if run.returncode or "SCRIPT ERROR" in run.stdout or len(lines) != 1:
        raise RuntimeError(run.stdout[-5000:])
    return json.loads(lines[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cases", nargs="+", help="Diagnostic IDs only")
    parser.add_argument("--budgets", nargs="+", default=["500", "2000", "5000", "20000", "full"],
                        choices=["500", "2000", "5000", "20000", "full", "original"])
    parser.add_argument("--audit-from", type=Path, metavar="TRIAL_DIRECTORY",
                        help="Separate untimed pass over ALL legal roots and their immediate replies")
    args = parser.parse_args()
    folder = args.out.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    if any(folder.iterdir()):
        parser.error("Use a fresh output directory.")
    cases = json.loads(Path("tools/dupre_quality_cases.json").read_text())
    active = [c for c in cases if c["use"] == "diagnostic"]
    if args.cases and set(args.cases) - {c["id"] for c in active}:
        parser.error("Unknown or held-back case.")
    for c in active:
        case = c["id"]
        if args.cases and case not in args.cases:
            continue
        game = json.loads((Path("saved_matches") / (c["record"] + ".crpggame")).read_bytes())
        f = fixture(game, c["record"], c["frame"])
        turn = game["frames"][c["frame"]]
        commit = json.dumps([f["position"], turn["action"]], sort_keys=True, separators=(",", ":"))
        if hashlib.sha256(commit.encode()).hexdigest() != c["sha256"] or turn["ai"]["performance"]["book_hit"]:
            raise ValueError(f"{case}: changed position/action or opening-book case")
        file = folder / (case + ".fixture.json")
        original = folder / (case + ".recorded-settings.json")
        original.write_text(json.dumps(f))
        f["review_context"]["settings"].update(unlimited_time=True, unlimited_replies=True)
        file.write_text(json.dumps(f))
        if args.audit_from:
            full = json.loads((args.audit_from / f"{case}.full.json").read_bytes())
            if full["source"] != f["source"] or full["limits"][:2] != [-1, -1]:
                raise ValueError("Audit requires the corresponding uncapped production run")
            choices = folder / f"{case}.legal.json"
            choices.write_text(json.dumps(full["legal"]))
            audit = engine(args.godot, folder, file, "audit", "--audit-choices=" + str(choices),
                           "--quality-witnesses=on")
            if (len(audit["audit"]) != len(full["legal"])
                    or {key(a) for a in audit["audit"]} != {key(a) for a in full["legal"]}):
                raise ValueError(f"{case}: immediate audit missing a legal path")
            (folder / f"{case}.audit.json").write_text(json.dumps(audit))
            print(case, "audited", len(audit["audit"]), "roots", flush=True)
            continue
        for budget in args.budgets:
            timed = budget not in ("full", "original")
            res = engine(args.godot, folder, original if budget == "original" else file, "recorded",
                         *(["--budget-ms=" + budget] if timed else []))
            p = res["performance"]
            if budget != "original" and res["limits"][:2] != [int(budget) if timed else -1, -1]:
                raise ValueError(f"{case}: wrong limits")
            if key(res["selected"]) not in {key(a) for a in res["legal"]} or p["book_hit"]:
                raise ValueError(f"{case}: illegal action or book hit")
            (folder / f"{case}.{budget}.json").write_text(json.dumps(res))
            print(case, budget, res["selected"], p["selected_status"], p["covered_reply_count"],
                  round(res["elapsed_usec"] / 1e6, 2), flush=True)


if __name__ == "__main__":
    main()

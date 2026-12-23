"""Replay identical positions serially; alternate schedules, not search limits."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path
from statistics import median

from review_dupre_matches import fixture, key

NECRO = "laptop_player_arakne_v_dupre_necro"
SLIME = "200_turn_win_laptop_player_arakne_v_dupre_slime"
CASES = [("necro20", NECRO, 20), ("necro42", NECRO, 42), ("slime43", SLIME, 43),
         ("slime166", SLIME, 166), ("quarterly", "laptop_player_cannon_v_dupre_QI_endgame", 100),
         ("charge", "laptop_player_QI_v_dupre_minotaur_no_charge", 24)]
PACK = Path(__file__).resolve().parents[1] / "tests/fixtures/dupre_completion"
# Extra king-mechanics fixtures for the bound experiment, not the six-case schedule comparison.
BOUND_CASES = [("wraith", "android_player_QI_v_dupre_wraith_failedtoprotectking", 14),
               ("rhetorician", "android_player_cannon_v_dupre_rhetorician_queenloss", 20),
               ("cannon", "android_player_necromancer_v_dupre_cannon_notmovingforward", 34),
               ("leviathan", "leviathan_defense_issue", 25)]


def load_case(name, stem, frame):
    with gzip.open(PACK / (name + ".json.gz"), "rt") as data:
        fx = json.load(data)
    if (fx["source"] != dict(record=stem, frame=frame)
            or fx["schema"] != "crpg_dupre_fixed_work_fixture"
            or "rng_state" not in fx["review_context"]):
        raise ValueError(f"Unexpected benchmark fixture: {name}")
    return fx


def audit_case(godot, out, name):
    cmd = [godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
           "--script", "res://tools/benchmark_dupre_fixture.gd", "--",
           "--fixture="+str(out/(name+".fixture.json")), "--mode=audit"]
    result = read_trial(cmd)
    (out/f"{name}.audit.json").write_text(json.dumps(result))


def read_trial(cmd):
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
    lines = [line[7:] for line in proc.stdout.splitlines() if line.startswith("REVIEW ")]
    if proc.returncode or len(lines) != 1 or "SCRIPT ERROR" in proc.stdout:
        raise RuntimeError(proc.stdout[-3000:])
    return json.loads(lines[0])


def summarize(out):
    """Keep each selected action tied to its independent, full one-reply audit."""
    def read(name, tag):
        return json.loads((out/f"{name}.{tag}.json").read_text())

    rows = []
    for name, _, _ in CASES:
        audit = {key(a): a for a in read(name, "audit")["audit"] if "path" in a}
        for arm in ("breadth", "incumbent"):
            trials = [read(name, f"{arm}.{i}") for i in range(3)]
            samples = []
            for trial in trials:
                perf, cost = trial["performance"], trial["cost"]
                chosen = key(trial["selected"])
                evidence = audit[chosen]
                if not any(key(a) == chosen for a in trial["legal"]) or perf["invalid_root_candidates"]:
                    raise ValueError(f"{name}/{arm}: illegal or invalid search")
                exact = perf["selected_status"] in ("verified", "verified_policy_reactions", "verified_conditional")
                if exact and (perf["unverified"] or not perf["exact_root_candidates"]):
                    raise ValueError(f"{name}/{arm}: inconsistent verification")
                roots = []
                for c in trial["candidates"]:
                    seen, total = c.get("replies_evaluated", 0), c.get("replies_available", 0)
                    forcing = c.get("forcing_replies_total")
                    done = c.get("forcing_replies_evaluated")
                    pending = forcing - done if forcing is not None and done is not None else None
                    roots.append(dict(action=c["action"], phase=c["status"], selected=c["selected"],
                        replies=[seen, total], forcing_left=pending,
                        quiet_left=total-seen-pending if pending is not None else None))
                samples.append(dict(verified=exact, status=perf["selected_status"],
                    conditional=perf.get("conditional_verification"), assumptions=perf.get("selected_assumptions"),
                    selected=trial["selected"], replies=cost["completed_replies"],
                    first_exact_usec=cost["time_to_first_completed_usec"],
                    resolutions=perf["core_resolution_count"], prepared=perf["prepared_root_candidates"],
                    attempted_incumbent=cost["incumbent_completion_attempted"], roots=roots,
                    audit={k: evidence[k] for k in ("loss","win","unsettled","reply_count","floor")}))
            rows.append(dict(case=name, arm=arm, verified=sum(s["verified"] for s in samples),
                median_replies=median(s["replies"] for s in samples), samples=samples))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot")
    p.add_argument("--out", type=Path)
    p.add_argument("--refresh-fixtures", action="store_true",
                   help="Regenerate portable inputs from the local original recordings, then exit")
    p.add_argument("--summarize", type=Path, help="Analyze an existing complete run without starting Godot")
    args = p.parse_args()
    if args.summarize:
        print(json.dumps(summarize(args.summarize), indent=2))
        return
    if args.refresh_fixtures:
        PACK.mkdir(exist_ok=True, parents=True)
        for name, stem, frame in CASES + BOUND_CASES:
            record = json.loads((Path("saved_matches")/(stem+".crpggame")).read_text())
            data = json.dumps(fixture(record, stem, frame), separators=(",", ":"))
            # No source filename or timestamp in the generated gzip headers.
            with (PACK/(name+".json.gz")).open("wb") as raw:
                with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as packed:
                    packed.write(data.encode())
        return
    if not args.godot or not args.out:
        p.error("supply --godot and --out to run the trials")
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()):
        p.error("Use a fresh output directory")

    def run(name, label, *options):
        cmd = [args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
               "--script", "res://tools/benchmark_dupre_fixture.gd", "--",
               "--fixture="+str(out/(name+".fixture.json")), *options]
        trial = read_trial(cmd)
        if (key(trial["selected"]) not in {key(a) for a in trial["legal"]}
                or trial["performance"]["invalid_root_candidates"]):
            raise ValueError(f"Illegal selection or invalid root: {name}.{label}")
        (out/(name+"."+label+".json")).write_text(json.dumps(trial))
        print(name, label, trial["performance"]["selected_status"], flush=True)

    for idx, (name, stem, frame) in enumerate(CASES):
        (out/(name+".fixture.json")).write_text(json.dumps(load_case(name, stem, frame)))
        if idx < 4:
            run(name, "context", "--mode=recorded", "--budget-ms=7000")
        for rep in range(3):
            arms = ["breadth", "incumbent"]
            for arm in (arms if (rep+idx)%2 == 0 else reversed(arms)):
                run(name, f"{arm}.{rep}", "--mode=recorded", "--budget-ms=5000", "--completion="+arm)
        if idx < 4:
            for arm in ["breadth", "incumbent"]:
                run(name, "fixed."+arm, "--mode=schedule", "--schedule=breadth", "--completion="+arm,
                    "--reply-budget=32", "--trace=1", "--profile=1")
        audit_case(args.godot, out, name)
    (out/"summary.json").write_text(json.dumps(summarize(out), indent=2))


if __name__ == "__main__":
    main()

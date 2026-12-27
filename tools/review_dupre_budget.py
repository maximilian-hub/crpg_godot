"""Estimate a shorter stopping policy on already checked searches, prior to live trials."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from check_dupre_native import compare
from dupre_advanced import ROOT
from dupre_advanced_cases import groups
from dupre_grants import name
from dupre_pace import estimate
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

PLAN = ROOT / "budget.json"
ARCHIVE = ROOT / "budget-checked.json"
PANELS = {"clock": ("timed-results.json", "session", 57),
          "defense": ("last-defenses.json", "series", 4)}


def limit(costs, cap, goal, replay=0):
    """Prices after seven apply only if the worker would have kept thinking."""
    for d in range(7, len(costs)+1):
        if d == cap:
            return d, "ceiling"
        # The pacing test sees verification work on the current iteration.
        # Earlier iteration records stay at their pre-verification totals.
        used = costs[d-1] + replay
        if goal and (used >= goal or estimate([*costs[d-3:d-1], used]) > goal):
            return d, "forecast"
    return 0, ""


def project(f, cap, goal):
    steps = f["iterations"]
    costs = [v["resolutions"] for v in steps]
    compare(len(steps), f["depth"])
    require(costs and costs == sorted(costs), "Missing iteration")
    # In the two old grant studies verify_line reapplied the first action
    # and stopped at its prompt once per iteration from two onward. The
    # newer retained-choice verifier can settle these much earlier.
    replay = 0
    if len(costs) >= 7:
        require(not f.get("strategy_work") and not f.get("defense_work"), "Unpriced proof")
        if f.get("replay_work"):
            compare(len(costs)-1, f["replay_work"])
            require(all(v["score"] == 999998 and len(v["line"]) == 2
                        and "grant" in v["line"][0] for v in steps[1:]), "Unpriced line")
            replay = 1
    depth, why = limit(costs, cap, goal, replay)
    if not depth or f["attempted"] < depth or (f["attempted"] == depth and why != "ceiling"):
        return dict(depth=f["depth"], move=f["line"][0], work=f["resolutions"],
                    us=f["elapsed_us"], stop=f["stop"], partial=f["status"] == "partial_comparison")
    row = steps[depth-1]
    require(row["elapsed_us"] <= f["elapsed_us"], "Later than the submitted move")
    return dict(depth=depth, move=row["line"][0], work=row["resolutions"] + (replay if why == "forecast" else 0),
                us=row["elapsed_us"], stop=why, partial=False)


def records(folder, panel):
    file, mark, count = PANELS[panel]
    report = read(ROOT.parent / "horizon" / file)
    session = read(folder / "complete.json")
    compare(report[mark], sha(session))
    kinds = {k:g for g, labels in groups().items() for k in labels}
    rows = {}
    for tag, stamp in session["marks"].items():
        if not tag.startswith("twenty/"):
            continue
        raw = read(folder / tag / "out.json")
        compare(stamp["answer"], sha(raw))
        for item in integers(raw):
            turn, = item["turns"]
            key = item["id"]
            label = tag + "/" + key
            prior = report["tests"][label]
            f = turn["forecast"]
            compare(["worker", "", key, prior["depth"], prior["us"], prior["action"], prior["work"]],
                    [turn["actual"], turn["reason"], prior["key"], f["depth"], turn["commit_us"],
                     sha(turn["played"]), f["resolutions"]], label)
            require(label not in rows and f["iterations"], "Missing or repeated decision")
            rows[label] = (key, prior["pace"], kinds[key] if panel == "clock" else "defense", f)
    compare(6*count, len(rows))
    compare({3}, set(Counter((k,mode) for k,mode,g,f in rows.values()).values()))
    return rows


def summarize(rows):
    levels = defaultdict(list)
    for k,r in rows:
        levels[k].append(r["depth"])
    compare({3}, {len(group) for group in levels.values()})
    reliable = [sorted(group)[1] for group in levels.values()]
    elapsed = [v["us"] for k,v in rows]
    return dict(n=len(rows), boards=len(levels), median_us=median(elapsed), total_us=sum(elapsed),
                work=sum(v["work"] for k,v in rows), partial=sum(v["partial"] for k,v in rows),
                stops=Counter(v["stop"] for k,v in rows),
                floor={str(d):sum(x>=d for x in reliable) for d in (7,8,9,10)})


def study(rows, policies):
    summary, changed = {}, {}
    by_group = defaultdict(list)
    for code,(key,mode,kind,f) in rows.items():
        alternatives = {}
        for rule,(cap,goal) in policies.items():
            r = project(f,cap,goal if mode == "maximum" else 0)
            for g in ("all",kind):
                by_group[g,mode,rule].append((key,r))
            alternatives[rule] = r
        base = alternatives["seven"]
        compare(f["line"][0], alternatives["long"]["move"])
        for v in alternatives.values():
            require(v["depth"] >= base["depth"] and base["work"] <= v["work"] <= f["resolutions"],
                    "Invalid projected stop")
            if v["depth"] == base["depth"] and not v["partial"]:
                compare(base["move"], v["move"])
        if kind == "defense" or any(v["move"] != base["move"] for v in alternatives.values()):
            changed[code] = {k:dict(v, move=name(v["move"])) for k,v in alternatives.items()}
    for key,block in by_group.items():
        summary["/".join(key)] = summarize(block)
    return dict(groups=summary, choices=changed)


def run(clock, defense, out):
    require(not out.exists(), "Choose a fresh output")
    policies = read(PLAN)["policies"]
    results = {}
    for panel,source in (("clock", clock), ("defense", defense)):
        rows = records(source,panel)
        results[panel] = study(rows,policies)
        print(panel, len(rows), len(results[panel]["choices"]), flush=True)
    sources = {p:digest(ROOT.parent/"horizon"/p) for p,k,n in PANELS.values()}
    save(out, dict(protocol=digest(PLAN), sources=sources, script=digest(Path(__file__)), results=results))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("clock","defense","out"):
        cli.add_argument("--"+key, type=Path, required=True)
    args = cli.parse_args()
    run(args.clock, args.defense, args.out)

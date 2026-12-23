"""Compare one root preference on complete tables, then give each changed move a fresh defense."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_mobility import (GUARDS, KINGS, ROOT, decisions, exact, excerpts,
                            follow_tasks, inputs, probe, proof_sets, starts)
from dupre_native_coverage import COVERAGE, complete, early_win, notation, route_key
from dupre_native_exchange import EX, search_chunks
from dupre_native_quarterly import Q
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_opening import summarize
from run_dupre_native_promotion import validate


def replies(tasks, results):
    """Use the original score scale, returning each score to the first mover's perspective."""
    compare(len(tasks), len(results))
    pairs = {}
    for task, result in zip(tasks, results):
        require(complete(result, 5) or early_win(result), "Interrupted reply " + task["id"])
        key, arm = task["id"].rsplit(".", 1)
        require(arm in ("before", "after") and arm not in pairs.setdefault(key, {}), "Unpaired results")
        pairs[key][arm] = dict(score=-int(result["value"]), reply=notation(result["line"][0]))
    require(all(len(pair) == 2 for pair in pairs.values()), "Missing reply")
    return pairs


def classify(pair):
    old, new = pair["before"]["score"], pair["after"]["score"]
    return "better" if new > old else "worse" if new < old else "same"


def continuation(keys, answered):
    selected = {k: answered[k] for k in keys if k in answered}
    counts = {label: sum(classify(p) == label for p in selected.values())
              for label in ("better", "same", "worse")}
    counts["terminal"] = sum(any(abs(r["score"]) >= 900000 for r in pair.values())
                             for pair in selected.values())
    return dict(totals=counts, comparisons=selected)


def assess(keys, rows, searches, picks, depth, *, parent=False):
    longer = read(COVERAGE/"checks.json")["openings"]["boards"] if parent else {}
    report = []
    for k in keys:
        row = picks[k][depth]
        old, new = row["before"], row["after"]
        record = dict(row, id=k, side=rows[k]["position"]["current_turn"],
                      before=notation(old), after=notation(new))
        if depth < 5:
            # Preserve route identity and reject duplicate commands with inconsistent exact scores.
            values = {}
            for v in searches[k]["tables"][-1]:
                key = route_key(v["action"])
                compare(values.setdefault(key, v["value"]), v["value"])
            reference = max(values.values())
            first, second = values[route_key(old)], values[route_key(new)]
        elif parent:
            scores = {a: s[1] for a, s in longer[k]["roots"].items()}
            reference = max(scores.values())
            first, second = scores[notation(old)], scores[notation(new)]
        else:
            report.append(record)
            continue
        require(max(abs(x) for x in (reference, first, second)) < 900000,
                "Review terminal result separately before aggregating " + k)
        record.update(old_gap=int(reference-first), new_gap=int(reference-second))
        report.append(record)
    summary = summarize(report)
    if report and "old_count" in report[0]:
        summary["totals"]["eligible"] = sum(r["old_count"] is not None and r["quiet"] > 1 for r in report)
    return summary


def checks(groups, results, picks, proofs):
    tests = {}
    for k in GUARDS:
        a = picks[k][5]
        before, after = notation(a["before"]), notation(a["after"])
        require(before in proofs[k] and after in proofs[k], "Lost proven defense " + k)
        tests[k] = dict(safe=proofs[k], before=before, after=after)
    compare(read(EX/"checks.json")["paired"]["children"]["reference"],
            sha([results[k] for k in groups["children"]]))
    for name, game in read(Q/"mirror.json")["games"].items():
        compare([r["forecast"][0] for r in game["turns"]],
                [notation(picks[k][5]["before"]) for k in groups[name]])
    for d in (3, 4):
        baseline = read(EX/"ties.json")["children"][str(d)]["rows"]
        for r in baseline:
            a = picks[r["id"]][d]
            compare((r["selected"], r["ties"]), (notation(a["before"]), a["leaders"]))
    return tests


def verdict(panels, response):
    failed = []
    for name in ("fresh", "children"):
        for d in ("3", "4"):
            t = panels[name][d]["totals"]
            delta = t["new"]["gap"] - t["old"]["gap"]
            if delta > 0 or (name == "fresh" and delta == 0) or t["lost_hits"]:
                failed.append(name+"."+d)
    actual = response["fresh"]["totals"]
    if not actual["better"] or actual["worse"]:
        failed.append("fresh.defense")
    for name, data in response.items():
        if any(classify(pair) == "worse" and any(abs(v["score"]) >= 900000 for v in pair.values())
               for pair in data["comparisons"].values()):
            failed.append(name+".terminal")
    return dict(advance=not failed, failed=failed)


def report(groups, rows, results, picks, proofs, tasks, follow):
    checks_run = checks(groups, results, picks, proofs)
    panels = {}
    for name, boards in groups.items():
        if name == "guards":
            continue
        depths = [3, 4, 5] if name in ("fresh", "children") else [5]
        panels[name] = {str(d): assess(boards, rows, results, picks, d, parent=name == "parents")
                        for d in depths}
    for name in KINGS:
        subset = [t["id"] for t in starts() if t["king"] == name]
        panels["fresh_"+name] = {str(d): assess(subset, rows, results, picks, d) for d in (3, 4, 5)}
    answers = replies(tasks, follow)
    response = {name: continuation(groups[name], answers) for name in ("fresh", *KINGS)}
    for name, c in response.items():
        compare(panels[name]["5"]["totals"]["changed"], len(c["comparisons"]))
    return dict(inputs=sha(groups), searches=sha(results), features=sha(rows), proof=checks_run,
                tasks=sha(tasks), responses=sha(follow), panels=panels, defense=response,
                **verdict(panels, response))


def human(rows, results):
    picks = decisions(rows, results)
    for key, move in (("1.12", "b4c2"), ("6.4", "e7e6")):
        r = picks[key][5]
        compare((move, move, 1), (notation(r["before"]), notation(r["after"]), r["leaders"]))
    # Separate the flagged roots from the other decisions in this exact batch.
    flagged = set(read(ROOT/"excerpts.json")["flagged"])
    require(flagged.issubset(rows), "Changed flagged roots")
    return dict(inputs=sha(rows), results=sha(results),
                all=assess(rows, rows, results, picks, 5),
                flagged=assess([k for k in rows if k in flagged], rows, results, picks, 5),
                ordinary=assess([k for k in rows if k not in flagged], rows, results, picks, 5))


def measure(godot, quarterly, exchange, worker, out, public=None):
    validate(read(worker/"checks.json"))
    compare(digest(worker/"libdupre_worker.dylib"), read(worker/"checks.json")["worker"]["library"])
    groups = inputs(godot, out, quarterly, exchange, worker)
    proofs = proof_sets(godot, out)
    rows = probe(godot, out, groups, "mobility")
    boards = {k: p for batch in groups.values() for k, p in batch.items()}
    exe = worker/"checks"
    results = dict(zip(boards, exact(exe, boards)))
    save(out/"tables.json", results)
    picks = decisions(rows, results)
    tasks = follow_tasks(groups, rows, picks)
    # Write all changed pairs before scoring any reply.
    save(out/"follow.json", tasks)
    follow = search_chunks(exe, tasks, 4)
    data = report(groups, rows, results, picks, proofs, tasks, follow)
    save(out/"assessment.json", data)
    compare(read(ROOT/"assessment.json"), data)
    print("Public trial reproduced", data["failed"], flush=True)
    if public:
        sample = excerpts(public)
        features = probe(godot, out, {"excerpts":sample}, "human")
        check = human(features, dict(zip(sample, exact(exe, sample))))
        compare(read(ROOT/"excerpts.json")["review"], check)
        print("Optional opening review reproduced")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", required=True)
    for name in ("quarterly", "exchange", "worker", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--public", type=Path, help="Optional public.json frozen by the first playtest review")
    args = parser.parse_args()
    out = args.out.resolve()
    require(Path.cwd() not in out.parents and out != Path.cwd(), "Use a temporary folder")
    out.mkdir()
    measure(args.godot, args.quarterly.resolve(), args.exchange.resolve(), args.worker.resolve(), out, args.public)

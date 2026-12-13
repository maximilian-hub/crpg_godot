"""Compare Dupre with quiescence bounds off/on in the same build, from the game root."""
import argparse
from collections import Counter
import json
from math import isfinite
from pathlib import Path

from compare_dupre_completion import BOUND_CASES, CASES, audit_case, load_case, read_trial
from review_dupre_matches import key

TARGETS = {"necro42": 97, "slime43": 87, "slime166": 183}
CONTROLS = {"quarterly": 113, "charge": 100}
MIXED = {case[0]: 60 for case in BOUND_CASES}


def candidate_evidence(row):
    # Only the exact/bounded partition is expected to differ. Independently
    # reconcile that partition per root with the actual ordered reply trace.
    parts = Counter((key(r["root"]), "bound" if "lower_bound" in r else "exact")
                    for r in row["trace"] if r["valid"] and r["complete"])
    result = []
    for candidate in row["candidates"]:
        c = candidate.copy()
        if "action" in c and "status" in c and c["status"] not in ("outside_shortlist", "not_searched"):
            k = key(c["action"])
            if (c.pop("exact_reply_scores") != parts[k, "exact"] or c.pop("bounded_replies") != parts[k, "bound"]
                    or c["replies_evaluated"] != parts[k, "exact"] + parts[k, "bound"]):
                raise ValueError("Candidate coverage partition disagrees with trace")
        result.append(c)
    return result


def verify(ref, probe):
    """Replay the minimizing threshold from exact same-root siblings only."""
    if (ref["legal"] != probe["legal"] or candidate_evidence(ref) != candidate_evidence(probe)
            or ref["selected"] != probe["selected"] or len(ref["trace"]) != len(probe["trace"])):
        raise ValueError("Selection, root score, status, safety evidence or reply coverage differs")
    floors, counts = {}, Counter()
    for a, b in zip(ref["trace"], probe["trace"]):
        if any(a[k] != b[k] for k in ("root","piece","kind","from","target","path","forcing",
                                      "valid","complete","defeated_by","immediate_evidence")):
            raise ValueError("Reply, terminal/exchange witness or immediate reaction changed")
        root = (a["root"]["piece_id"], key(a["root"]))
        if not a["valid"] or not a["complete"]:
            if "lower_bound" in b or a["score"] != b["score"]:
                raise ValueError("Unsettled or incomplete reply accepted as proof")
            continue
        counts["covered"] += 1
        if "lower_bound" in b:
            if (b["score"] is not None or root not in floors or a["defeated_by"]
                    or not floors[root] <= b["lower_bound"] <= a["score"]
                    or not b["omitted_extensions"] == a["nodes"] - b["nodes"] > 0):
                raise ValueError("Invalid or optimistic same-root proof")
            counts["bounded"] += 1
            counts["omitted"] += b["omitted_extensions"]
            counts["stand_pat"] += int(b["stand_pat_cut"])
        else:
            if not isfinite(a["score"]) or b["score"] != a["score"] or b["nodes"] != a["nodes"]:
                raise ValueError("Exact reply differs")
            floors[root] = min(floors.get(root, float("inf")), a["score"])
    if counts["omitted"] != ref["quiescence_nodes"] - probe["quiescence_nodes"]:
        raise ValueError("Node accounting mismatch")
    for row, bounded, omitted in ((ref, 0, 0), (probe, counts["bounded"], counts["omitted"])):
        p = row["performance"]
        if (p["covered_reply_count"] != counts["covered"] or p["bounded_reply_count"] != bounded
                or p["exact_reply_score_count"] != counts["covered"] - bounded
                or p["omitted_quiescence_extensions"] != omitted):
            raise ValueError("Exported totals disagree with traced evidence")
    for field in ("unverified","selected_status","refuted_root_candidates","exact_root_candidates",
                  "incomplete_root_candidates","invalid_root_candidates","pruned_root_candidates"):
        if ref["performance"][field] != probe["performance"][field]:
            raise ValueError("Root bookkeeping changed: " + field)
    return dict(counts, original_nodes=ref["quiescence_nodes"], kept_nodes=probe["quiescence_nodes"])


def reject_partial_as_exact(r):
    p = r["performance"]
    if not p["unverified"]:
        candidates = [c for c in r["candidates"] if c["selected"]]
        if (not p["exact_root_candidates"] or len(candidates) != 1 or candidates[0]["status"] != "complete"
                or candidates[0]["replies_evaluated"] != candidates[0]["replies_available"]):
            raise ValueError("Incomplete selected root reported as verified")


def check_timed(out, name):
    """Join every timed decision, not just the majority choice, to immediate facts."""
    audit = {key(r):r for r in json.loads((out/f"{name}.audit.json").read_text())["audit"] if "path" in r}
    summary = {}
    for arm in ("ref","bound"):
        for schedule in ("breadth","incumbent"):
            samples = []
            for f in sorted(out.glob(f"{name}.{arm}.{schedule}.*.json")):
                t = json.loads(f.read_text())
                p = t["performance"]
                selected = t["selected"]
                row = audit[key(selected)]
                if (row["unsettled"] or row["loss"] or p["invalid_root_candidates"]
                        or key(selected) not in {key(a) for a in t["legal"]}):
                    raise ValueError(f"Illegal selection, terminal loss or missing evidence: {f}")
                reject_partial_as_exact(t)
                samples.append(dict(budget_ms=p["budget_usec"] // 1000, verified=not p["unverified"], selected=selected,
                    floor=row["floor"], replies=t["cost"]["completed_replies"],
                    first_exact_usec=t["cost"]["time_to_first_completed_usec"]))
            summary[arm+"."+schedule] = samples
    return summary


def run(args):
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()) or args.repeats < 1:
        raise ValueError("Use a new output folder and positive repeat count")
    checked = {}
    for name, stem, frame in CASES + BOUND_CASES:
        if name not in args.cases:
            continue
        fixture = out/f"{name}.fixture.json"
        fixture.write_text(json.dumps(load_case(name, stem, frame)))
        def trial(arm, tag, *options):
            row = read_trial([args.godot, "--headless","--path",".",
                "--log-file",str(out/"engine.log"),"--script","res://tools/benchmark_dupre_fixture.gd",
                "--","--fixture="+str(fixture),"--quiescence-bounds="+("on" if arm == "bound" else "off"),*options])
            if row["performance"]["quiescence_bounds_enabled"] != (arm == "bound"):
                raise ValueError("Wrong brain configuration for " + arm)
            (out/f"{name}.{arm}.{tag}.json").write_text(json.dumps(row))
            return row
        def compare(tag, cap, *options, schedule="incumbent"):
            pair = [trial(arm, tag, "--mode=schedule","--schedule=breadth","--completion="+schedule,
                          f"--reply-budget={cap}", "--trace=1","--bound-evidence=1", *options)
                    for arm in ("ref","bound")]
            stats = verify(*pair)
            checked[name+"."+tag] = stats
            print(name, tag, stats, flush=True)
            return pair
        cap = (TARGETS | CONTROLS | MIXED)[name]
        boundary = compare("boundary", cap)
        if name in MIXED:
            for budget in (500, 5000):
                for arm in ("ref", "bound"):
                    row = trial(arm, f"breadth.{budget}", "--mode=recorded", f"--budget-ms={budget}")
                    reject_partial_as_exact(row)
            audit_case(args.godot, out, name)
            checked[name+".timed"] = check_timed(out, name)
        if name == "quarterly":
            fixture = Path("tests/fixtures/dupre_replay/quarterly_completion_boundary.json").resolve()
            previous = compare("breadth113", 113, schedule="breadth")
            following = compare("breadth114", 114, schedule="breadth")
            for a,b in zip(previous,following):
                if (a["trace"] != b["trace"] or a["performance"]["evaluated_reply_count"] != 113
                        or a["performance"]["core_resolution_count"] != b["performance"]["core_resolution_count"]):
                    raise ValueError("Extra simulation or lost reply at the completion boundary")
        if name == "necro42":
            # After preparing every root, resolve the first enemy reply but
            # interrupt its tactical continuations before a proof is possible.
            limit = boundary[0]["performance"]["prepared_root_candidates"] + 1
            interrupted = compare("inside_reply", cap, f"--resolution-budget={limit}")
            for r in interrupted:
                if (not r["trace"] or r["trace"][-1]["complete"]
                        or not r["performance"]["unverified"] or r["cost"]["completed_replies"]):
                    raise ValueError("Interrupted reply credited as covered")
        if name == "charge":
            # Same position and RNG; only the actor's king HP changes. Its
            # original Charge is now an actual immediate terminal loss.
            x = json.loads(fixture.read_text())
            king, = [p for p in x["position"]["pieces"]
                     if p["type"] == "minotaur_king" and p["color"] == x["position"]["current_turn"]]
            king["current_hp"] = 1
            fixture = out/"charge_one_hp.fixture.json"
            fixture.write_text(json.dumps(x))
            control = compare("one_hp", cap)
            for r in control:
                if not any(c["action"]["target"] == [6,4] and c["status"] == "refuted" and not c["selected"]
                           and c.get("refutation", {}).get("winner") == "white" for c in r["candidates"]):
                    raise ValueError("Lost the one-HP Charge refutation")
        if name in TARGETS:
            one_short = compare("one_short", cap-1)
            for r in one_short:
                if not r["performance"]["unverified"] or r["performance"]["exact_root_candidates"]:
                    raise ValueError("Unexpected verification one reply before the boundary")
            # Validate exact minima for the *entire* retained shortlist, not
            # just the first incumbent. Keep terminal defeat witnesses enabled.
            full = compare("complete", 1000000, "--root-pruning=off")
            if any(any(r["performance"][k] for k in ("incomplete_root_candidates",
                    "invalid_root_candidates","pruned_root_candidates")) for r in full):
                raise ValueError("Full reference did not resolve every root")
            for i in range(args.repeats):
                for schedule in ("breadth","incumbent"):
                    for arm in (("ref","bound") if i%2 == 0 else ("bound","ref")):
                        r = trial(arm, f"{schedule}.{i}", "--mode=recorded","--budget-ms=5000",
                                  "--completion="+schedule)
                        if r["performance"]["invalid_root_candidates"]:
                            raise ValueError("Invalid timed candidate")
                        print(name, arm, schedule, i, r["performance"]["selected_status"], flush=True)
            audit_case(args.godot, out, name)
            checked[name+".timed"] = check_timed(out, name)
    (out/"proofs.json").write_text(json.dumps(checked, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--cases", nargs="+", choices=list(TARGETS | CONTROLS | MIXED), default=list(TARGETS | CONTROLS | MIXED))
    run(p.parse_args())

"""Explain timed breadth fallbacks using a deterministic traversal to its first exact root."""
import argparse
from collections import Counter
import json
from pathlib import Path

from compare_dupre_completion import load_case, read_trial
from profile_dupre_verification_tail import TARGETS
from review_dupre_matches import key


def identity(action):
    return (action["piece_id"], key(action))


def analyze(timed, tail):
    p, cost = timed["performance"], timed["cost"]
    rows, exact = tail["trace"], tail["first_exact"]
    if (not exact or tail["performance"]["unverified"] or tail["performance"]["invalid_root_candidates"]
            or p["invalid_root_candidates"] or timed["source"] != tail["source"] or timed["legal"] != tail["legal"]
            or not (timed["restored_rng"] and tail["restored_rng"]) or timed["seed"] != tail["seed"]
            or p["quiescence_bounds_enabled"] != tail["performance"]["quiescence_bounds_enabled"]
            or not all(r["complete"] and r["valid"] for r in rows)):
        raise ValueError("Missing or incompatible first-exact traversal")
    who = identity(exact["action"])
    mine = [r for r in rows if identity(r["root"]) == who]
    # The small thought serializer omits piece_id; root/trace descriptors have it.
    if (not mine or key(tail["selected"]) != who[1] or identity(rows[-1]["root"]) != who
            or len(mine) != exact["available"] or exact["available"] != exact["covered"]
            or len({(r["piece"], key(r)) for r in mine}) != len(mine)
            or min(r["score"] for r in mine if "lower_bound" not in r) != exact["score"]):
        raise ValueError("First exact root not accounted for")
    seen = cost["completed_replies"]
    if p["unverified"] and seen >= len(rows):
        raise ValueError("Timed fallback already reached first exact boundary")
    if seen < len(rows):
        # Timed run is uninstrumented. Reconcile its completed evidence with
        # the deterministic prefix; don't count an interrupted last attempt.
        prefix = Counter((identity(r["root"]), "lower_bound" in r, r["forcing"]) for r in rows[:seen])
        for c in timed["candidates"]:
            root = identity(c["action"])
            bins = [prefix.pop((root,b,f), 0) for b in (False,True) for f in (False,True)]
            if (sum(bins) != c["replies_evaluated"] or sum(bins[2:]) != c["bounded_replies"]
                    or bins[1]+bins[3] != c["forcing_replies_evaluated"]):
                raise ValueError("Timed candidate coverage differs from first-exact traversal")
        if prefix or not p["unverified"]:
            raise ValueError("Missing diagnostic root or inconsistent verification")
    roots = timed["candidates"]
    cap = timed["limits"][1]
    used = p["evaluated_reply_count"] + cost["quiescence_node_count"]
    suffix = rows[seen:]
    return dict(covered=seen, roots=len(roots), forcing_left=sum(
        c["forcing_replies_total"]-c["forcing_replies_evaluated"] for c in roots),
        closest_missing=min(c["replies_available"]-c["replies_evaluated"] for c in roots),
        first_at=len(rows), additional=max(0,len(rows)-seen),
        additional_on_first=sum(identity(r["root"])==who for r in suffix),
        suffix_active_ms=sum(r["cost"]["end"]["active"]-r["cost"]["start"]["active"] for r in suffix)/1000,
        suffix_resolve_ms=sum(r["cost"]["resolve"] for r in suffix)/1000,
        suffix_static_ms=sum(r["cost"]["static"] for r in suffix)/1000,
        suffix_extensions=sum(r["cost"]["nodes"] for r in suffix),
        first_root=exact["action"], verified=not p["unverified"],
        screen_prefix=sum(r["cost"]["phase"]=="screen" for r in rows),
        used_leaf_units=used, leaf_cap=cap,
        units_at_first=len(rows)+sum(r["cost"]["nodes"] for r in rows),
        attempted_minus_covered=p["evaluated_reply_count"]-seen,
        wall_ms=cost["thinking_usec"]/1000, wait_ms=cost["cooperative_wait_usec"]/1000,
        screen_ms=cost["screening_usec"]/1000, completion_ms=cost["exhaustive_verification_usec"]/1000,
        reference_first_wall_ms=exact["wall"]/1000)


def run(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()) or args.repeats < 1:
        raise ValueError("Use a new output folder and a positive repeat count")
    for i, (name, stem, frame) in enumerate(TARGETS):
        path = out/f"{name}.fixture.json"
        path.write_text(json.dumps(load_case(name,stem,frame)))
        def trial(arm, tag, mode, *extra):
            r = read_trial([args.godot, "--headless", "--path", ".", "--log-file", str(out/"engine.log"),
                            "--script", "res://tools/benchmark_dupre_fixture.gd", "--", "--fixture="+str(path),
                            "--mode="+mode, "--completion=breadth", "--quiescence-bounds="+arm, *extra])
            (out/f"{name}.{arm}.{tag}.json").write_text(json.dumps(r))
            return r
        for rep in range(args.repeats):
            for arm in (("off","on") if (i+rep)%2==0 else ("on","off")):
                trial(arm, str(rep), "recorded", "--budget-ms=5000")
        for arm in ("on","off"):
            tail = trial(arm, "first", "tail", "--leaf-cap=off")
            print(name, arm, "first at",len(tail["trace"]), flush=True)
    (out/"summary.json").write_text(json.dumps(summarize_saved(out), indent=2))


def summarize_saved(out):
    results = []
    for name, _, _ in TARGETS:
        pair = {arm:json.loads((out/f"{name}.{arm}.first.json").read_text()) for arm in ("off","on")}
        check_reference_pair(pair["off"], pair["on"])
        for arm, tail in pair.items():
            trials = sorted(out.glob(f"{name}.{arm}.[0-9]*.json"))
            if not trials:
                raise ValueError("No timed trials: " + name)
            for path in trials:
                results.append(dict(case=name, arm=arm, repeat=int(path.stem.split(".")[-1]),
                                    **analyze(json.loads(path.read_text()), tail)))
    return results


def check_reference_pair(off, on):
    # Bounds may change leaf work, not the path to the first completed move.
    def reply_ids(r):
        return [(identity(x["root"]), x["piece"], key(x), x["forcing"]) for x in r["trace"]]
    if (off["legal"] != on["legal"] or off["selected"] != on["selected"]
            or off["first_exact"]["score"] != on["first_exact"]["score"] or reply_ids(off) != reply_ids(on)):
        raise ValueError("Bound setting changed first-exact evidence or traversal order")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--summarize", action="store_true", help="Validate and print an existing raw output directory")
    args = parser.parse_args()
    if args.summarize:
        print(json.dumps(summarize_saved(args.out), indent=2))
    elif args.godot:
        run(args)
    else:
        parser.error("supply --godot to run or --summarize to read an existing comparison")

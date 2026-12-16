"""M5 matched-depth action cost. From game root: --godot PATH --out NEW_DIR."""
import argparse
from pathlib import Path
from statistics import median

from run_dupre_depth_exam import run, read, sha, save, notation
from run_dupre_m4 import initialize, verify_inputs


CASES = {"cannon158": 4, "wraith42": 3}
WORK = ("depth", "nodes", "leaves", "resolutions", "cutoffs", "score", "line")


def signature(r):
    return sha([[{k: i[k] for k in WORK} for i in r["iterations"]],
                r["root_rows"], r["vetoes"], r["last_iteration_started"]])


def ledger(r):
    """Exclusive whole-search wall microseconds for these two settled fixtures only."""
    p = r["transition_profile"]
    t, c, m = p["spans"], p["calls"], p["core"]
    n = r["resolutions"]
    # Prove that subtraction of nested spans is valid for these fixtures.
    # No nested Socratic action, copy in a policy, or standalone root pass.
    assert sum(b["count"] for b in m["resolution_by_action_kind"].values()) == n
    assert c["resolve_total"] == c["primary_core"] == c["descriptor"] == n
    assert c.get("ability_validation", 0) + c["move_validation"] == n
    assert m["state_copy_count"] == n + c.get("choice_core", 0)
    assert c["search_legal"] == c["search_classify"] == c["search_sort"] == r["nodes"] - r["leaves"]
    assert m["silent_event_count"] == 0
    choices = ("promotion", "raise_dead", "movement_type_grant", "split", "engulf_release")
    assert sum(c.get(k, 0) for k in choices) == c.get("choice_core", 0)
    choice_policy = sum(t.get(k, 0) for k in choices)
    core_wall = t["primary_core"] + t.get("choice_core", 0)
    copy = m["state_copy_usec"]
    validation = t["move_validation"] + t.get("ability_validation", 0)
    parts = dict(legal_generation=t["search_legal"], classify=t["search_classify"],
                 sort=t["search_sort"], leaf=r["eval_us"], descriptor=t["descriptor"],
                 validate=validation, clone_pieces=t["clone_and_index_pieces"],
                 copy_other=copy-t["clone_and_index_pieces"], choice_policy=choice_policy,
                 turn_pass_probe=m["pass_probe_usec"], finish_other=t["finish_action"]-m["pass_probe_usec"],
                 apply_other=core_wall-validation-copy-t["finish_action"],
                 resolver_glue=t["resolve_total"]-core_wall-choice_policy-t["descriptor"])
    # Includes releasing child states, traversal, root setup, bookkeeping and
    # unassigned timer overhead. Not core resolution or a measured GC timer.
    parts["search_other"] = r["elapsed_us"]-sum(parts.values())
    assert min(parts.values()) >= 0 and sum(parts.values()) == r["elapsed_us"]
    return parts


def census(out, godot, report):
    for name, case in report["cases"].items():
        r = run(out, godot, name, "action-census", "cheap", "tactical", CASES[name], -1, -1, "--distance")
        assert r["status"]=="completed" and signature(r)==case["signature"]
        counts = r["action_census"]
        assert counts["batches"] == r["nodes"]-r["leaves"] and counts["listed"]>=r["resolutions"]
        case["census"] = dict(**counts, resolved=r["resolutions"], unvisited=counts["listed"]-r["resolutions"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    out = a.out.resolve()
    initialize(out, a.godot)
    verify_inputs(out)
    reference = read("tools/dupre_pv_order_results.json")
    build = read(out/"build.json")
    report = dict(build={k: build[k] for k in ("head", "inputs_sha256", "host", "godot")}, cases={})
    for name in CASES:
        pin = sha(read(out/(name+".json"))["position"])
        assert pin == reference["positions"][name]
        report["cases"][name] = dict(position_sha256=pin, pairs=[])
    for rep in range(3):
        for name in (list(reversed(CASES)) if rep%2 else CASES):
            case = report["cases"][name]
            pair = {}
            for arm in (("profile","base") if (rep+(name=="wraith42"))%2 else ("base","profile")):
                r = run(out, a.godot, name, "trial", "cheap", "tactical", CASES[name], -1, -1,
                        "--distance", *(["--profile-transitions"] if arm=="profile" else []))
                assert r["status"]=="completed" and r["depth"]==CASES[name] and not r["stop"]
                assert r["terminal_scoring"]=="distance" and not r["previous_line_first"]
                expected = reference["matched"][name]["base"]
                assert all(r[k]==expected[k] for k in ("value","resolutions","cutoffs"))
                assert r["line"][0]==expected["root"] and [notation(m) for m in r["line"]]==expected["pv"]
                key = signature(r)
                assert case.setdefault("signature",key)==key
                save(out/f"{name}.{rep}.{arm}.json",r)
                row = {k:r[k] for k in ("elapsed_us","resolutions","cutoffs","eval_us","ordering_us")}
                if arm=="profile":
                    row["exclusive_us"] = ledger(r)
                    row["profile"] = r["transition_profile"]
                else: assert "transition_profile" not in r
                pair[arm] = row
                print(name,rep,arm,round(r["elapsed_us"]/1e6,3),r["resolutions"],flush=True)
            case["pairs"].append(pair)
    for case in report["cases"].values():
        pairs = case["pairs"]
        case["paired_slowdown_pct"] = [round(100*(p["profile"]["elapsed_us"]/p["base"]["elapsed_us"]-1),2) for p in pairs]
        case["median_paired_slowdown_pct"] = median(case["paired_slowdown_pct"])
        total = sum(p["profile"]["elapsed_us"] for p in pairs)
        case["pooled_share_pct"] = {k:round(100*sum(p["profile"]["exclusive_us"][k] for p in pairs)/total,2)
                                    for k in pairs[0]["profile"]["exclusive_us"]}
    census(out, a.godot, report)
    save(out/"scorecard.json",report)


if __name__=="__main__":
    main()

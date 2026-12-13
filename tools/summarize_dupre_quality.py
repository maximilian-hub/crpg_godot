"""Join timed choices to untimed authoritative replies; print one CSV row per choice."""
import argparse
import csv
import json
import sys
from pathlib import Path

from review_dupre_matches import key


def square(coord):
    return "abcdefgh"[coord[1]] + str(8 - coord[0])


def notation(action):
    if not action:
        return ""
    return ("@" if action["kind"] else "") + square(action["from"]) + "-" + square(action["target"])


def summarize(trials, audits):
    rows = []
    for case in json.loads(Path("tools/dupre_quality_cases.json").read_text()):
        if case["use"] != "diagnostic":
            continue
        name = case["id"]
        audit_file = audits / f"{name}.audit.json"
        if not audit_file.exists():
            raise ValueError("Missing audit: " + name)
        audit = json.loads(audit_file.read_bytes())
        lookup = {key(r): r for r in audit["audit"]}
        for label in ("500", "2000", "5000", "20000", "full", "original"):
            file = trials / f"{name}.{label}.json"
            if not file.exists() and label == "original":
                continue
            r = json.loads(file.read_bytes())
            p = r["performance"]
            orig = r["limits"][:2]
            if (r["source"] != audit["source"] or r["source"] != {"record":case["record"], "frame":case["frame"]}
                    or set(lookup) != {key(a) for a in r["legal"]}
                    or r["book_enabled"] or p["backend"] != "classic_core" or not r["restored_rng"]
                    or label != "original" and orig != [(-1 if label == "full" else int(label)), -1]):
                raise ValueError(f"{name}/{label}: different position, search or limits")
            k = key(r["selected"])
            chosen, = [c for c in r["candidates"] if c["selected"]]
            a = lookup[k]
            if (key(chosen["action"]) != k or not p["unverified"] and
                    (chosen["status"] != "complete" or chosen["replies_evaluated"] != chosen["replies_available"])):
                raise ValueError(f"{name}/{label}: partial selection marked exact")
            unresolved = p["incomplete_root_candidates"] + p["invalid_root_candidates"]
            if unresolved:
                if p["invalid_root_candidates"]:
                    stop = "invalid branch"
                elif orig[1] >= 0 and p["evaluated_reply_count"] + r["cost"]["quiescence_node_count"] >= orig[1]:
                    stop = "work cap"
                elif orig[0] >= 0 and r["elapsed_usec"] >= orig[0] * 1000:
                    stop = "clock"
                else:
                    stop = "unresolved"
            else:
                stop = "resolved shortlist"
            rows.append(dict(case=name, budget=label, elapsed_s=round(r["elapsed_usec"]/1e6, 3),
                             move=notation(r["selected"]), status=p["selected_status"], stop=stop,
                             covered=p["covered_reply_count"], exact=p["exact_root_candidates"],
                             pruned=p["pruned_root_candidates"], refuted=p["refuted_root_candidates"],
                             incomplete=p["incomplete_root_candidates"], invalid=p["invalid_root_candidates"],
                             chosen_forcing=f'{chosen.get("forcing_replies_evaluated",0)}/{chosen.get("forcing_replies_total",0)}',
                             audited_replies=a["reply_count"], unsettled=a["unsettled"],
                             immediate_win=a["win"], allows_loss=a["loss"], hp_floor=a["floor"][0],
                             queens_floor=a["floor"][1], balance_floor=a["floor"][2], rooks_floor=a["floor"][3],
                             enemy_hp_ceiling=a["enemy_hp_ceiling"], worst_material_reply=notation(a["material_reply"]),
                             losing_reply=notation(a["losing_reply"])))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", type=Path)
    parser.add_argument("audits", type=Path)
    args = parser.parse_args()
    rows = summarize(args.trials, args.audits)
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)

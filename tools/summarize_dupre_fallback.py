"""Join *committed* deadline evidence to an independent, untimed authoritative replay."""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from review_dupre_fallback import identity, selected
from summarize_dupre_quality import notation


def join(trace, audit):
    if trace["source"] != audit["source"]:
        raise ValueError("Position mismatch")
    roots = trace["deadline_roots"]
    by_index = {r["index"]:r for r in roots}
    actual = {identity(r):r for r in audit["audit"]}
    stamped = {i:[] for i in by_index}
    if len(by_index) != len(roots) or len(actual) != len(audit["audit"]):
        raise ValueError("Ambiguous root identity")
    last = 0
    for e in trace["committed"]:
        i, t, reply = e["index"], e["usec"], identity(e["reply"])
        if t < last or (trace["fallback_usec"] >= 0 and t > trace["fallback_usec"]):
            raise ValueError("Out-of-order evidence")
        stamped[i].append((reply, t))
        last = t
    result = []
    for i, r in by_index.items():
        a = actual[identity(r["action"])]
        facts = {identity(s["reply"]):s for s in a["reply_facts"]}
        # E.g. a granted movement type can duplicate an ordinary action. Count
        # slots with multiplicity, but only attribute identical settled facts.
        legal_slots = Counter(identity(s["reply"]) for s in a["reply_facts"])
        used_slots = Counter(k for k, t in stamped[i])
        if (a["unsettled"] or len(stamped[i]) != r["covered"] or used_slots - legal_slots
                or any(s != facts[identity(s["reply"])] for s in a["reply_facts"])
                or len(a["reply_facts"]) != a["reply_count"] or r["total"] and r["total"] != a["reply_count"]):
            raise ValueError("Cannot reconcile completed search slots with the authoritative reply set")
        events = [(t, facts[k]) for k, t in stamped[i]]
        result.append((r, a, events))
    return result


def summarize(folder, ms):
    for fp in sorted(folder.glob(f"*.{ms}.trace.json")):
        name = fp.name.split(".")[0]
        def load(s):
            return json.loads((folder / f"{name}.{ms}.{s}.json").read_bytes())
        trace, plain = load("trace"), load("plain")
        chosen = identity(selected(trace))
        if trace["source"] != plain["source"] or trace["limits"] != plain["limits"]:
            raise ValueError("Unmatched settings")
        for r, a, events in join(trace, load("audit")):
            # Pick first committed representative of each actual minimum. Empty != unseen loss.
            def witness(index):
                harmful = [(t, s) for t,s in events if s["facts"][index] < a["before"][index]]
                if not harmful:
                    return ""
                t,s = min(harmful, key=lambda v:(v[1]["facts"][index], v[0]))
                return f'{notation(s["reply"])}:{s["facts"][index]}@{t/1e6:.3f}s'
            answer = a.get("material_answer", {})
            mat = a.get("material_reply", {})
            known = {identity(s["reply"]):t for t,s in reversed(events)}
            yield dict(case=name, ms=ms, plain=notation(plain["selected"]), trace=notation(trace["selected"]),
                       matched=identity(selected(plain)) == chosen, picked=identity(r["action"]) == chosen,
                       fallback=trace["performance"]["unverified"], move=notation(r["action"]), reason=r["reason"],
                       state=r["status"], risk=r["risk"], warning=round(r["known_loss"], 2),
                       coverage=f'{r["covered"]}/{r["total"]}', forcing=f'{r["forcing_done"]}/{r["forcing_total"]}',
                       hp=a["before"][0], hp_floor=a["floor"][0], enemy_hp=a["enemy_hp_before"],
                       enemy_after=a["enemy_hp_after"], enemy_ceiling=a["enemy_hp_ceiling"], allows_defeat=a["loss"],
                       balance=a["before"][2], after=a["after"][2], floor=a["floor"][2],
                       seen_hp=witness(0), seen_balance=witness(2), material_reply=notation(mat),
                       worst_at_s=round(known[identity(mat)]/1e6, 3) if mat and identity(mat) in known else "",
                       answer=notation(answer), recovered=answer.get("balance",""),
                       answer_wins=a.get("answer_wins",""), unsettled_answers=a.get("answer_unsettled",""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--ms", type=int, default=5000)
    args = ap.parse_args()
    rows = list(summarize(args.folder, args.ms))
    if not rows:
        ap.error("No matching trace results")
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)

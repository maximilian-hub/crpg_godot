"""Summarize review_dupre_matches.py results. Does not attribute causal blame."""
import argparse
import json
from pathlib import Path
from statistics import median

from review_dupre_matches import key


def describe(a):
    sq=lambda p: chr(97+int(p[1]))+str(8-int(p[0]))
    return "%s %s%s%s" % (a.get("piece_type",a.get("piece_id")),sq(a["from"]),
                           "*" if a["kind"] else "-",sq(a["target"]))


def summarize(folder):
    rows = []
    for f in sorted(folder.glob("*.fixture.json")):
        name = f.name.split(".")[0]
        load=lambda mode:[json.loads(p.read_text()) for p in sorted(folder.glob(f"{name}.{mode}.*.json"))]
        fixed,timed,diagnostics=map(load,["fixed","recorded","diagnostic"])
        if not diagnostics or len(fixed)!=2 or len(timed)!=3: continue
        diag=diagnostics[0]
        hist=json.loads(f.read_text())["expected_selected"]
        ranks={key(r["action"]):i for i,r in enumerate(diag["ranked"],1)}
        indices={key(r):i for i,r in enumerate(diag["shortlist"],1)}
        audits={key(r):r for r in diag["audit"] if "from" in r}
        selections=[]
        for a in [hist]+[r["selected"] for r in timed]:
            k=key(a)
            if any(s["identity"]==k for s in selections): continue
            audit=audits.get(k,{})
            selections.append(dict(move=describe(a),identity=k,rank=ranks.get(k),slot=indices.get(k),
                                   floor=audit.get("floor"),win=audit.get("win"),loss=audit.get("loss")))
        def fixed_signature(r):
            t=r["performance"]
            return (key(r["selected"]), t.get("refuted_root_candidates",0), *(t[k] for k in ("evaluated_reply_count","core_resolution_count","evaluation_count","state_copy_count","exact_root_candidates","incomplete_root_candidates","pruned_root_candidates","invalid_root_candidates")))
        rows.append(dict(name=name,historical=describe(hist),timed=[describe(x["selected"]) for x in timed],
                         verified=[not r["performance"]["unverified"] for r in timed],
                         replies=[r["performance"]["evaluated_reply_count"] for r in timed],
                         fixed_replies=fixed[0]["performance"]["evaluated_reply_count"],
                         fixed_ms=round(median(r["elapsed_usec"] for r in fixed)/1000),
                         fixed_repeat=fixed_signature(fixed[0])==fixed_signature(fixed[1]),
                         current_legal=all(r["historical_legal"] for r in fixed+timed),
                         audited=len(audits),options=selections))
    return rows


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    print(json.dumps(summarize(p.parse_args().folder),indent=2))

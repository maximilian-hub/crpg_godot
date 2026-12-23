"""Offline test of one quiet move preference. No assessment of long-term strength."""
from collections import Counter

from check_dupre_native import compare
from dupre_native_coverage import COVERAGE, OPENINGS, complete, notation, request, route_key
from dupre_native_exchange import EX, query, search_chunks
from dupre_native_quarterly import Q
from dupre_supplement import read, require, sha
from probe_dupre_native_exchange import scores

ROOT = Q.parent / "opening"


def choose(position, table):
    """Return incumbent and candidate. An upper bound never establishes a tie."""
    require(table and all(r["bound"] == "exact" for r in table), "Reopen every root")
    value = max(r["value"] for r in table)
    tied = [r["action"] for r in table if r["value"] == value]
    pieces = {p["id"]: p for p in position["pieces"]}
    occupied = {tuple(p["coordinate"]) for p in pieces.values()}

    def quiet(a):
        if a["kind"] != 0 or len(a["path"]) != 1 or "promotion" in a or tuple(a["target"]) in occupied:
            return False
        kind = pieces[a["piece_id"]]["type"]
        shift = abs(a["from"][1] - a["target"][1])
        return not ((kind == "pawn" and shift) or (kind.endswith("_king") and shift == 2))

    first = tied[0]
    if quiet(first):
        for a in tied:
            p = pieces[a["piece_id"]]
            back = 7 if p["color"] == "white" else 0
            if (p["type"] in ("knight", "bishop") and not p["has_moved"] and quiet(a)
                    and a["from"][0] == back and a["target"][0] != back):
                return first, a, len(tied)
    return first, first, len(tied)


def review(name, position, result, depth=5, longer=None):
    require(complete(result, 5), "Incomplete comparison " + name)
    first, candidate, count = choose(position, result["tables"][depth-1])
    compare(route_key(first), route_key(result["iterations"][depth-1]["line"][0]))
    row = dict(id=name, side=position["current_turn"], before=notation(first),
               after=notation(candidate), leaders=count)
    if longer is not None:
        best = max(longer.values())
        row.update(old_gap=best-longer[row["before"]], new_gap=best-longer[row["after"]])
    return row


def summarize(rows):
    changed = [r for r in rows if r["before"] != r["after"]]
    totals = dict(positions=len(rows), multiple=sum(r["leaders"] > 1 for r in rows),
                  changed=len(changed), sides=dict(Counter(r["side"] for r in rows)))
    if rows and "old_gap" in rows[0]:
        for key in ("old", "new"):
            gaps = [r[key+"_gap"] for r in rows]
            totals[key] = dict(hits=gaps.count(0), gap=sum(gaps))
        totals.update(gains=sum(r["new_gap"] < r["old_gap"] for r in changed),
                      losses=sum(r["new_gap"] > r["old_gap"] for r in changed),
                      lost_hits=sum(r["old_gap"] == 0 < r["new_gap"] for r in changed))
    return dict(totals=totals, changes=changed, decisions=sha(rows))


def experiment(children, results, boards, parents, mirrors, opened):
    archive = read(EX/"checks.json")["paired"]["children"]
    compare(archive["inputs"], sha([query(r["id"], r["position"], 0) for r in children]))
    compare(archive["reference"], sha(results))
    require(len(children) == len(results) == 63, "Missing control")
    panels = {}
    for d in (3, 4):
        rows = [review(t["id"], t["position"], r, d, scores(r["tables"][-1]))
                for t, r in zip(children, results)]
        prior = read(EX/"ties.json")["children"][str(d)]["rows"]
        compare([(r["id"], r["selected"], r["ties"], r["gap"]) for r in prior],
                [(r["id"], r["before"], r["leaders"], r["old_gap"]) for r in rows])
        panels[str(d)] = summarize(rows)
    keep = all(s["totals"]["old"]["gap"] > s["totals"]["new"]["gap"]
               and not s["totals"]["lost_hits"] for s in panels.values())
    inventory = read(COVERAGE/"checks.json")
    diagnostics = {}
    compare(len(OPENINGS), len(parents))
    for name, result in zip(OPENINGS, parents):
        compare(inventory["inventory"][name]["public"], sha(boards[name]))
        longer = {k: v[1] for k, v in inventory["openings"]["boards"][name]["roots"].items()}
        diagnostics[name] = review(name, boards[name], result, 5, longer)
    baseline = read(Q/"mirror.json")["games"]
    compare(sorted(baseline), sorted(g["id"] for g in mirrors))
    games = {}
    for g in mirrors:
        name = g["id"]
        ts = [request(v["id"], v["public"]) for v in g["decisions"]]
        compare(baseline[name]["inputs"], sha(ts))
        if baseline[name]["exact"]:
            compare(baseline[name]["exact"], sha(opened[name]))
        rows = [review(t["id"], t["position"], r) for t, r in zip(ts, opened[name])]
        compare([t["forecast"][0] for t in baseline[name]["turns"]], [r["before"] for r in rows])
        games[name] = summarize(rows)
    return dict(advance=keep, children=panels, parents=diagnostics, mirrors=games)


def reproduce(verified, exchange, worker):
    children = read(exchange/"opening_roots/grade.out")
    boards = read(verified/"boards.json")
    mirrors = read(worker/"openings/out.json")
    def exact(tasks):
        return search_chunks(verified/"checks", [dict(request(k, p), exact=True) for k, p in tasks])
    kids = exact([(v["id"], v["position"]) for v in children])
    parents = exact([(k, boards[k]) for k in OPENINGS])
    games = {g["id"]: exact([(v["id"], v["public"]) for v in g["decisions"]]) for g in mirrors}
    return experiment(children, kids, boards, parents, mirrors, games)


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("verified", "exchange", "worker"):
        parser.add_argument("--"+flag, type=Path, required=True)
    args = parser.parse_args()
    result = reproduce(args.verified, args.exchange, args.worker)
    compare(read(ROOT/"opening.json"), result)
    print("Opening comparison reproduced")

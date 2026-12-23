"""Public controls and authoritative move features for the opening study."""
from collections import Counter

from check_dupre_native import compare
from dupre_native_controls import position, unit
from dupre_native_coverage import COVERAGE, OPENINGS, complete, request, route_key
from dupre_native_depth import PROOF
from dupre_native_exchange import EX, query, search_chunks, sparse
from dupre_native_quarterly import Q
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_opening import ROOT as EARLIER
from run_dupre_native_search import group

ROOT = Q.parent/"mobility"
DESIGN = ROOT/"design.json"
ORACLE = "res://tools/dupre_native/mobility/oracle.gd"
KINGS = ("classic_king", "quarterly_initiative_king")
GUARDS = ("pin_white", "pin_black", "sparse30", "sparse59")


def starts():
    d = read(DESIGN)
    return [dict(id=k, king=king, side="white" if k.endswith("_w") else "black",
                 seed=d["seed"], opening=line, prepare=True)
            for king in KINGS for k, line in d[king].items()]


def guards():
    rows = []
    for side, other, home in (("white", "black", 7), ("black", "white", 0)):
        # The only screen on the first rank is Nb1 (Nb8 for Black). The
        # opposing king covers both exits. A pawn tempo lets the knight stay.
        direction = -1 if home else 1
        army = [unit("classic_king", side, home, 0), unit("knight", side, home, 1),
                unit("pawn", side, home+direction, 7), unit("rook", other, home, 7),
                unit("classic_king", other, home+2*direction, 1)]
        rows.append(dict(id="pin_"+side, position=position(side, sorted(army, key=lambda u: u["coordinate"]))))
    return rows + [r for r in sparse() if r["id"] in GUARDS]


def grants():
    # Both friendly knights can reach d5. One receives its own move type
    # again, and a stunned bishop is present. Only that duplicate disappears.
    army = [unit(KINGS[1], "white", 7, 4), unit("classic_king", "black", 0, 4),
            unit("knight", "white", 5, 2, granted_movement_types=["knight"]),
            unit("knight", "white", 5, 4), unit("bishop", "white", 6, 0, stunned=True, stun_timer=1)]
    return dict(id="grants", position=position("white", sorted(army, key=lambda u: u["coordinate"])))


def proof_sets(godot, out):
    samples = guards()
    answer = {}
    for tag, boards, horizon, script in (
        ("pins", samples[:2], 2, PROOF),
        ("sparse", samples[2:], 6, "res://tools/dupre_native/exchange/survival.gd"),
    ):
        tasks = [dict(r, win=False, horizons=[horizon]) for r in boards]
        for r in group(godot, out/tag, tasks, script):
            answer[r["id"]] = sorted(x["move"] for x in r["rows"] if x["proofs"] == [True])
    compare(dict(pin_white=["h2h3","h2h4"], pin_black=["h7h5","h7h6"],
                 sparse30=["c1c6"], sparse59=["a2a6","a2f2"]), answer)
    return answer


def earlier(quarterly, exchange, worker):
    children = read(exchange/"opening_roots/grade.out")
    lock = read(EX/"checks.json")["paired"]["children"]
    compare(lock["inputs"], sha([query(r["id"], r["position"], 0) for r in children]))
    boards = read(quarterly/"boards.json")
    archive = read(COVERAGE/"checks.json")
    for name in OPENINGS:
        compare(archive["inventory"][name]["public"], sha(boards[name]))
    groups = dict(children={r["id"]: r["position"] for r in children},
                  parents={name: boards[name] for name in OPENINGS})
    games = read(worker/"openings/out.json")
    for game in games:
        name = game["id"]
        tasks = [request(r["id"], r["public"]) for r in game["decisions"]]
        compare(read(Q/"mirror.json")["games"][name]["inputs"], sha(tasks))
        groups[name] = {t["id"]: t["position"] for t in tasks}
    compare([len(groups[k]) for k in ("children", "parents", *KINGS)], [63, 2, 16, 16])
    return groups


def excerpts(public):
    # Optional, public snapshots from the earlier review only. No match files.
    boards = read(public)
    compare(read(EARLIER/"protocol.json")["public_roots"], sha(boards))
    result, seen = {}, set()
    for name in sorted(boards, key=lambda k: tuple(map(int, k.split(".")))):
        if int(name.split(".")[1]) > 16:
            continue
        key = sha(boards[name])
        if key not in seen:
            result[name] = boards[name]
            seen.add(key)
    compare(len(result), 49)
    return result


def inputs(godot, out, quarterly, exchange, worker):
    rows = group(godot, out/"roots", starts(), ORACLE)
    fresh = {r["id"]: r["position"] for r in rows}
    compare(read(ROOT/"freeze.json"), dict(design=digest(DESIGN), roots=sha(rows)))
    groups = dict(fresh=fresh, **earlier(quarterly, exchange, worker),
                  guards={r["id"]: r["position"] for r in guards()})
    keys = [name for batch in groups.values() for name in batch]
    require(len(keys) == len(set(keys)), "Duplicate board names")
    # Ignore IDs, public random streams and turn number for duplicate screening.
    def layout(p):
        return sha([p["current_turn"], sorted((q["coordinate"], q["color"], q["type"]) for q in p["pieces"])])
    unique = {layout(p) for p in fresh.values()}
    previous = {layout(p) for k, batch in groups.items() if k != "fresh" for p in batch.values()}
    require(len(unique) == 28 and unique.isdisjoint(previous), "Repeated opening")
    save(out/"groups.json", groups)
    return groups


def probe(godot, out, groups, tag):
    tasks = [dict(id=k, position=p, children=name in ("fresh", *KINGS))
             for name, boards in groups.items() for k, p in boards.items()]
    rows = group(godot, out/tag, tasks+[grants()], ORACLE)
    test = rows.pop()
    # The knight on c3 has a2 occupied by its own stunned bishop.
    compare(test["start"], dict(count=15, routes=22))
    for t, row in zip(tasks, rows):
        compare(t["position"], row["position"], t["id"])
    return {row["id"]: row for row in rows}


def exact(exe, boards):
    tasks = [dict(request(k, p), exact=True) for k, p in boards.items()]
    results = search_chunks(exe, tasks, 4)
    for t, result in zip(tasks, results):
        require(complete(result, 5), "Incomplete root " + t["id"])
    return results


def identity(action):
    # The oracle generates one physical route. The search may additionally
    # attach the best promotion choice to the route. Such moves are ineligible.
    return route_key(action)[:-1]


def feature_map(row):
    data = {}
    for entry in row["moves"]:
        key = identity(entry["action"])
        if key in data:
            compare(data[key], entry)
        data[key] = entry
    return data


def choose(row, table):
    require(table and all(r["bound"] == "exact" for r in table), "Cannot infer equality from a bound")
    require(Counter(identity(r["action"]) for r in table) ==
            Counter(identity(m["action"]) for m in row["moves"]), "Legal routes changed " + row["id"])
    data = feature_map(row)
    score = max(r["value"] for r in table)
    tied = [r["action"] for r in table if r["value"] == score]
    first = tied[0]
    def mobility(a):
        return None if "promotion" in a else data[identity(a)].get("mobility")
    quiet = [a for a in tied if mobility(a) is not None]
    best = first
    if mobility(first) is not None and abs(score) < 900000:
        best = max(quiet, key=mobility)
    return dict(before=first, after=best, leaders=len(tied), quiet=len(quiet),
                start=row["start"]["count"], old_count=mobility(first), new_count=mobility(best))


def follow_tasks(groups, rows, decisions):
    tasks = []
    for name in ("fresh", *KINGS):
        for key in groups[name]:
            entry = decisions[key][5]
            if entry["before"] == entry["after"]:
                continue
            row = rows[key]
            for arm in ("before", "after"):
                board = feature_map(row)[identity(entry[arm])]["child"]
                require(board["current_turn"] != row["position"]["current_turn"], "Unexpected retained turn")
                tasks.append(request(key+"."+arm, board))
    return tasks


def decisions(rows, results):
    selected = {}
    for key, row in rows.items():
        r = results[key]
        require(complete(r, 5), "Incomplete " + key)
        selected[key] = {}
        for d in (3, 4, 5):
            choice = choose(row, r["tables"][d-1])
            compare(choice["before"], r["iterations"][d-1]["line"][0], key)
            selected[key][d] = choice
    return selected

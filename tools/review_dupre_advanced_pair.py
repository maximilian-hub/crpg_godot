"""Check a development pair after the Advanced recording replay. No ratings or annotation scores."""
import argparse
from collections import Counter
from pathlib import Path

from analyze_dupre_advanced_records import publish, recorded_source
from check_dupre_native import compare
from dupre_advanced_live import clean
from dupre_advanced_package import TESTED
from dupre_sandbox_starts import REPORT
from dupre_supplement import digest, read, require, sha
from review_dupre_advanced_records import select
from run_dupre_wraith_targets import integers

SIDES = ("white","black")


def fixture(p,reference):
    public = sha(clean(p))
    for name,value in reference["model"]["classic.classic"].items():
        if value==public: return name
    return ""


def examine(frames,game,reference):
    """Controller assignments can change between launch and the first action."""
    warnings = set()
    start = fixture(frames[0]["position"],reference)
    if not start: warnings.add("different_start")
    if game["edits"]: warnings.add("edited")
    active = set()
    assigned = set()
    seeds = set()
    times = []
    ordinary = []
    fallbacks = []
    over = []
    book = 0
    forced = 0
    n = 0
    expected = {}
    for f in frames[1:]:
        if f["kind"]=="edit": continue
        i = f["index"]
        cfg = f["context"]
        seed = cfg.get("seed")
        if type(seed) is int and seed>=0: seeds.add(seed)
        else: warnings.add("missing_seed")
        if cfg.get("ai_mode")!=1: warnings.add("outside_auto")
        sides = cfg.get("ai_sides",{})
        players = [s for s in SIDES if sides.get(s) is True]
        if len(players)==1 and sides.get(other(players[0])) is False:
            assigned.add(players[0])
        else:
            warnings.add("side_settings")
        if f["transition"]=="forced_pass":
            forced += 1
            continue
        row = game["turns"][str(i)]
        side,source = row["side"],row["source"]
        compare([f["action"]["color"],recorded_source(f),f["selections"]],[side,source,row["prompts"]])
        n += 1
        expected[str(i)] = row
        if source=="human":
            active.add(other(side))
            if sides.get(side) is not False: warnings.add("side_settings")
            continue
        if source not in ("worker","emergency"):
            warnings.add("other_cpu")
            continue
        active.add(side)
        if sides.get(side) is not True: warnings.add("side_settings")
        info = f["ai"]["native_preview"]
        if info.get("pace")!="maximum": warnings.add("pace")
        if info.get("book_enabled") is not True: warnings.add("advice_off")
        if f["ai"].get("performance",{}).get("budget_usec")!=7_000_000:
            warnings.add("budget")
        if source!="worker" or info.get("fallback"):
            fallbacks.append(i)
            warnings.add("fallback")
        if info["elapsed_us"]>7_000_000:
            over.append(i)
            warnings.add("over_seven")
        times.append(info["elapsed_us"])
        if info["book"].get("hit"): book += 1
        elif source=="worker" and info["depth"]>0 and not info["fallback"]:
            ordinary.append(i)

    compare(set(expected),set(game["turns"]))
    if not times: warnings.add("missing_player")
    if not any(v["source"]=="human" for v in expected.values()): warnings.add("no_manual_moves")
    if len(seeds)!=1: warnings.add("inconsistent_seed")
    if len(active)!=1 or active!=assigned: warnings.add("controller_switch")
    cpu = next(iter(active)) if len(active)==1 else ""
    for row in expected.values():
        for answer in row["prompts"]:
            owner = answer["owner"]
            automated = owner==cpu
            if (owner not in SIDES or answer.get("controller")!=("dupre_experimental" if automated else "human")
                    or (automated and answer.get("pace")!="maximum")):
                warnings.add("response_control")
    end = frames[-1]["position"]["battle"]
    compare(game["final"],end)
    outcome = "unfinished"
    if end["over"]:
        require(end["result"] in (*SIDES,"draw"),"Invalid game result")
        outcome = end["result"]
    return dict(start=start,advanced=cpu,seed=next(iter(seeds)) if len(seeds)==1 else None,actions=n,
                forced_passes=forced,result=outcome,book=book,searched=ordinary,decisions=len(times),
                total_us=sum(times),slowest_us=max(times,default=None),fallback=fallbacks,late=over,
                sources=dict(Counter(r["source"] for r in expected.values())),warnings=sorted(warnings))


def other(side):
    require(side in SIDES,"Unknown side")
    return "white" if side=="black" else "black"


def controls(rows):
    """Do not silently choose the best two of several games."""
    issues = set()
    if len(rows)!=2: issues.add("need_two_distinct_records")
    if {r["advanced"] for r in rows.values()}!=set(SIDES): issues.add("need_both_colors")
    seeds = {r["seed"] for r in rows.values()}
    if len(seeds)!=1 or None in seeds: issues.add("need_same_seed")
    if any(r["warnings"] for r in rows.values()): issues.add("see_game_warnings")
    complete = bool(rows) and all(r["result"]!="unfinished" for r in rows.values())
    searched = bool(rows) and all(r["searched"] for r in rows.values())
    return dict(same_conditions=not issues,completed=complete,search_in_each=searched,
                complete_development_pair=not issues and complete and searched,issues=sorted(issues))


def review(folder,paths):
    """Use only explicitly submitted reports, after both blind review and game replay."""
    paths = tuple(paths)
    replay = read(folder/"replay.json")
    original = read(folder/"exports.json")
    receipt = read(TESTED)
    stamps = read(REPORT)
    compare(digest(TESTED),stamps["release"])
    compare([original,original,receipt["release"],stamps["rules"]],
            [sha(sorted(digest(p) for p in paths)),replay["exports"],replay["release"],receipt["rules"]])
    official = read(folder/"played.json")
    compare([official["blind"],sha(read(folder/"blind.json")),receipt["release"]],
            [replay["blind"],replay["blind"],official["release"]])
    games = select(paths)
    compare(set(games),set(official["recordings"]))
    compare(set(games),set(replay["games"]))
    rows = {}
    for label,g in sorted(games.items()):
        frames = g["frames"]
        result = examine(frames,replay["games"][label],stamps)
        warnings = set(result["warnings"])
        for p in g["copies"]:
            record = integers(read(p))
            if record.get("provenance"): warnings.add("fork_or_study")
            for earlier,current in zip(record["frames"],frames):
                if earlier.get("context")!=current.get("context"):
                    warnings.add("conflicting_settings")
        result.update(warnings=sorted(warnings),copies=len(g["copies"]))
        rows[label] = result
    compare(original,sha(sorted(digest(p) for p in paths)))
    summary = controls(rows)
    record = dict(release=receipt["release"],exports=original,replay=digest(folder/"replay.json"),
                  script=digest(Path(__file__)),starts=digest(REPORT),games=rows,summary=summary)
    publish(folder/"color-swap.json",record)
    return record


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=Path)
    cli.add_argument("reports",nargs="+",type=Path)
    opts = cli.parse_args()
    checked = review(opts.out,opts.reports)
    for game in checked["games"].values(): print(game)
    print(checked["summary"])

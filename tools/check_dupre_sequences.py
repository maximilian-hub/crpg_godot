"""Verify uninterrupted opening choices and follow earlier disagreements in both games."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_development import engines
from check_dupre_book_games import groups, pressure, tally, track
from check_dupre_book_play import question, review
from check_dupre_native import compare
from check_dupre_pairs import balance
from dupre_match_safety import risks
from dupre_supplement import digest, read, require, save, sha
from play_dupre_development import ARCHIVE, ARMS, CHALLENGE, series
from review_dupre_development import SCREEN, certificates, prove, replay, score, search


def totals(rows):
    moves = list(rows)
    rook = [v for v in moves if v["rook"]]
    direct = [v for v in rook if not v["attacks"]]
    return dict(n=len(moves),minors=sum(v["development"] for v in moves),
                rook=len(rook),unpressed=len(direct),rook_back=sum(v["reversed"] for v in rook),
                quiet_back=sum(v["reversed"] for v in direct),repeat=sum(v["repeat_rook"] for v in moves),
                safe=sum(bool(v["risks"]["safe"]) for v in moves),hit=sum(v["hit"] for v in moves))


def panel(godot,engine,records,folder):
    games,rows,items = {},{},{}
    for label,g in records.items():
        report,turns = track(g)
        games[label] = report
        for i,(r,t) in enumerate(zip(report["rows"],turns),1):
            k = label+"/"+str(i)
            items[k] = t
            rows[k] = r
            p,u,target = t
            r.update(question=question(u,target)["id"] if u["actual"]=="worker" else "",
                     position=sha(p),after=sha(u["settled"]),submitted=sha(u["played"]),
                     mismatch=sum(v["expected"]!=v["actual"] for v in u["policy_checks"]))
    print("Inspecting",len(items),flush=True)
    with TemporaryDirectory(dir=folder) as tmp:
        here = Path(tmp)
        threats = pressure(godot,here,items)
        danger,guard = risks(godot,here,items)
        for k,r in rows.items(): r.update(attacks=threats[k],risks=danger[k])
        verified = review(godot,engine,here,items)
    metrics = {}
    for count in (4,8,16):
        block = [v for g in games.values() for v in g["rows"][:count]]
        for color in ("white","black","both"):
            metrics[str(count)+"/"+color] = totals(v for v in block if color in ("both",v["color"]))
    return dict(games=games,all=tally(list(games.values())),groups={k:tally(v) for k,v in groups(games)},
                prefixes=metrics,checks=verified,safety=guard,policy=sum(v["mismatch"] for v in rows.values()))


def saved_panel(godot,engine,records,out,label):
    mark = sha([digest(Path(__file__)),digest(engine/"checks"),records])
    path = out/(label+"-"+mark+".json")
    if not path.exists():
        result = panel(godot,engine,records,out)
        save(path,dict(header=mark,results=result,seal=sha(result)))
    bundle = read(path)
    compare([mark,sha(bundle["results"])],[bundle["header"],bundle["seal"]])
    print(label,bundle["results"]["prefixes"]["16/both"],flush=True)
    return bundle["results"]


def paired(a,b):
    count = 0
    together = True
    returned = []
    first = None
    compare([a[k] for k in ("white","black","pace","enabled","seed")],
            [b[k] for k in ("white","black","pace","enabled","seed")])
    for i,(u,v) in enumerate(zip(a["rows"],b["rows"]),1):
        if together:
            compare(u["position"],v["position"])
            if u["submitted"]!=v["submitted"]:
                first = dict(n=i,side=u["color"],moves=[u["move"],v["move"]],
                            hit=[u["hit"],v["hit"]],depth=[u["depth"],v["depth"]],
                            risk=[u["risks"],v["risks"]])
                together = False
            else:
                compare(u["after"],v["after"])
                count += 1
        if not together and u["after"]==v["after"]: returned.append(i)
    if first is None: compare(len(a["rows"]),len(b["rows"]))
    return dict(common=count,first=first,rejoined=returned,
                final=a["rows"][-1]["after"]==b["rows"][-1]["after"])


def explain(code,entry,games):
    """Track all earlier leads, even when the two new games diverged before the move."""
    _,label,n = code.split("/")
    reasons = []
    for arm in ARMS:
        rows = games[arm]["games"][label]["rows"]
        if int(n)>len(rows):
            reasons.append("ended")
            continue
        r = rows[int(n)-1]
        if r["question"]==entry["key"] and r["move"]==entry[arm]: reasons.append("same")
        elif r["position"]!=entry["position"]: reasons.append("different position")
        elif r["move"]==entry[arm]: reasons.append("same move")
        else: reasons.append("different decision")
    return dict(at=code,arms=reasons)


def earlier(games,reference):
    study = read(SCREEN)
    answers = read(CHALLENGE)
    compare(digest(SCREEN),answers["source"])
    matched = {}
    for k,entry in answers["comparisons"].items():
        if "bishop" not in entry or entry["bishop"]["move"]==entry["prior"]["move"]: continue
        samples = study["changed"][k]["samples"]
        case = dict(key=k,prior=entry["prior"]["move"],bishop=entry["bishop"]["move"],
                    difference=entry["bishop"]["change"][-1])
        seen = []
        for code in samples:
            if not code.startswith("sequence/"): continue
            _,label,n = code.split("/")
            old = reference[label]
            prev = old["turns"][int(n)-2]["settled"] if int(n)>1 else old["start"]
            seen.append(explain(code,dict(case,position=sha(prev)),games))
        matched[k] = dict(case,tracked=seen,history_only=not seen)
    compare(91,len(matched))
    return matched


def renew(godot,engine,records,stats,out):
    positions = {}
    for label,v in stats.items():
        for arm,games in records.items():
            end = games[label]["turns"][-1]["settled"]
            v.setdefault("ends",{})[arm] = dict(key=sha(end),balance=balance(end),winner=end["battle"]["result"])
            if not v["final"]: positions[sha(end)] = end
        if v["final"]: compare(v["ends"]["prior"],v["ends"]["bishop"])
    print("Renewing",len(positions),flush=True)
    lines,claims,short = {},{},{}
    results = search(engine,positions,[6,7],lines,claims,short)
    with TemporaryDirectory(dir=out) as tmp:
        here = Path(tmp)
        proofs = prove(godot,here/"trees",claims)
        forced = certificates(godot,here,short,{})
        (here/"audit").mkdir()
        checked = replay(godot,here/"audit",lines)
    for v in stats.values():
        if v["final"]: continue
        for u in v["ends"].values():
            u["white"] = [score(positions[u["key"]],"white",d,results) for d in (6,7)]
    return dict(positions=sha(positions),n=len(positions),questions=len(results),
                answers=sha(results),replay=checked,strategies=sha(proofs),direct=forced)


def check(godot,book,direct,trials,source,played,out):
    from time_dupre_book_games import CLOCK, play
    seal,records = series(book,direct,trials,played)
    original,reference = play(book,direct,source)
    compare(read(CLOCK)["seal"],sha(original))
    engines_by_arm = dict(prior=players(book)[0],bishop=engines(trials,book)["bishop"])
    out.mkdir(exist_ok=True)
    arms = {a:saved_panel(godot,engines_by_arm[a],records[a],out,a) for a in ARMS}
    paired_games = {k:paired(arms["prior"]["games"][k],arms["bishop"]["games"][k]) for k in reference}
    history = earlier(arms,reference)
    evidence = renew(godot,engines_by_arm["prior"],records,paired_games,out)
    compact = {}
    for a,v in arms.items():
        compact[a] = {k:r for k,r in v.items() if k!="games"}
        compact[a]["games"] = {k:dict(line=[x["move"] for x in g["rows"]],rows=sha(g["rows"]),
                     attacks=[i for i,x in enumerate(g["rows"],1) if not x["risks"]["safe"]],
                     reversing=[i for i,x in enumerate(g["rows"],1) if x["reversed"]],
                     rook=[i for i,x in enumerate(g["rows"],1) if x["rook"]],
                     pressure=[i for i,x in enumerate(g["rows"],1) if x["attacks"]],
                     developing=[i for i,x in enumerate(g["rows"],1) if x["development"]])
                     for k,g in v["games"].items()}
    save(out/ARCHIVE.name,dict(series=sha(seal),driver=digest(Path(__file__)),original=digest(CLOCK),
         comparisons=digest(CHALLENGE),arms=compact,paired=paired_games,history=history,renewal=evidence))
    print("First differences",Counter((r["first"] or {}).get("n") for r in paired_games.values()))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","trials","source","played","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    check(*(getattr(args,k).resolve() for k in keys))

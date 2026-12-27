"""Reconstruct Dupré opening games and grade every submitted action."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_play import note, review, safety, summary
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_pace import TARGETS
from dupre_repertoire import ROOT
from dupre_supplement import digest, require, save, sha
from run_dupre_wraith_targets import integers
from time_dupre_book_games import CLOCK, play

PRESSURE = ROOT/"pressure.gd"


def movement(m):
    return not m["kind"] and m["from"]!=m["target"]


def reversal(old,new):
    return (bool(old) and movement(old) and movement(new) and
            new["piece_id"]==old["piece_id"] and old["from"]==new["target"] and old["target"]==new["from"])


def track(game):
    """No family switch, random redraw on exit, unannounced prompt or depth credit."""
    rows,inputs = [],[]
    actors,latest = {},{}
    p = game["start"]
    home = {v["id"]:v for v in p["pieces"]}
    developed,rooks = set(),set()
    for t in game["turns"]:
        v = note(t)
        m = t["played"]
        side = m["color"]
        ident = m["piece_id"]
        piece, = (q for q in p["pieces"] if q["id"]==ident)
        compare([side,side,m["from"],game["pace"],game["enabled"]],
                [p["current_turn"],piece["color"],piece["coordinate"],t["details"]["pace"],t["details"]["book_enabled"]])
        compare(len(m["choices"]),len(v["answers"]))
        require(v["answers"]==sorted(v["answers"]) and all(a>=v["us"] for a in v["answers"]),"Choice order")
        old = actors.get(side)
        before,after = t["before"],t["after"]
        if old:
            compare([old["after"],old["random_after"]],[before,t["random_before"]])
        else:
            compare(["not_started","",0],[before["exit_reason"],before["family"],before["book_moves_played"]])
        b = t["details"]["book"]
        if not before["active"] and before["exit_reason"]!="not_started":
            compare([{},before,t["random_before"]],[b,after,t["random_after"]])
        if b:
            compare([before["book_moves_played"],after["family"]],[b["previous"],b["family"]])
        if v["matched"]:
            compare(v["proposed"],v["move"])
            require(v["hit"] or v["reason"]=="matched_by_search","Unreported match")
        if v["hit"]: compare(0,v["depth"])
        if after["active"]:
            compare(before["own_actions_played"]+1,after["own_actions_played"])
            require(after["family"] and after["book_moves_played"]<7,"Expired opening")
        is_move = movement(m)
        landed = is_move and any(h["id"]==ident and h["coordinate"]==m["target"] for h in t["settled"]["pieces"])
        minor = piece["type"] in ("bishop","knight")
        rook = piece["type"]=="rook" and is_move
        first = (landed and minor and ident not in developed and ident in home and
                 home[ident]["coordinate"]==m["from"] and home[ident]["type"]==piece["type"])
        occupied = any(h["coordinate"]==m["target"] for h in p["pieces"])
        v.update(color=side,piece=piece["type"],id=ident,exit=after["exit_reason"],count=after["book_moves_played"],
                 reversed=landed and reversal(latest.get(side),m),rook=rook,repeat_rook=rook and ident in rooks,
                 development=first,quiet=first and not occupied,contact=occupied and is_move)
        if first: developed.add(ident)
        if rook: rooks.add(ident)
        actors[side] = t
        latest[side] = m if landed else None
        inputs.append((p,t,TARGETS[game["pace"]]))
        rows.append(v)
        p = t["settled"]
    return dict({k:v for k,v in game.items() if k not in ("start","turns")},rows=rows,
                exits={k:v["after"]["exit_reason"] for k,v in actors.items()},
                winner=p["battle"]["result"]),inputs


def pressure(godot,out,tests):
    jobs = [dict(id=k,position=p,piece_id=t["played"]["piece_id"]) for k,(p,t,_) in tests.items()]
    result = {}
    for i in range(0,len(jobs),64):
        batch = group(godot,out/("pressure"+str(i)),jobs[i:i+64],resource(PRESSURE))
        for r in integers(batch):
            result[r["id"]] = r["attacks"]
    compare(list(tests),list(result))
    return result


def lines(games,cut):
    return dict(Counter(" ".join(r["move"] for r in g["rows"][:cut]) for g in games))


def tally(games):
    rows = [r for g in games for r in g["rows"]]
    hits = [r for r in rows if r["hit"]]
    matched = [r for r in rows if r["matched"]]
    n = summary(rows)
    return dict(n,games=len(games),four=lines(games,4),eight=lines(games,8),
                proposals=sum(bool(r["proposed"]) for r in rows),hits=len(hits),matched=len(matched),
                recovery=sum(r["recovery"] for r in matched),families=len({r["family"] for r in rows if r["family"]}),
                exits=dict(Counter(e for g in games for e in g["exits"].values())),
                reasons=dict(Counter(r["reason"] for r in rows if r["reason"])),shortcuts=summary(hits),
                shuffles=sum(r["reversed"] and r["rook"] for r in rows),
                retreats=sum(r["reversed"] and bool(r["attacks"]) for r in rows),
                damage=sum(r["risks"]["hp"]<0 for r in rows),defeat=sum(not r["risks"]["safe"] for r in rows),
                hit_damage=sum(r["risks"]["hp"]<0 for r in hits),
                prompts=sum(len(r["answers"]) for r in rows),late_answers=sum(t>7000000 for r in rows for t in r["answers"]),
                **{k:sum(r[k] for r in rows) for k in ("development","quiet","rook","repeat_rook","reversed")})


def groups(games):
    paired = [g for g in games.values() if g["group"]=="paired"]
    for pace in ("balanced","maximum"):
        for enabled in (True,False):
            yield pace+("-on" if enabled else "-off"),[g for g in paired if g["pace"]==pace and g["enabled"]==enabled]
    for side in ("classic","quarterly_initiative"):
        yield side,[g for g in games.values() if g["group"] in ("paired","extra") and g["white"]==side
                    and g["pace"]=="balanced" and g["enabled"]]
    yield "mixed",[g for g in games.values() if g["group"]=="mixed"]


def grade(godot,book,direct,source,out):
    engine,_,build = players(book)
    header,records = play(book,direct,source)
    out.mkdir()
    games,checks,rows = {},{},{}
    for k,g in records.items():
        item,data = track(g)
        games[k] = item
        for i,(r,t) in enumerate(zip(item["rows"],data)):
            label = k+"/"+str(i+1)
            rows[label] = r
            checks[label] = t
    print("Independent verification",len(games),len(checks),flush=True)
    attacks = pressure(godot,out,checks)
    facts,safe = safety(godot,out,checks)
    for k,v in rows.items():
        v.update(attacks=attacks[k],risks=facts[k])
    stats = {k:tally(items) for k,items in groups(games)}
    total = tally(list(games.values()))
    print("Before fixed-work review",total["n"],total["defeat"],total["late"],safe,flush=True)
    checked = review(godot,engine,out,checks)
    return dict(player=build,mechanics=digest(PRESSURE),verifier=digest(Path(__file__)),
                study=header["study"],driver=header["script"],inputs=header["shared"],seal=sha(header),
                results=games,summary=stats,safety=safe,verified=checked)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","direct","source","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    result = grade(*(getattr(args,k).resolve() for k in keys))
    save(args.out/CLOCK.name,result)
    print("Verified",result["verified"])

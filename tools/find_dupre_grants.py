"""Prove single-solution Quarterly choices without using either player's forecasts."""
import argparse
from collections import Counter
from pathlib import Path
from random import Random

from build_dupre_engine import ROOT as ENGINE
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_native_controls import position, unit
from dupre_native_coverage import notation, route_key
from dupre_proofs import checked, goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from find_dupre_plans import opposite, screen
from review_dupre_transfer import SCRIPT
from run_dupre_wraith_targets import integers

ROOT = ENGINE/"grants"
POLICY = ROOT/"protocol.json"
ARCHIVE = ROOT/"selection.json"
PANEL = ROOT/"positions.json"
OPTIONS = ["pawn","knight","bishop","rook"]


def compose():
    spec = read(POLICY)
    rng = Random(spec["seed"])
    result = {}
    for i in range(spec["positions"]):
        us = "black" if i%2 else "white"
        them = opposite(us)
        cells = [(r,c) for r in range(8) for c in range(8)]
        def pick(options):
            sq = rng.choice(options)
            cells.remove(sq)
            return sq
        rim = pick([sq for sq in cells if 0 in sq or 7 in sq])
        close = pick([sq for sq in cells if 2<=max(abs(a-b) for a,b in zip(rim,sq))<=4])
        pieces = [unit("classic_king",them,*rim,has_moved=True),
                  unit("quarterly_initiative_king",us,*close,max_hp=4,current_hp=4,has_moved=True)]
        for kind in rng.sample(["knight","bishop","rook"],2):
            pieces.append(unit(kind,us,*pick(cells),has_moved=True))
        kind = rng.choice(["pawn","knight"])
        cell = pick([sq for sq in cells if kind!="pawn" or sq[0] not in (0,7)])
        pieces.append(unit(kind,them,*cell,has_moved=True))
        p = position(us,sorted(pieces,key=lambda u:u["coordinate"]))
        p["global_turn_number"] = 4 if (i//2)%2==0 else 3
        result[f"choice.{i}"] = p
    compare(len(result),len({sha(p) for p in result.values()}))
    return result


def candidate(t):
    # No pawn on the attacking side. Two successive positive tokens
    # suggest a grant or retained turn. The Godot enumeration decides.
    path = t["force"]["tokens"]
    return len(path)>1 and path[0]>0 and path[1]>0


def options(row,first):
    i,j = first["tokens"][:2]
    goal = row["actions"][i-1]
    if not goal.get("policy"): return None
    compare(OPTIONS,[step["answer"] for step in goal["options"]])
    move,choice = goal["move"],goal["options"][j-1]["answer"]
    all_moves = {}
    for action in row["actions"]:
        primary = notation(action["move"])
        if action.get("policy"):
            compare(OPTIONS,[step["answer"] for step in action["options"]])
        else: compare([""],[step["answer"] for step in action["options"]])
        for option in action["options"]:
            token = primary+("/"+option["answer"] if option["answer"] else "")
            require(token not in all_moves,"Unexpected duplicate on a new ungranted board")
            all_moves[token] = option["position"]
    name = notation(move)+"/"+choice
    return dict(move=move,choice=choice,name=name,policy=goal["policy"],
                commands=len(all_moves),states=sha(all_moves)),all_moves


def test_position(finder,tag,p,d,t,expanded,limit):
    goal_info,all_moves = expanded
    us = p["current_turn"]
    them = opposite(us)
    tests = {tag+"/force":goal(p,us,True,d,limit=limit),
             tag+"/survive":goal(p,them,False,d-1,limit=limit)}
    answers = {tag+"/"+key:t[key] for key in ("force","survive")}
    for key,q in all_moves.items():
        # Prove the chosen answer as well as every competing option.
        achieve = key==goal_info["name"]
        tests[tag+"/"+key] = goal(q,us if achieve else them,achieve,d-1,limit=limit)
    answers.update(propose(finder,{k:v for k,v in tests.items() if k not in answers}))
    return tests,answers


def choose(godot,finder,out):
    out.mkdir()
    spec = read(POLICY)
    boards = compose()
    data,items,tests,proofs = {},{},{},{}
    for d,limit in zip(spec["depths"],spec["work"]):
        report,proposals = screen(finder,boards,d,limit)
        suspected = [k for k,t in proposals.items() if candidate(t)]
        print(d,len(proposals),"pairs",len(suspected),"possible grants",flush=True)
        jobs = [dict(id=k,position=boards[k]) for k in suspected]
        results = integers(group(godot,out/str(d),jobs,resource(SCRIPT))) if jobs else []
        compare(suspected,[r["id"] for r in results])
        counts = Counter()
        log = {}
        for row in results:
            k = row["id"]
            p,t = boards[k],proposals[k]
            side = p["current_turn"]
            if counts[side]>=spec["per_color"]:
                log[k] = "quota"
                continue
            expanded = options(row,t["force"])
            if not expanded:
                log[k] = "no grant"
                continue
            questions,answers = test_position(finder,k,p,d,t,expanded,limit)
            stats = dict(Counter(a["status"] for a in answers.values()))
            passed = set(stats)=={"candidate"}
            log[k] = dict(results=stats,answers=sha(answers),selected=passed)
            if not passed: continue
            require(k not in items,"Repeated study")
            counts[side] += 1
            items[k] = dict(position=p,depth=d,**expanded[0])
            tests.update(questions)
            proofs.update(answers)
        data[str(d)] = dict(screen=report,log=log,selected=dict(counts))
        print("selected",dict(counts),flush=True)
    results = verified(godot,out/"independent",tests,proofs) if tests else {}
    for k,r in items.items():
        attack = results[k+"/force"]["summary"]
        first, = attack["roots"]
        compare(route_key(r["move"]),route_key(first["action"]))
        compare(r["depth"],attack["latest"])
        compare(r["choice"],OPTIONS[results[k+"/force"]["tokens"][1]-1])
        compare(r["depth"]-1,results[k+"/survive"]["summary"]["latest"])
    report = dict(protocol=digest(POLICY),oracle=digest(SCRIPT),script=digest(Path(__file__)),
                  finder=checked(finder)["binary"],inputs=sha(boards),screens=data,
                  positions=sha(items),proofs=results)
    save(out/PANEL.name,items)
    save(out/ARCHIVE.name,report)
    print(len(results),"verified trees",[(k,t["depth"],t["name"],t["policy"]) for k,t in items.items()])


def selected():
    data,items = read(ARCHIVE),read(PANEL)
    compare([digest(POLICY),digest(SCRIPT),digest(Path(__file__)),sha(compose()),sha(items)],
            [data[k] for k in ("protocol","oracle","script","inputs","positions")])
    for k,r in items.items():
        tests = {tag.split("/",1)[1]:t for tag,t in data["proofs"].items() if tag.startswith(k+"/")}
        compare(r["commands"]+2,len(tests))
        compare({r["name"],"force"},{tag for tag,t in tests.items() if t["win"]})
        for name,t in tests.items():
            d = r["depth"]-int(name!="force")
            side = r["position"]["current_turn"]
            compare([side if t["win"] else opposite(side),d],[t["side"],t["depth"]])
            if name in ("force","survive"): compare(sha(r["position"]),t["board"])
            require(t["summary"]["leaves"] and t["summary"]["latest"]<=d,"Missing branches")
    return items


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","finder","out"): parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    choose(args.godot.resolve(),args.finder.resolve(),args.out.resolve())

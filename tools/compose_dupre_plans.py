"""Construct a small reproducible set of planning problems with verified exact horizons."""
import argparse
from pathlib import Path
from random import Random

from dupre_native_controls import position, unit
from dupre_native_slime import cargo
from dupre_proofs import checked
from dupre_supplement import digest, read, require, save, sha
from find_dupre_plans import ROOT, certify, opposite, screen

PROTOCOL = ROOT/"generated.json"
ARCHIVE = ROOT/"generated-selection.json"
PANEL = ROOT/"generated-positions.json"
HP = dict(classic=1,minotaur=4,cannon=5,arakne=2,necromancer=2,wraith=4,quarterly_initiative=4,slime=5)


def compose():
    spec = read(PROTOCOL)
    sets = {}
    for i,(name,army) in enumerate(spec["families"].items()):
        group = {}
        rng = Random(spec["seed"]+i)
        for j in range(spec["positions"]):
            side = "white" if (i+j)%2==0 else "black"
            enemy = opposite(side)
            king,*extra = army
            squares = [(r,c) for r in range(8) for c in range(8)]
            def pick(choices):
                cell = rng.choice(choices)
                squares.remove(cell)
                return cell
            edge = pick([cell for cell in squares if set(cell)&{0,7}])
            near = pick([cell for cell in squares if 2<=max(abs(a-b) for a,b in zip(cell,edge))<=4])
            label = name+"."+str(j)
            extra_fields = {"custom":{"scheduled_arc_cooldown":4}} if king=="cannon" else {}
            if king=="slime": extra_fields = {"custom":cargo()}
            pieces = [unit("classic_king",enemy,*edge,has_moved=True),
                      unit(king+"_king",side,*near,max_hp=HP[king],current_hp=HP[king],has_moved=True,**extra_fields)]
            for kind in extra: pieces.append(unit(kind,side,*pick(squares),has_moved=True))
            piece = "pawn" if j%4<2 else "knight"
            cell = pick([x for x in squares if piece!="pawn" or 1<=x[0]<=6])
            pieces.append(unit(piece,enemy,*cell,has_moved=True))
            p = position(side,sorted(pieces,key=lambda u:u["coordinate"]))
            if king=="quarterly_initiative": p["global_turn_number"] = 4 if side=="white" else 3
            group[label] = p
        sets[name] = group
    return sets


def cost(found):
    return sum(max(1,-v) for t in found.values() for v in t["tokens"])


def choose(godot,finder,out):
    out.mkdir()
    spec = read(PROTOCOL)
    build = checked(finder)
    sets = compose()
    all_boards = {k:p for group in sets.values() for k,p in group.items()}
    require(len(all_boards)==len({sha(p) for p in all_boards.values()}),"Repeated board")
    selected,measurements = {},{}
    for name,boards in sets.items():
        earlier = set()
        for horizon,limit in zip(spec["horizons"],spec["work"]):
            panel = {k:p for k,p in boards.items() if k not in earlier}
            found = {}
            attempts = []
            chosen = None
            for i in range(0,len(panel),4):
                batch = dict(list(panel.items())[i:i+4])
                recap,matches = screen(finder,batch,horizon,limit)
                attempts.append(recap)
                earlier.update(matches)
                found.update({k:cost(r) for k,r in matches.items()})
                chosen = next((k for k in matches if found[k]<=spec["max_steps"]),None)
                if chosen:
                    selected[chosen] = dict(matches[chosen],depth=horizon,group=name)
                    break
            idx = name+"/"+str(horizon)
            measurements[idx] = dict(attempts=attempts,found=found,chosen=chosen)
            print(idx,len(attempts),chosen,found.get(chosen),flush=True)
        save(out/(name+".json"),dict(selected={k:v for k,v in selected.items() if v["group"]==name}))
    proofs = certify(godot,out/"truth",selected,all_boards)
    panel = {k:dict(position=all_boards[k],depth=r["depth"],group=r["group"]) for k,r in selected.items()}
    report = dict(script=digest(Path(__file__)),protocol=digest(PROTOCOL),finder=build,
                  screen=digest(Path("tools/find_dupre_plans.py")),boards=sha(all_boards),
                  reports=measurements,positions=sha(panel),proofs=proofs)
    save(out/PANEL.name,panel)
    save(out/ARCHIVE.name,report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","finder","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print(len(choose(*(getattr(args,k).resolve() for k in keys))["proofs"]))

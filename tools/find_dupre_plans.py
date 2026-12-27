"""Select independently solved public positions. No access to player choices or recommendations."""
import argparse
from collections import Counter
from pathlib import Path

from build_dupre_engine import ROOT as ENGINE
from check_dupre_native import compare
from dupre_proofs import checked, goal, propose, verified
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_deeper_transfer import inputs

ROOT = ENGINE/"transfer"
PROTOCOL = ROOT/"public.json"
SELECTION = ROOT/"public-selection.json"
PANEL = ROOT/"public-positions.json"


def opposite(side):
    return {"white":"black","black":"white"}[side]


def screen(finder,boards,horizon,limit):
    def ask(win,keys):
        jobs = {}
        for k in keys:
            p = boards[k]
            actor = p["current_turn"]
            jobs[k] = goal(p,actor if win else opposite(actor),win,horizon-int(not win),limit=limit)
        if not jobs: return {},{}
        answers = propose(finder,jobs)
        return jobs,answers
    attacks,first = ask(True,boards)
    defenses,second = ask(False,[k for k,r in first.items() if r["status"]=="candidate"])
    matches = {k:dict(force=first[k],survive=r) for k,r in second.items() if r["status"]=="candidate"}
    def report(rows):
        return dict(count=len(rows),work=sum(r["work"] for r in rows.values()),
                    results=dict(Counter(r["status"] for r in rows.values())),raw=sha(rows))
    return dict(boards=sha(boards),attack=report(first),defense=report(second),count=len(matches)),matches


def certify(godot,out,selected,boards):
    jobs,answers = {},{}
    for k,r in selected.items():
        p = boards[k]
        for kind in ("force","survive"):
            name = k+"/"+kind
            win = kind=="force"
            side = p["current_turn"] if win else opposite(p["current_turn"])
            jobs[name] = goal(p,side,win,r["depth"]-int(not win))
            answers[name] = r[kind]
    return verified(godot,out,jobs,answers) if jobs else {}


def select(finder,godot,public,out):
    out.mkdir()
    spec = read(PROTOCOL)
    ps,games = inputs(public)
    build = checked(finder)
    report,used,selected = {},set(),{}
    for depth,pieces,limit in zip(spec["horizons"],spec["pieces"],spec["limits"]):
        boards = {k:p for k,p in ps.items() if k not in used and len(p["pieces"])<=pieces}
        result,matches = screen(finder,boards,depth,limit)
        used.update(matches)
        report[str(depth)] = result
        result["candidates"] = {}
        for group,order in games.items():
            ordered = [k for k in order if k in matches]
            result["candidates"][group] = ordered
            if ordered:
                k = ordered[0]
                selected[k] = dict(matches[k],depth=depth,group=group)
        print(depth,result["count"],len(boards),result["attack"]["results"],result["defense"]["results"],flush=True)
        save(out/("depth"+str(depth)+".json"),dict(reports=report,selected=selected))
    review = certify(godot,out/"truth",selected,ps)
    data = {k:dict(position=ps[k],depth=r["depth"],group=r["group"]) for k,r in selected.items()}
    save(out/PANEL.name,data)
    summary = dict(protocol=digest(PROTOCOL),script=digest(Path(__file__)),finder=build,
                 inputs=sha(ps),reports=report,positions=sha(data),proofs=review)
    save(out/SELECTION.name,summary)
    return summary


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("finder","godot","public","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    print("Proofs",len(select(*(getattr(args,k).resolve() for k in keys))["proofs"]))

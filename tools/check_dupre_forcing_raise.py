"""Audit the discovered queen capture and both owners' placements from the public snapshot."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_resistance import layout
from check_dupre_native import compare
import check_dupre_raise as survey
from dupre_advanced_package import CACHE,TESTED
from dupre_advanced_replay import POLICY,advance
import dupre_forcing as force
from dupre_grants import name
from dupre_proofs import goal
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,require,sha
import review_dupre_advanced_defenses as defense
from time_dupre_advanced_regular import stamp

BOARD = force.ROOT/"necromancer.json"
PLAN = force.ROOT/"response.json"
MATCH = force.ROOT/"games-checked.json"


def cases():
    data,checked = read(BOARD),read(MATCH)
    event, = [v for v in checked["events"].values() if v["tag"]==data["game"] and v["index"]==data["index"]]
    compare(["games",data["series"],False,"advanced",113,7,3,"@e2h6","h8g7",sha(data["before"])],
            [data["series"],checked["series"],checked["reset"],*(event[k] for k in
             ("player","index","depth","steps","played","first","board"))])
    for b in ("before","after"): compare(data[b],force.clean(data[b]))
    a = data["attack"]
    compare([checked["proofs"][event["board"]]["action"],name(data["played"]),[]],
            [{k:v for k,v in a.items() if k not in ("color","piece_type")},event["played"],data["played"]["choices"]])
    actual = dict(id="white",position=data["before"],move=a)
    return [actual,dict(survey.flip(actual),id="black")]


def program():
    controller = (CACHE/read(TESTED)["release"]/"ordered/guard.gd").resolve()
    src = survey.CHOICES.read_text()
    src = substitute(src,"raise/placement.gd","raise/response.gd")
    src = substitute(src,"Survey.choices(s,ch)","Survey.survey(s,ch)")
    src = substitute(src,"var player := ChessCpuPlayer.new()","var player := Guard.new()")
    return src+'\nconst Guard := preload("'+str(controller)+'")\n'


def classify(tree,side,answers):
    root = tree["state"]["choice"]
    compare([survey.other(side),"raise_dead",5],[root["owner"],root["kind"],len(survey.options(tree))])
    result = {}
    for i,c in enumerate(tree["children"]):
        rival = survey.notation(survey.options(tree)[i])
        ch = c["state"]["choice"]
        compare([side,"raise_dead",4],[ch["owner"],ch["kind"],len(survey.options(c))])
        own = survey.notation(c["live"])
        moves = {}
        for j,v in enumerate(c["children"]):
            pick = survey.notation(survey.options(c)[j])
            r = answers[side+" "+survey.trace(tree,(i,j))]
            compare([sha(v["position"]),2,side],[r["board"],r["depth"],r["target"]])
            require(r["status"] in ("won","survives"),"Incomplete analysis")
            moves[pick] = r["status"]=="won"
        best = sorted(m for m,won in moves.items() if won)
        result[rival] = dict(live=own,keeps=moves[own],wins=best)
    return result


def check(godot,out,finder,resist):
    version = force.build(godot,out)
    compare(version,{k:read(force.ROOT/"controls.json")[k] for k in version})
    data = read(BOARD)
    tests = cases()
    direct = {case["id"]:goal(case["position"],case["id"],True,3,limit=read(PLAN)["work"]) for case in tests}
    results = force.probe(out/"probe",direct)
    compare(results,force.probe(out/"sanitized",direct))
    verified = force.certify(godot,out,direct,results)
    compare(set(direct),set(verified))
    for v in tests:
        r = verified[v["id"]]
        compare([name(v["move"]),3],[r["first"],r["latest"]])
        r.update(work=results[v["id"]]["work"])
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        m = {k:v for k,v in data["played"].items() if k not in ("next","winner","choices","color")}
        original, = advance(godot,folder/"actual",[dict(id="actual",position=data["before"],moves=[m],cost=50)])
        compare(data["after"],original["position"])
        observer = folder/"placement.gd"
        observer.write_text(program())
        trees = survey.expand(godot,folder,tests,str(observer))
        live = survey.model(godot,folder,tests,trees,str(observer))
        for node in survey.pending(trees).values():
            compare(node["rescue"]["best"],node["live"])
        follow = {"actual":goal(data["after"],"white",True,2)}
        for label,tree in trees.items():
            for path,node in survey.walk(tree):
                if "position" in node:
                    follow[label+" "+survey.trace(tree,path)] = goal(node["position"],label,True,2)
        compare(41,len(follow))
        facts,total = defense.resolve(godot,resist,folder,follow)
    compare("survives",facts["actual"]["status"])
    findings = {}
    for side,tree in trees.items():
        findings[side] = dict(first=survey.notation(tree["live"]),placements=classify(tree,side,facts))
        print(side,verified[side]["work"],findings[side],flush=True)
    evidence = dict(version,positions=digest(BOARD),protocol=digest(PLAN),games=digest(MATCH),
                    review=digest(Path(__file__)),verifier=layout(finder,resist)["version"],
                    choices=digest(survey.CHOICES),policy=digest(POLICY),questions=sha(follow),direct=verified,
                    live=live,after=facts,totals=dict(total),decisions=findings)
    stamp(out/"response-checked.json",evidence,True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out","finder","resist"):
        cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    check(args.godot,args.out,args.finder,args.resist)

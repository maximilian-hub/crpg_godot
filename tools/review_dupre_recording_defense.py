"""Test every disputed move in the seven public histories against fresh opposing searches."""
from pathlib import Path

from build_dupre_book import players
from check_dupre_book_history import REPORT as GAMES, RECORDS, play
from check_dupre_native import compare
from dupre_book_defenses import renew, variations
from dupre_book_play import args_of, arguments
from dupre_grants import replay
from dupre_repertoire import ROOT
from dupre_supplement import digest, move as executed, read, require, save, sha

PLAN = ROOT/"recording-defense.json"
REPORT = ROOT/"recording-resistance.json"


def select(header,games,exam):
    data = read(GAMES)
    compare(data["header"],header)
    spec = read(PLAN)
    compare([[5,6,7],[6,7]],[spec["horizons"],spec["renew"]])
    matchups,positions = {},{}
    for label,key,_,_ in exam:
        p,t,_ = games[label]
        # A primary selection can be followed by a mandatory choice.
        # Identify the complete observed turn, including its response.
        move = executed(t["played"])
        compare(data["cases"][label]["move"],move)
        compare(["white",t["public"]["random_states"]],[t["settled"]["current_turn"],t["settled"]["random_states"]])
        compare(p,dict(t["public"],random_states=p["random_states"]))
        compare(matchups.setdefault(key,{}).setdefault(label.split("/")[0],move),move)
        label = key+"/"+move
        compare(positions.setdefault(label,t["settled"]),t["settled"])
    cases = {k:v for k,v in matchups.items() if len(set(v.values()))>1}
    require(set(spec["must_keep"])<=set(cases),"Lost a disputed decision")
    rows = [dict(id=k,position=p) for k,p in positions.items() if k.split("/")[0] in cases]
    compare([194,18,66],[len(exam),len(cases),len(rows)])
    return cases,rows


def grade(responses,renewed):
    scores = {}
    for label,defenses in responses.items():
        prior = {}
        for move,t in defenses.items():
            t["fresh"] = renewed[t["code"]]
            for d,view in t["seen"].items():
                compare(move,view["move"])
                prior[d] = -view["score"]
                if d=="7": compare(prior[d],t["fresh"]["6"]["score"])
        compare({"5","6","7"},set(prior))
        compare(prior["7"],min(t["fresh"]["6"]["score"] for t in defenses.values()))
        challenge = min(t["fresh"]["7"]["score"] for t in defenses.values())
        k,move = label.split("/",1)
        scores.setdefault(k,{})[move] = [prior["5"],prior["6"],prior["7"],challenge]
    return scores


def differences(cases,scores):
    compare(set(cases),set(scores))
    result = {}
    for k,picks in cases.items():
        compare(set(picks.values()),set(scores[k]))
        control = scores[k][picks["off"]]
        result[k] = {label:[x-y for x,y in zip(scores[k][move],control)] for label,move in picks.items()}
    return result


def review(godot,base,package,book,direct,source,public,records,history,out):
    header,games,exam,_ = play(None,base,package,book,direct,source,public,records,history)
    cases,rows = select(header,games,exam)
    engine,_,version = players(book)
    out.mkdir()
    lines = {}
    paths,responses = variations(engine,rows,lines)
    print("Renew",len(paths),"defenses",flush=True)
    renewed = renew(godot,out,engine,paths,lines)
    scores = grade(responses,renewed)
    (out/"audit").mkdir()
    evidence = replay(godot,out/"audit",lines)
    return dict(player=version,plan=digest(PLAN),script=digest(Path(__file__)),input=digest(GAMES),
                method=digest(Path("tools/dupre_book_defenses.py")),positions=sha(rows),choices=cases,
                defenses=responses,scores=scores,change=differences(cases,scores),replies=len(paths),replay=evidence)


if __name__=="__main__":
    parser = arguments(__doc__)
    for k in ("source","public","history"): parser.add_argument("--"+k,required=True,type=Path)
    parser.add_argument("--records",type=Path,default=RECORDS)
    args = parser.parse_args()
    godot,base,package,book,direct,out = args_of(args)
    result = review(godot,base,package,book,direct,args.source.resolve(),args.public.resolve(),
                    args.records.resolve(),args.history.resolve(),out)
    save(out/REPORT.name,result)
    print("Tested",result["replies"],"defenses",result["replay"])

"""Play the verified alternative to a tempting rook capture on move 49."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_forcing_example import HERE,annotated,exercise
from check_dupre_forecast_responses import GAME,TRACE,sources
from check_dupre_native import compare
from dupre_engine_cases import group,resource
from dupre_forcing import ROOT,clean,probe,schedule,settings
from dupre_grants import name
from dupre_proofs import goal,question
from dupre_supplement import digest,read,save,sha
from run_dupre_wraith_targets import integers

STUDY = HERE/"Necromancer-49.crpggame"
PROOF = STUDY.with_suffix(".proof.json")
CHECK = ROOT/"spoiler-checked.json"
ATTACK = ROOT/"regular-checked.json"
NOTES = [
    ("White to move","The king on b8 has one hit point left. Can you force a win in three actions? The rook on c7 looks tempting. Choose Fork Here to play it yourself or Next Turn for a solution."),
    ("Leave the rook alone","a7 attacks the king. In the game White took the rook instead. That let Black choose where to raise a pawn. Picking b6 would have stopped White from forcing the finish in three."),
    ("Black takes the pawn","Kxa7 walks into the trap. Which of White’s raised pawns can reach the king now?"),
    ("The guard on b6","The bone pawn takes the king. If Black moves to b7 instead, the pawn on c6 wins. On a8 or c8 the pawn on b7 wins. Against all 36 replies that leave the king on b8, the pawn on a7 finishes the job.")
]


def solution(godot,out,b,tokens):
    archive = read(ATTACK)
    event = archive["events"][GAME+"/"+GAME+".48"]
    review = read(CHECK)
    compare([digest(ATTACK),49,"a6a7","b6c7",sha(b),"survives","won"],
            [review["attacks"],event["index"],event["first"],event["played"],event["board"],
             review["paths"]["49 b6 c8"]["status"],review["paths"]["49 c8 b6"]["status"]])
    compare(archive["proofs"][event["board"]],review["alternative"])
    compare(review["alternative"]["tokens"],sha(tokens))
    test = question("49",goal(b,"white",True,3),tokens)
    grade, = integers(group(godot,out/"verify",[test],resource(TRACE)))
    summary = grade["summary"]
    compare(["",3,40,81,0,list(range(40))],[grade["error"],summary["latest"],summary["leaves"],
            summary["actions"],summary["prompts"],sorted(map(int,grade["defenses"]))])
    replies = {}
    for line in grade["defenses"].values():
        first,reply,last = [name(entry["value"]) for entry in line]
        compare("a6a7",first)
        replies[reply] = last
    compare(40,len(replies))
    compare({"a7b8":36,"b7a8":1,"b7c8":1,"b6a7":1,"c6b7":1},dict(Counter(replies.values())))
    compare(["b7a8","b7c8","b6a7","c6b7"],[replies["b8"+sq] for sq in ("a8","c8","a7","b7")])
    moves = [dict(move=m,choices=[]) for m in ("a6a7","b8a7",replies["b8a7"])]
    play, = integers(group(godot,out/"line",[dict(id="49",position=b,turns=moves)],resource(ROOT/"placements.gd")))
    compare(["pawn","necromancer_king","bone_pawn","white"],
            [x["action"]["piece_type"] for x in play["line"]]+[play["line"][-1]["next"]["battle"]["result"]])
    src = dict(kind="analysis",case=GAME,action=49,grade=digest(ATTACK),study="3d.3n.7i.1",
               demonstration=digest(CHECK),comment="Alternative before action 49. White won the original game.")
    return annotated(b,play,notes=NOTES,heading="The tempting rook · White to move",source=src,
                     label="dupre-advanced-necromancer-49",created="2026-12-26T21:49:00")


def check(godot,rebuild=None):
    if rebuild:
        _,turns,_ = sources(rebuild)
        b = clean(turns[49]["public"])
        answer = probe(rebuild/"forcing/probe",{"49":schedule(settings(),b)})["49"]
        tokens = answer["tokens"]
    else:
        b = read(STUDY)["frames"][0]["position"]
        tokens = read(PROOF)["tokens"]
    with TemporaryDirectory() as tmp:
        doc = solution(godot,Path(tmp),b,tokens)
    for path,value in ((PROOF,dict(tokens=tokens)),(STUDY,doc)):
        if rebuild and not path.exists(): save(path,value)
        compare(value,read(path))
    exercise(godot,STUDY,NOTES)
    print("Verified the finish against all 40 replies, played three actions and tested both forks")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot",required=True,type=Path)
    cli.add_argument("--rebuild",type=Path)
    args = cli.parse_args()
    check(args.godot.resolve(),args.rebuild)

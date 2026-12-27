"""Rebuild and play the three-action Necromancer study with two pairs of reactions."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_forcing_example import HERE,annotated,exercise
from check_dupre_forcing_raise import BOARD,PLAN,cases
from check_dupre_native import compare
from dupre_engine_cases import group,resource
from dupre_forcing import ROOT,certify,clean,probe
from dupre_proofs import goal
from dupre_supplement import digest,read,save,sha
from run_dupre_wraith_targets import integers

STUDY = HERE/"Necromancer-113.crpggame"
PROOF = STUDY.with_suffix(".proof.json")
AUDIT = ROOT/"response-checked.json"
PLAY = ROOT/"conditional-checked.json"
NOTES = [
    ("White to move", "White can win in three actions. Both kings can raise the dead. How can you use Black’s choice to guide yours? Try Fork Here, or use Next Turn for one solution."),
    ("Offer the queen", "Qxg7 takes the rook and attacks the king. Black raised a pawn on f6, so White raised one on h6 to guard g7. If Black takes h6 instead, put your pawn on f6. Either square works against the other three choices."),
    ("Black takes the bait", "Kxg7 takes the queen. After White raises a pawn on f7 and Black raises one on f8, it’s White’s turn again. Which pawn can finish the game?"),
    ("The new pawn wins", "The bone pawn from h6 takes the king on g7. White has a win against every Black response. The original game went another way. Dupré summoned a pawn on h6 while the rook was still on g7.")
]


def solution(godot,folder,data,answer,q):
    audit = read(AUDIT)
    compare([digest(BOARD),digest(PLAN)],[audit["positions"],audit["protocol"]])
    verified = certify(godot,folder,{"white":q},{"white":answer})["white"]
    compare(audit["direct"]["white"],dict(verified,work=answer["work"]))
    compare([3,428,35,221],[verified[k] for k in ("latest","actions","prompts","leaves")])
    play = read(PLAY)["games"]
    game = play["white.f6.auto"]
    compare(game,play["white.f6.manual"])
    picks = game["responses"]
    compare([["raise_dead",x] for x in ("f6","h6","f7","f8")],picks)
    choices = [dict(kind=kind,option=square,owner=side)
               for (kind,square),side in zip(picks,("black","white","white","black"))]
    turns = [dict(move="h8g7",choices=choices[:2]),dict(move="f8g7",choices=choices[2:]),
             dict(move="h6g7",choices=[])]
    row, = integers(group(godot,folder/"line",[dict(id="113",position=q["position"],turns=turns)],
                          resource(ROOT/"placements.gd")))
    attack,reply,finish = row["line"]
    compare([data["attack"],game["after"],game["finish"],"white"],
            [attack["action"],sha(clean(attack["next"])),finish["action"],finish["next"]["battle"]["result"]])
    compare(["necromancer_king","black","white"],
            [reply["action"]["piece_type"],reply["action"]["color"],reply["next"]["current_turn"]])
    source = dict(kind="analysis",case=data["game"],action=data["index"],grade=digest(AUDIT),
                  demonstration=digest(PLAY),study="3d.3n.7e",
                  comment="Analysis of the position before action 113. Original game unfinished.")
    return annotated(q["position"],row,notes=NOTES,heading="Necromancer study · White to move",
                     source=source,label="dupre-advanced-necromancer-113",created="2026-12-26T19:50:30")


def check(godot,rebuild=None):
    data = read(BOARD)
    q = goal(cases()[0]["position"],"white",True,3,limit=read(PLAN)["work"])
    if rebuild:
        raw = probe(rebuild/"forcing/probe",{"white":q})["white"]
        answer = {k:raw[k] for k in ("status","work","tokens")}
    else:
        answer = read(PROOF)
    with TemporaryDirectory() as tmp:
        doc = solution(godot,Path(tmp),data,answer,q)
    for path,value in ((PROOF,answer),(STUDY,doc)):
        if rebuild and not path.exists():
            save(path,value)
        compare(value,read(path))
    exercise(godot,STUDY,NOTES)
    print("Three actions and four responses played, 221 endings verified, both starting forks checked")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot",required=True,type=Path)
    cli.add_argument("--rebuild",type=Path,help="Run directory with the compiled attack search")
    args = cli.parse_args()
    check(args.godot.resolve(),args.rebuild)

"""Verify a seven-action Quarterly attack from actual play, including all four grants."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import dupre_branch_proof as proof
from check_dupre_forcing_example import HERE,annotated,exercise
from check_dupre_native import compare
from dupre_advanced_arena import ROOT as ADV,batch
from dupre_engine_cases import group,resource
from dupre_forcing import ROOT,clean
from dupre_grants import OPTIONS,name
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers

GAME = "quiet-quarterly_initiative-white"
STUDY = HERE/"Quarterly-68.crpggame"
PROOF = STUDY.with_suffix(".proof.json")
FACTS = ROOT/"quarterly-68.json"
SOURCE = ROOT/"guided-quiet.json"
MOVES = "h6h2 g2h2 f5f2 h2h3 @d6f2 c3c6 f2h3".split()
NOTES = [
    ("Black to move","Both kings have one hit point left. Find a win in seven actions. Check which moves the pawns have gained, and watch the turn number. Use Fork Here to play or Next Turn to see the attack."),
    ("The first pawn","The pawn on h6 moves like a rook. On h2 it attacks the king on g2. Black can win against all 47 replies. In the game White took the pawn."),
    ("Take the bait","Kxh2 removes one threat. Black has a second pawn with extra moves. Where can it attack the king and prepare for next turn?"),
    ("A second attacker","The pawn on f5 can move like a bishop and a rook. It slides to f2, threatening the king across the second rank."),
    ("Time for a grant","Kh3 steps off the rank. It’s turn 44, so Black can use Quarterly Initiative without spending the king’s last hit point. Which movement type should the pawn on f2 receive?"),
    ("Give the pawn a knight move","The pawn on f2 keeps its existing moves. Its new knight move reaches h3. White can no longer last beyond Black’s next action."),
    ("White takes a knight","The pawn from c3 takes the knight on c6. Can you finish without moving Black’s king?"),
    ("The pawn wins","The pawn jumps from f2 to h3 and takes the king. This was the actual finish. Openings played Black and Advanced played White. The entire line appeared in Black’s forecast before the first pawn moved.")
]


def event(index):
    return GAME+"/"+GAME+"."+str(index-1)


def source(root):
    grade = ADV/"quiet-checked.json"
    log = read(root/"play-quiet"/"complete.json")
    path = root/"play-quiet"
    mark,(game,) = batch(path,GAME,read(path/GAME/"in.json"))
    compare([digest(grade),read(grade)["inputs"],log["marks"][GAME]],
            [read(SOURCE)["study"],sha(log),mark])
    turns = game["turns"]
    compare(74,len(turns))
    rows = turns[67:]
    compare(["openings","advanced"]*3+["openings"],[r["engine"] for r in rows])
    f = rows[0]["forecast"]
    compare([999993,"none",[name(t["selected"]) for t in rows]],
            [f["value"],f["verification"],[name(a) for a in f["line"]]])
    compare([read(SOURCE)["events"][event(i)]["line"] for i in range(68,75)],
            [sha(r["forecast"]["line"]) for r in rows])
    return clean(rows[0]["public"])


def moves(grant):
    return [dict(move=m,choices=[dict(kind="movement_type_grant",owner="black",option=grant)]
                 if i==4 else []) for i,m in enumerate(MOVES)]


def positions(godot,folder,b):
    turns = [dict(id=g,position=b,turns=moves(g)[:7 if g=="knight" else 5]) for g in OPTIONS]
    paths = integers(group(godot,folder/"turns",turns,resource(ROOT/"placements.gd")))
    variants = {k:x["line"] for k,x in zip(OPTIONS,paths)}
    actual = variants["knight"]
    index = read(SOURCE)["events"]
    for i,step in enumerate(actual,68):
        info = index[event(i)]
        pre = b if i==68 else clean(actual[i-69]["next"])
        compare([sha(pre),info["side"],step["move"]+("/knight" if i==72 else "")],
                [info["board"],step["action"]["color"],info["first"]])
    compare(["pawn","quarterly_initiative_king","pawn","quarterly_initiative_king",
             "quarterly_initiative_king","pawn","pawn"],[x["action"]["piece_type"] for x in actual])
    compare("black",actual[-1]["next"]["battle"]["result"])
    before = actual[3]["next"]
    compare(44,before["global_turn_number"])
    compare([1,1],sorted(p["current_hp"] for p in before["pieces"] if p["type"].endswith("_king")))
    def powers(board,coordinate):
        unit, = [p for p in board["pieces"] if p["coordinate"]==coordinate]
        return unit["granted_movement_types"]
    compare(["rook"],powers(b,[2,7]))
    compare(["bishop","rook"],powers(before,[6,5]))
    compare(["bishop","rook","knight"],powers(actual[4]["next"],[6,5]))
    tests = {}
    for j in (0,2): tests[str(68+j)] = goal(clean(actual[j]["next"]),"black",True,6-j,limit=63488)
    for g in OPTIONS:
        compare(actual[:4],variants[g][:4])
        tests[g] = goal(clean(variants[g][4]["next"]),"black",True,2,limit=63488)
    return dict(line=actual),tests


def verify(godot,out,b,build):
    line,jobs = positions(godot,out,b)
    if build:
        version = proof.setup(godot,build/"branches")
        compare(version,{k:read(ROOT/"branch-controls.json")[k] for k in version})
        answers = proof.proposal(build/"branches",jobs)
    else:
        answers = read(PROOF)
    for k,v in answers.items():
        require(v["work"]<=jobs[k]["limit"],"Proposal exceeded allowance")
    results = proof.verify(godot,out,jobs,answers)
    compare(set(jobs),set(results))
    compare([47,"won","won","won"],[results["68"]["roots"]]+[results[k]["result"] for k in ("68","70","knight")])
    facts = dict(phase="3d.3n.7k.1",panel=digest(SOURCE),rules=read(proof.TESTED)["rules"],
                 judge=digest(proof.REFEREE),solver=digest(proof.SOURCE),replay=digest(ROOT/"placements.gd"),
                 tests=sha(jobs),certificate=sha(answers),verification=results,
                 effort={k:proof.costs(v) for k,v in answers.items()},script=digest(Path(__file__)))
    src = dict(kind="replay",case=GAME,action=68,grade=digest(SOURCE),study=facts["phase"],
               comment="The last seven actions of the original developed Quarterly match. Openings won as Black.")
    doc = annotated(b,line,notes=NOTES,heading="Quarterly · Black to move",source=src,
                    label="dupre-advanced-quarterly-68",created="2026-12-26T21:53:00")
    return [(PROOF,answers),(FACTS,facts),(STUDY,doc)]


def check(godot,build=None):
    b = source(build) if build else read(STUDY)["frames"][0]["position"]
    with TemporaryDirectory() as tmp:
        records = verify(godot,Path(tmp),b,build)
    for path,value in records:
        if build and not path.exists(): save(path,value)
        compare(value,read(path))
    print({k:(v["result"],v["roots"],v["first"]) for k,v in read(FACTS)["verification"].items()},flush=True)
    exercise(godot,STUDY,NOTES)
    print("Replayed the actual seven moves, four grant choices and two forks")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot",required=True,type=Path)
    cli.add_argument("--rebuild",type=Path)
    args = cli.parse_args()
    check(args.godot.resolve(),args.rebuild)

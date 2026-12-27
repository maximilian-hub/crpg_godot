"""Check the Quarterly defense and the decision to delay a recapture on turn 44."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze_dupre_advanced_records import answer
from check_dupre_advanced import ARCHIVE
import check_dupre_deep_branches as deep
from check_dupre_forcing_example import HERE,annotated,exercise
from check_dupre_native import compare
import dupre_advanced_replay as game
from dupre_engine_cases import group,resource
from dupre_forcing import ROOT,clean
from dupre_grants import name
from dupre_native_coverage import request
from dupre_proofs import goal
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers
from dupre_report_stamp import plain,stamp

STUDY = HERE/"Quarterly-65.crpggame"
PROOF = STUDY.with_suffix(".proof.json")
FACTS = ROOT/"quarterly-65.json"
TURN = ROOT/"quarterly-line.gd"
PRIOR = ROOT/"deflect-checked.json"
OPTIONS = ROOT/"defenders-checked.json"
MOVES = "e2h5 f5f2 h2h3 h7h5 g5h6 b6b1 c3c6 d6c6 a1b1 b7b1".split()
NOTES = [
    ("White to move","Black’s pawn on h7 can move like a rook and both kings are down to one hit point. Can White survive ten actions without moving the king first? Fork Here to try. Stop again when Black promotes."),
    ("A bishop in the way","Bh5 blocks the h-file. In this position only three moves can hold for ten actions. The other two are Kg1 and Kg2. White actually played g5–h6 and lost. Here is one way the defense can go."),
    ("Attack from the side","The pawn from f5 also has rook movement. From f2 it attacks White’s king along the second rank."),
    ("Leave the rank","Kh3. The bishop is still blocking the other pawn. What can Black do with the rook movement on h7?"),
    ("The bishop falls","The pawn took the bishop with a two-square move. Look at White’s pawn on g5. The current rules give it a chance to take the attacker."),
    ("En passant","White goes to h6 and removes the pawn on h5. Playing g5–h6 now is very different from playing it on the first turn."),
    ("A new queen","Black’s pawn used rook movement to take the knight on b1 and promoted. Stop here. Both White’s rook and queen can take it. Is either recapture safe? Look at the turn number and the pawn on f2."),
    ("Attack the king first","The pawn on c3 uses rook movement to take the knight on c6 and threaten the king on d6. Both immediate queen recaptures lose. On turn 44 Black could give the pawn on f2 a knight move for free and win on the next attack."),
    ("The window closes","Black’s king takes the pawn. Giving f2 a knight move instead would have allowed White to take the king on d6. Turn 44 has passed. Black can no longer grant that move for free."),
    ("Now take the queen","The rook from a1 takes the promoted queen. Black still has a rook on the b-file."),
    ("Still alive","The rook from b7 takes back. White is still playing after ten actions. Fork Here and try to improve the position. The defense proves survival to this point. The rest of the game is open.")
]


def sequences():
    prefix = MOVES[:6]
    lines = dict(main=MOVES,ignored=prefix+["c3c6","@d6f2","c6d6"])
    for title,cmd in (("rook","a1b1"),("queen","d1b1")):
        lines[title] = prefix+[cmd]
        lines[title+"_grant"] = prefix+[cmd,"@d6f2"]
    def turn(m):
        choices = []
        if m=="b6b1": choices = [dict(kind="promotion",owner="black",option="queen")]
        if m=="@d6f2": choices = [dict(kind="movement_type_grant",owner="black",option="knight")]
        return dict(move=m,choices=choices)
    return {k:[turn(m) for m in v] for k,v in lines.items()}


def lines(godot,tmp,b):
    tests = [dict(id=k,position=b,turns=v) for k,v in sequences().items()]
    rows = integers(group(godot,tmp/"steps",tests,resource(TURN)))
    games = {r["id"]:r["line"] for r in rows}
    line = games["main"]
    for k,v in games.items():
        compare(line[:6],v[:6])
        compare([t["move"] for t in sequences()[k]],[t["move"] for t in v])
    compare([41,41,42,42,43,43,44,44,45,45,46],[b["global_turn_number"]]+
            [s["next"]["global_turn_number"] for s in line])
    def piece_at(p,sq):
        ps = [x for x in p["pieces"] if x["coordinate"]==sq]
        require(len(ps)<=1,"Duplicate square")
        return ps[0] if ps else {}
    compare([1,1],sorted(p["current_hp"] for p in b["pieces"] if p["type"].endswith("_king")))
    for sq in ([1,7],[3,5],[5,2],[2,1]): require("rook" in piece_at(b,sq)["granted_movement_types"],"Missing grant")
    compare(piece_at(b,[6,4])["id"],piece_at(line[0]["next"],[3,7])["id"])
    compare(piece_at(b,[1,7])["id"],piece_at(line[3]["next"],[3,7])["id"])
    compare([{},piece_at(b,[3,6])["id"]],[piece_at(line[4]["next"],[3,7]),piece_at(line[4]["next"],[2,7])["id"]])
    compare(["knight","queen","knight"],[piece_at(b,[7,1])["type"],piece_at(line[5]["next"],[7,1])["type"],
                                       piece_at(line[5]["next"],[2,2])["type"]])
    compare(["white",False],[games["ignored"][-1]["next"]["battle"]["result"],line[-1]["next"]["battle"]["over"]])
    return games


def questions(forks):
    jobs = {}
    for n in (3,5,7,9):
        key = "held-"+str(n)
        jobs[key] = goal(clean(forks["main"][n-1]["next"]),"black",True,10-n,limit=3000000)
    for k in ("rook","queen","rook_grant","queen_grant"):
        jobs[k] = goal(clean(forks[k][-1]["next"]),"black",True,10-len(forks[k]),limit=3000000)
    return jobs


def fresh(godot,build,tmp,board):
    exe = build/"engine/checks"
    compare(digest(exe),read(ARCHIVE)["header"]["binary"])
    q = dict(request("again",board,9),pace_from=7,target=1500000)
    r = integers(answer(exe,digest(exe),q,tmp))
    f = [name(a) for a in r["line"]]
    compare(MOVES[6:],f[:4])
    _,evidence = game.play_lines(godot,tmp/"new",{"line":(board,dict(score=r["value"],line=r["line"]))},set())
    return dict(executable=digest(exe),input=sha(q),answer=sha(r),line=f,depth=r["depth"],
                work=r["resolutions"],score=r["value"],game=plain(evidence))


def run(args,tmp):
    root = args.root
    if root:
        deep.build(args.godot,root/"deep")
        b = deep.questions(root)["white-ten"]["position"]
    else: b = read(STUDY)["frames"][0]["position"]
    forks = lines(args.godot,tmp,b)
    line = forks["main"]
    old = read(PRIOR)["candidate"]["line"]
    compare(MOVES[:5]+["b6b1=queen","a1b1"],[name(a) for a in old])
    jobs = questions(forks)
    current = clean(line[5]["next"])
    version = dict(phase="3d.3n.7q.4",prior=digest(PRIOR),judge=digest(deep.proof.REFEREE),
                   script=digest(Path(__file__)),illustration=digest(TURN),branches=sha(forks),
                   replay=digest(ROOT/"placements.gd"),start=sha(b),cases=sha(jobs))
    if args.prepare:
        solver = root/"deep"
        answers = deep.proof.proposal(solver,jobs)
        print({k:deep.proof.costs(a) for k,a in answers.items()},flush=True)
        grade = deep.proof.verify(args.godot,tmp,jobs,answers)
        renewal = fresh(args.godot,args.build,tmp,current)
        store = root/"defense-example"
        store.mkdir(exist_ok=True)
        stamp(store/"prepared-v2.json",dict(version,answers=answers,grade=grade,fresh=renewal),True)
        print(renewal,flush=True)
        return
    if root:
        data = read(root/"defense-example/prepared-v2.json")
        compare(version,{k:data[k] for k in version})
        answers,grade,renewal = [data[k] for k in ("answers","grade","fresh")]
        compare(answers,deep.proof.proposal(root/"deep",jobs))
        compare(renewal,fresh(args.godot,args.build,tmp,current))
    else:
        answers = read(PROOF)
        renewal = read(FACTS)["fresh"]
        grade = deep.proof.verify(args.godot,tmp,jobs,answers)
    compare([read(ARCHIVE)["header"]["binary"],MOVES[6:]],[renewal["executable"],renewal["line"][:4]])
    source = read(OPTIONS)
    compare(source.pop("check"),sha(source))
    held = source["outcomes"]["e2h5"]
    compare([sha(clean(line[0]["next"])),"survives",{"e2h5","h2g2","h2g1"}],
            [held["position"],held["result"],{k for k,v in source["outcomes"].items() if v["result"]=="survives"}])
    compare(set(jobs),set(grade))
    for k,q in jobs.items():
        result = "survives" if k.startswith("held-") else "won"
        compare([result,sha(deep.proof.claim(k,q,answers[k]))],[grade[k]["result"],grade[k]["sha"]])
        require(grade[k]["latest"]<=q["depth"],"Late result")
    compare(["@d6f2"]*2,[grade[k]["first"] for k in ("rook","queen")])
    facts = dict(version,entry=digest(OPTIONS),proof=sha(answers),verified=grade,fresh=renewal)
    src = dict(kind="analysis",case="quiet-quarterly_initiative-white",action=65,study=version["phase"],
               grade=digest(PRIOR),comment="Analysis after the experimental bishop defense and a fresh decision on turn 44.")
    doc = annotated(b,dict(line=line),notes=NOTES,heading="Quarterly · White to move",source=src,
                    label="dupre-advanced-quarterly-65",created="2026-12-26T23:38:00")
    for path,value in ((STUDY,doc),(FACTS,facts),(PROOF,answers)):
        if root and not path.exists(): save(path,value)
        compare(read(path),value)
    exercise(args.godot,STUDY,NOTES,forks=(0,1,4,6,10))
    print("Verified four defenses and both early recaptures. Replayed ten actions and tested five forks.")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot",required=True,type=Path)
    cli.add_argument("--root",type=Path)
    cli.add_argument("--build",type=Path)
    cli.add_argument("--prepare",action="store_true")
    args = cli.parse_args()
    require(bool(args.root)==bool(args.build) and (not args.prepare or args.root),"Provide both build folders")
    with TemporaryDirectory() as t: run(args,Path(t))

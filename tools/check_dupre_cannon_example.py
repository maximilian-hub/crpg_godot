"""Reconstruct the Cannon pursuit and play it from either starting side."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from check_dupre_forcing_example import HERE,annotated,exercise
from check_dupre_native import compare
from dupre_engine_cases import group,resource
from dupre_forcing import ROOT,clean,probe,schedule,settings
from dupre_proofs import question
from dupre_supplement import digest,read,require,save,sha
from run_dupre_wraith_targets import integers

GAME = HERE/"Cannon-94.crpggame"
PROOF = GAME.with_suffix(".proof.json")
SOURCE = ROOT/"games-checked.json"
MATCH = "balanced-cannon-cannon-black"
NOTES = [
    ("Black to move", "Can Black win within nine actions? White has one hit point left. Black has four. Fork Here to try it, or use Next Turn to follow the chase."),
    ("Close the distance", "Kd4 puts the kings side by side. If White hits Black, Black still has three hit points and can take the White king. Firing a mortar also leaves White on e5 for Black to take."),
    ("Run for the side", "Kf4. The other routes that last nine actions against this strategy start with Kd6, Ke6 or Kf6. On f5 the bishop from d3 would take White immediately."),
    ("Keep contact", "Ke4. Black needs to stay close enough to hit White on the very next move. A shot would give White time to move."),
    ("Try a diagonal", "Kg5 creates a little space. Black can close it again. Look for the square that also cuts off the retreat down the g-file."),
    ("Take the inside square", "Kf5. Black covers g4, g5 and g6. White can still reach the h-file."),
    ("At the edge", "Kh6. How can Black cover every square White can reach?"),
    ("The net", "Kg6 covers h5, h6 and h7, plus the neighboring squares on the g-file. Hitting the Black king once won’t stop him."),
    ("One more step", "Kg7. White has no safe destination. Black needs just one point of damage."),
    ("The last hit", "Kxg7 wins. The game checked all 57 first responses, including 49 mortar shots. In the original game Black advanced the a-pawn instead of starting the chase and won later.")
]


def origin():
    rows = read(SOURCE)
    event, = [r for r in rows["events"].values() if r["tag"]==MATCH and r["index"]==94]
    compare(["advanced","black",6,"a3a2","c3d4",9,"live"],
            [event[k] for k in ("player","side","depth","played","first","steps","observed")])
    return event,rows["proofs"][event["board"]]


def document(godot,out,b,answer):
    event,proof = origin()
    compare([event["board"],event["work"],proof["tokens"],"candidate"],
            [sha(b),answer["work"],sha(answer["tokens"]),answer["status"]])
    request = question("94",schedule(settings(),b),answer["tokens"])
    row, = integers(group(godot,out/"verify",[request],resource(ROOT/"defenses.gd")))
    require(row["error"]=="",row["error"])
    s = row["summary"]
    examples = row["examples"]
    compare([5487,2686,9,0,57,{"black":2686}],
            [s["actions"],s["leaves"],s["latest"],s["prompts"],len(examples),s["results"]])
    compare(proof["action"],s["roots"][0]["action"])
    compare(s["leaves"],sum(e["leaves"] for e in examples.values()))
    shots = [e["line"] for k,e in examples.items() if k.startswith("@")]
    compare(["d4e5"]*49,[a[2] for a in shots if len(a)==3])
    compare(["e5d6","e5e6","e5f4","e5f6"],sorted(k for k,e in examples.items() if len(e["line"])>3))
    compare(["d3f5","d4e5"],[examples[k]["line"][-1] for k in ("e5f5","e5d4")])
    moves = examples["e5f4"]["line"]
    compare("c3d4 e5f4 d4e4 f4g5 e4f5 g5h6 f5g6 h6g7 g6g7".split(),moves)
    item = dict(id="94",position=b,turns=[dict(move=x,choices=[]) for x in moves])
    line, = integers(group(godot,out/"line",[item],resource(ROOT/"placements.gd")))
    compare("black",line["line"][-1]["next"]["battle"]["result"])
    for p in [b]+[t["next"] for t in line["line"][:-1]]:
        compare({"black":4,"white":1},{u["color"]:u["current_hp"] for u in p["pieces"] if u["type"]=="cannon_king"})
    src = dict(kind="analysis",case=MATCH,action=94,grade=digest(SOURCE),
               study="3d.3n.7f",comment="Analysis of the position before action 94. Black won the original game later.")
    return annotated(b,line,notes=NOTES,heading="Cannon study · Black to move",source=src,
                     label="dupre-advanced-cannon-94",created="2026-12-26T20:03:15")


def check(godot,rebuild=None):
    if rebuild:
        game, = integers(read(rebuild/"play-games"/MATCH/"out.json"))
        b = clean(game["turns"][93]["public"])
        raw = probe(rebuild/"forcing/probe",{"94":schedule(settings(),b)})["94"]
        answer = {k:raw[k] for k in ("status","work","tokens")}
    else:
        b = read(GAME)["frames"][0]["position"]
        answer = read(PROOF)
    with TemporaryDirectory() as tmp:
        doc = document(godot,Path(tmp),b,answer)
    for path,data in ((GAME,doc),(PROOF,answer)):
        if rebuild and not path.exists(): save(path,data)
        compare(data,read(path))
    exercise(godot,GAME,NOTES)
    print("Nine actions played, 57 defenses and 2,686 endings verified, both starting forks checked")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot",required=True,type=Path)
    cli.add_argument("--rebuild",type=Path,help="Run directory with the original game and compiled attack search")
    args = cli.parse_args()
    check(args.godot.resolve(),args.rebuild)

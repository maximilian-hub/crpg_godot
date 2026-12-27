"""Build or verify the playable illustration of the eleven-action tactic."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_dupre_native import compare
from dupre_advanced_package import CACHE,TESTED
from dupre_engine_cases import group,resource
from dupre_forcing import ROOT,settings,schedule,probe
from dupre_proofs import question,verified
from dupre_supplement import digest,read,require,save,sha
from review_dupre_advanced_records import clean
from run_dupre_wraith_targets import integers

HERE = Path("tests/fixtures/dupre_advanced")
GAME = "Classic-60424-Attack.crpggame"
SOURCE = ROOT/"mirrors-checked.json"
ID = "mirror-60424-black/mirror-60424-black.76"
ILLUSTRATE = ROOT/"illustrate.gd"
LABEL = "dupre-advanced-attack-60424"
NOTES = [
    ("White to move","Find a win in at most eleven actions. Use Fork Here to try it or Next Turn to see one solution. This is an analysis line from a game that reached its move limit."),
    ("Keep the attack","Qe6 attacks g8 along the diagonal. In the game White took the pawn on g6 instead. After that capture Black can last beyond the eleven actions."),
    ("The long defense","Kf8 is the only first reply that lasts eleven actions against this strategy. Now which piece can join the attack?"),
    ("A second attacker","Be7 attacks the king and blocks White’s own queen on the e-file. The bishop can move again to open that file."),
    ("Black moves onto the file","Ke8 puts the king behind the bishop. White needs a square for the bishop that will matter later."),
    ("Open the file","Bf6 uncovers the queen’s attack on e8. Keep an eye on the square g7, which the bishop now guards."),
    ("Black returns","Kf8. The bishop has done its job. How can the queen make use of the seventh rank?"),
    ("Cut off the king","Qe7 attacks f8 and covers e8 and f7."),
    ("One last approach","Kg8. Look for a square where the queen can stay next to the king even if Black takes her."),
    ("The trap","Qg7 attacks g8. If the king takes the queen, the bishop on f6 takes the king. In this game the king can move onto an attacked square."),
    ("Black can move a rook","Rb7 leaves the king under attack. Every legal choice loses on the next action. Find the last move."),
    ("The finish","Qxg8 wins. The game rules verified the strategy against all 24 first responses and all 413 endings. Fork after White’s first move to try defending as Black. Switch the AI sides. Advanced will choose its own continuation.")
]


def origin():
    evidence = read(SOURCE)
    event = evidence["events"][ID]
    compare(["openings",77,11,"e4g6","e4e6","live"],
            [event[k] for k in ("player","index","steps","played","first","observed")])
    return event,evidence["proofs"][event["board"]]


def solution(godot,folder,b,answer):
    compare(clean(b),b)
    event,proof = origin()
    compare([event["board"],event["work"],proof["tokens"]],[sha(b),answer["work"],sha(answer["tokens"])])
    q = schedule(settings(),b)
    verified(godot,folder/"plain",{"77":q},{"77":answer})
    line, = integers(group(godot,folder/"line",[question("77",q,answer["tokens"])],resource(ILLUSTRATE)))
    s = line["summary"]
    compare(["",11,413,861,0,24],[line["error"],s["latest"],s["leaves"],s["actions"],s["prompts"],len(line["responses"])])
    compare(["g8f8"],[k for k,v in line["responses"].items() if v["latest"]==11])
    compare("e4e6 g8f8 h4e7 f8e8 e7f6 e8f8 e6e7 f8g8 e7g7 b8b7 g7g8".split(),
            [step["move"] for step in line["line"]])
    compare("white",line["line"][-1]["next"]["battle"]["result"])
    return line


def annotated(b,line,*,notes,heading,source,label,created):
    compare(len(notes),1+len(line["line"]))
    reports = [dict(flagged_frame=i,note=note,observed=title,category="",urgency="",expected="",reasoning="")
               for i,(title,note) in enumerate(notes)]
    frames = [dict(index=0,kind="baseline",label=heading,transition="snapshot",
                   position=b,action={},ai={},selections=[],context={})]
    for i,step in enumerate(line["line"],1):
        a = step["action"]
        title = a["color"].title()+" · "+a["piece_type"].replace("_"," ")+" "+step["move"]
        frames.append(dict(index=i,kind="gameplay",label=title,transition="action",position=step["next"],
                           action=a,selections=step.get("selections",[]),ai={},context=dict(analysis=dict(legal=step["options"]))))
    return dict(schema="crpg_chess_record",version=2,record_id=label,created_utc=created,
                build=dict(engine="4.5.2-stable (official)",id="",platform="macOS"),report=reports[0],
                reports=reports,provenance=source,frames=frames)


def document(b,line):
    src = dict(kind="analysis",case="mirror-60424-black",action=77,grade=digest(SOURCE),
               study="3d.3n.7",comment="Illustrative continuation from the position before White's 77th action. Original game unfinished.")
    return annotated(b,line,notes=NOTES,heading="Classic study · White to move",
                     source=src,label=LABEL,created="2026-12-26T09:00:05")


def export(godot,root):
    event,_ = origin()
    game, = integers(read(root/"play-mirrors"/event["tag"]/"out.json"))
    b = clean(game["turns"][event["index"]-1]["public"])
    answer = probe(root/"forcing/probe",{"77":schedule(settings(),b)})["77"]
    with TemporaryDirectory() as tmp:
        doc = document(b,solution(godot,Path(tmp),b,answer))
    path = HERE/GAME
    compact = {k:answer[k] for k in ("status","work","tokens")}
    for p,data in ((path,doc),(path.with_suffix(".proof.json"),compact)):
        if not p.exists(): save(p,data)
        compare(data,read(p))


def exercise(godot,path,notes,*,forks=(0,1)):
    require(forks and forks[0]==0 and len(set(forks))==len(forks)
            and all(0<=n<len(notes) for n in forks),"Invalid study forks")
    checkpoints = [value for n in forks for value in (str(n),notes[n][0])]
    release = read(TESTED)["release"]
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        script = out/"demo.gd"
        script.write_text((ROOT/"exercise.gd.in").read_text())
        r = subprocess.run([godot,"--headless","--path",".","--max-fps","20","--log-file",out/"exercise.log",
                            "--script",script,"--",(CACHE/release/"preview.tscn").resolve(),resource(path),
                            str(len(notes)),*checkpoints],
                           text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=210)
        errors = [l for l in r.stdout.splitlines() if any(s in l for s in ("ERROR","leaked","DISABLED"))
                  and 'Condition "ret != noErr"' not in l]
        require(not r.returncode and not errors and "DUPRE ADVANCED READY "+release in r.stdout and
                "ATTACK STUDY PASSED" in r.stdout,str(errors[:3])+r.stdout[-1400:])


def check(godot):
    path = HERE/GAME
    doc = read(path)
    answer = read(path.with_suffix(".proof.json"))
    b = doc["frames"][0]["position"]
    with TemporaryDirectory() as tmp:
        result = solution(godot,Path(tmp),b,answer)
        compare(document(b,result),doc)
    exercise(godot,path,NOTES)
    print("Eleven actions played, 413 endings verified, both starting forks checked")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--rebuild",type=Path,help="Run directory with the original game and compiled attack search")
    args = parser.parse_args()
    if args.rebuild: export(args.godot.resolve(),args.rebuild.resolve())
    check(args.godot.resolve())

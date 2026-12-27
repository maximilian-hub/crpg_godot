"""Recheck the shipped study against the duel, the rules and the two winning proofs."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_dupre_native import compare
from dupre_advanced_arena import ROOT
from dupre_advanced_package import CACHE
from dupre_proofs import goal,verified
from dupre_supplement import digest,read,require,save,sha

SAMPLE = Path("tests/fixtures/dupre_advanced/Classic-60424.crpggame")
GAME = "mirror-60424-white"


def instructions(doc,record):
    frames = doc["frames"]
    game = record["results"]["games"][GAME]
    source = doc["provenance"]
    compare(["engine_study",GAME,60424,"maximum",game["players"],record["arena"]["versions"],game["signal"]],
            [source[k] for k in ("kind","case","seed","pace","players","versions","signal")])
    compare(game["start_hash"],sha(frames[0]["position"]))
    compare([88,list(range(80,88))],[len(frames),[entry["flagged_frame"] for entry in doc["reports"]]])
    history = []
    for i,f in enumerate(frames[1:],1):
        p = f["position"]
        a = f["action"]
        compare([i,"action",[],{},frames[i-1]["position"]["current_turn"]],
                [f["index"],f["transition"],f["selections"],f["ai"],a["color"]])
        compare(game["players"][a["color"]],f["context"]["engine_study"]["release"])
        play = {k:v for k,v in a.items() if k!="piece_type"}
        history.append(dict(play,next=p["current_turn"],choices=[],winner=p["battle"]["result"]))
    compare([game["moves"],game["signal"]],[[sha(m) for m in history],sha(history)])
    compare(["white","advanced"],[history[-1]["winner"],game["result"]])
    return source["versions"]["advanced"]


def verify(godot,package=None):
    doc = read(SAMPLE)
    version = instructions(doc,read(ROOT/"mirrors-checked.json"))
    package = (package or CACHE/version).resolve()
    compare(package.name,version)
    cases = read(SAMPLE.with_suffix(".proofs.json"))
    compare(["81","83"],list(cases))
    jobs = {n:goal(doc["frames"][int(n)-1]["position"],"white",True,88-int(n),limit=a["work"])
            for n,a in cases.items()}
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        proofs = verified(godot,out/"verified",jobs,cases)
        for n,r in proofs.items():
            summary = r["summary"]
            first, = summary["roots"]
            a = doc["frames"][int(n)]["action"]
            compare({k:v for k,v in a.items() if k not in ("piece_type","color")},first["action"])
            compare([88-int(n),{"white":summary["leaves"]}],[summary["latest"],summary["results"]])
            print(n,summary["latest"],"plies",summary["actions"],"branches",summary["leaves"],"wins")
        path = out/"study.gd"
        path.write_text((ROOT/"example.gd.in").read_text())
        run = subprocess.run([godot,"--headless","--path",".","--max-fps","20","--log-file",out/"study.log",
                              "--script",path,"--",package/"preview.tscn"],text=True,timeout=120,
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        errors = [line for line in run.stdout.splitlines() if any(tag in line for tag in ("ERROR","leaked","DISABLED"))
                  and 'Condition "ret != noErr"' not in line]
        require(run.returncode==0 and not errors and "DUPRE ADVANCED READY "+version in run.stdout and
                "CLASSIC STUDY PASSED" in run.stdout,str(errors[:3])+run.stdout[-1100:])
    print("87 actions matched, seven played through, forked before the finish")
    return proofs


def distance(godot,proofs,finder,resist,out):
    """Separately test whether White can force a shorter finish."""
    from build_dupre_resistance import layout
    from review_dupre_advanced_defenses import resolve
    from review_dupre_advanced_records import clean

    p = clean(read(SAMPLE)["frames"][80]["position"])
    spec = layout(finder,resist)["version"]
    jobs = {str(n):goal(p,"white",True,n,limit=2_000_000) for n in (5,6,7)}
    out.mkdir(exist_ok=True)
    answers,replay = resolve(godot,resist,out,jobs)
    compare(["survives","survives","won"],[answers[str(n)]["status"] for n in (5,6,7)])
    compare([7,"h4g6"],[answers["7"]["latest"],answers["7"]["first"]])
    save(out/"example-checked.json",dict(case=GAME,sample=digest(SAMPLE),method=digest(Path(__file__)),
         scene=digest(ROOT/"example.gd.in"),controller_proofs=proofs,referee=spec,answers=answers,replay=replay))
    print("Black can survive six actions. White can win in seven.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot",type=Path,required=True)
    parser.add_argument("--package",type=Path)
    for name in ("finder","resist","out"): parser.add_argument("--"+name,type=Path)
    a = parser.parse_args()
    if any((a.finder,a.resist,a.out)) and not all((a.finder,a.resist,a.out)):
        parser.error("For the independent distance proof use --finder, --resist and --out together.")
    results = verify(a.godot.resolve(),a.package)
    if a.finder: distance(a.godot.resolve(),results,a.finder.resolve(),a.resist.resolve(),a.out.resolve())

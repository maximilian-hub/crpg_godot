"""Open each study, fork, let the installed Auto player move, save and replay."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_dupre_forcing_example import HERE
from check_dupre_native import compare
from dupre_advanced_package import CACHE,TESTED
from dupre_engine_cases import resource
from dupre_forcing import ROOT
from dupre_native_coverage import notation
from dupre_report_stamp import stamp
from dupre_supplement import digest,read,require,save,sha
from review_dupre_advanced_records import observe

SCENE = ROOT/"fork-play.gd.in"
# The start of each study plus the grant, en passant and post-promotion forks.
CASES = (
    ("Classic-60424",80),("Classic-60424-Attack",0),("Cannon-94",0),
    ("Necromancer-49",0),("Necromancer-113",0),("Quarterly-68",0),
    ("Quarterly-68",4),("Quarterly-65",0),("Quarterly-65",4),("Quarterly-65",6)
)


def schedule(pilot):
    cases = CASES[3:7] if pilot else CASES
    for pace in ("maximum","balanced"):
        for title,frame in (cases if pace=="maximum" else reversed(cases)):
            path = HERE/(title+".crpggame")
            key = f"{title}.{frame}.{pace}"
            yield key,path,dict(id=key,file=resource(path),frame=frame,pace=pace)


def assess(job,source,saved,receipt):
    frame = job["frame"]
    compare({"parent_record_id":source["record_id"],"parent_frame":frame},saved["provenance"])
    require(source["record_id"]!=saved["record_id"],"Fork reused the original record id")
    first,last = saved["frames"]
    compare(source["frames"][frame]["position"],first["position"])
    compare([0,1,43742],[first["index"],last["index"],last["context"]["seed"]])
    a = last["action"]
    row = observe(last["ai"],a,first["position"],receipt)
    compare([job["pace"],"worker",True,[]],[row["pace"],row["source"],
            last["ai"]["native_preview"]["book_enabled"],last["ai"]["native_preview"]["tried"]])
    example = source["frames"][frame+1]
    picks = last["selections"]
    for p in picks:
        compare("dupre_experimental" if p["owner"]==a["color"] else "human",p["controller"])
    return dict(row,example=notation(example["action"]),same_action=a==example["action"],
                same_position=last["position"]==example["position"],answers=picks,
                board=sha(first["position"]),after=sha(last["position"]))


def run(godot,out,pilot):
    receipt = read(TESTED)
    release = receipt["release"]
    jobs = list(schedule(pilot))
    files = {path.name:digest(path) for _,path,_ in jobs}
    script = out/"fork-play.gd"
    script.write_bytes(SCENE.read_bytes())
    inputs = out/"jobs.json"
    save(inputs,[q for _,_,q in jobs])
    args = [godot,"--headless","--path",".","--max-fps","30","--log-file",out/"fork.log",
            "--script",script,"--",resource(CACHE/release/"preview.tscn"),inputs,out]
    run = subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         timeout=60+35*len(jobs))
    (out/"console.log").write_text(run.stdout)
    errors = [line for line in run.stdout.splitlines() if
              any(tag in line for tag in ("ERROR","leaked","DISABLED")) and 'Condition "ret != noErr"' not in line]
    require(not run.returncode and not errors and "DUPRE ADVANCED READY "+release in run.stdout
            and "FORK PLAY PASSED" in run.stdout,str(errors[:3])+run.stdout[-1200:])
    reports = {}
    for key,path,q in jobs:
        compare(files[path.name],digest(path))
        saved = read(out/(key+".crpggame"))
        r = reports[key] = assess(q,read(path),saved,receipt)
        print(key,r["side"],r["move"],r["depth"],r["elapsed_us"],r["same_action"],r["answers"],flush=True)
    compare(len(jobs),len(reports))
    data = dict(phase="3d.3n.4h",pilot=pilot,version=digest(TESTED),release=release,script=digest(Path(__file__)),
                scene=digest(SCENE),jobs=digest(inputs),files=files,results=reports)
    stamp(out/"study-play.json",dict(data,check=sha(data)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--godot",type=Path,required=True)
    cli.add_argument("--out",type=Path,help="New folder for the temporary child games, logs and receipt")
    cli.add_argument("--pilot",action="store_true",help="Only test reactions and the Black grant")
    args = cli.parse_args()
    if args.out:
        args.out.mkdir()
        run(args.godot.resolve(),args.out.resolve(),args.pilot)
    else:
        with TemporaryDirectory() as t: run(args.godot.resolve(),Path(t),args.pilot)

"""Run both prior-best candidates on the complete control and public panels."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from build_dupre_root_order import arm, ARMS, ROOT, PROTOCOL
from check_dupre_native import compare
from dupre_deeper_order import long_jobs, run, trial
from dupre_engine_baseline import verified
from dupre_native_coverage import request
from dupre_pace import TARGETS
from dupre_supplement import digest, read, save, sha
from probe_dupre_deeper_transfer import inputs
from review_dupre_rook import board

CONTROL = "static"
PREVIOUS = ROOT.parent/"finish/checks.json"
CONDITIONS = ("five",*TARGETS,"rook","public")


def positions(baseline,corner,public):
    verified(baseline)
    boards = read(baseline/"boards.json")
    starts = {j["id"]:j["position"] for j in long_jobs(boards)}
    development,groups = inputs(public)
    panels = dict(five=boards,**dict.fromkeys(TARGETS,starts),
                  rook={"summon":board(corner)},public=development)
    compare([193,51,327],[len(boards),len(starts),len(development)])
    return panels,groups


def engines(base,arms):
    specs = read(arms/"arms.json")
    compare([read(PREVIOUS)["source"],specs["parent"]],[checked(base)["source"]]*2)
    return {CONTROL:base,**{label:arm(arms,label) for label in ARMS}}


def search(engine,panels,key):
    if key in ("five","public"): return trial(engine/"checks",panels[key])
    if key=="rook": jobs = [request(k,p,7) for k,p in panels[key].items()]
    else: jobs = [dict(t,target=TARGETS[key]) for t in long_jobs(panels["five"])]
    compare(list(panels[key]),[j["id"] for j in jobs])
    return dict(zip(panels[key],run(engine,jobs)))


def collect(base,baseline,arms,corner,public,out,reference=None):
    panels,groups = positions(baseline,corner,public)
    players = engines(base,arms)
    out.mkdir()
    data = dict(arms=read(arms/"arms.json"),protocol=digest(PROTOCOL),script=digest(Path(__file__)),
                cases={k:sha(v) for k,v in panels.items()},groups=sha(groups),searches={})
    for key in CONDITIONS:
        samples = {}
        for name,folder in players.items():
            stamp = read(PREVIOUS)["baseline"].get(key)
            path = key+".json"
            if name==CONTROL and reference and stamp:
                rows = read(reference/path)
            else:
                rows = search(folder,panels,key)
            compare(list(panels[key]),list(rows))
            if name==CONTROL and stamp: compare(stamp["after"],sha(rows))
            save(out/(name+"."+path),rows)
            samples[name] = sha(rows)
            print(key,name,sum(r.get("resolutions",0) for r in rows.values()),flush=True)
        data["searches"][key] = samples
    save(out/"index.json",data)


def load(out,key,name):
    data = read(out/"index.json")
    rows = read(out/(name+"."+key+".json"))
    compare(data["searches"][key][name],sha(rows))
    return rows


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("base","baseline","arms","corner","public","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--reference",type=Path,help="Optional cached controls verified against the release")
    args = parser.parse_args()
    collect(*(getattr(args,k).resolve() for k in keys),reference=args.reference)

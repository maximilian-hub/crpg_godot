"""Test the precise Quarterly recipient, held-thought invalidation and delayed answer ownership."""
from pathlib import Path

from build_dupre_combined import ROOT, engines
from check_dupre_grants import studies
from check_dupre_native import compare
from dupre_engine_play import tasks
from dupre_supplement import digest, read, save, sha
from run_dupre_native_worker import run
from time_dupre_combined import PROFILES, configure, labs
from time_dupre_grants import CACHE, TESTED
import argparse

DRIVER = ROOT/"ownership.gd.in"
ARCHIVE = ROOT/"ownership.json"
MODES = ("normal","held","cancel","replaced","generation","pace","recipient")


def exercise(godot,base,package,engine,out):
    labs(godot,base,package)
    out.mkdir()
    cfg = configure(godot,out/"runtime",base,package,engine)
    rows = {}
    for pace in PROFILES:
        folder = out/"runtime"/pace
        code = out/(pace+".gd")
        code.write_text(DRIVER.read_text().replace("<player>",str(folder/"player.gd")))
        asks = []
        for k,t in studies().items():
            for mode in MODES:
                job, = tasks({k+"."+mode:t["position"]},cfg[pace])
                asks.append(dict(job,option=t["name"].split("/")[-1],mode=mode))
        records,_ = run(godot,folder,folder,"ownership",str(code),asks)
        for job,r in zip(asks,records):
            compare([job["mode"],job["option"],7,int(job["mode"] not in ("held","normal"))],
                    [r["mode"],r["option"],r["rejected"],r.get("rescue",0)])
        rows[pace] = dict(count=len(records),lookups=sum(t["rejected"] for t in records),
                          rescued=sum(t.get("rescue",0) for t in records),records=sha(records),jobs=sha(asks))
    data = dict(script=digest(Path(__file__)),driver=digest(DRIVER),controllers=cfg,results=rows,modes=list(MODES))
    save(out/ARCHIVE.name,data)
    print(rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("base","out","folder","godot"): parser.add_argument("--"+k,type=Path,required=True)
    parser.add_argument("--package",type=Path,default=CACHE/read(TESTED)["release"])
    args = parser.parse_args()
    _,engine,_ = engines(args.folder.resolve())
    exercise(args.godot.resolve(),args.base.resolve(),args.package.resolve(),engine,args.out.resolve())

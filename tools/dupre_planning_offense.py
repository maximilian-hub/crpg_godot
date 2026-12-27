"""Open the root window on Cannon 34 outside play. Preserve each exact score."""
import argparse
import json
from pathlib import Path
import subprocess

from build_dupre_engine import checked
from check_dupre_native import compare
from dupre_lab_package import version
from dupre_native_coverage import complete, notation, request
from dupre_native_depth import compare_bounds
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from time_dupre_planning import ROOT, ORIGINAL, original

RULES = ROOT/"offense.json"
CASE = "cannon34"


def untimed(engine,p,depth,exact=False):
    test = request(CASE,p,depth)
    del test["id"]
    if exact: test["exact"] = True
    result = subprocess.run([engine/"checks","search"],input=json.dumps([test]),capture_output=True,
                            text=True,timeout=3600,check=True)
    require(not result.stderr,result.stderr[-400:])
    r, = stable(json.loads(result.stdout))
    require(complete(r,depth),"Expected a full search")
    return r


def collect(out,engine,initial):
    compare(version()["source"],checked(engine)["source"])
    # A replay has different timestamps and may finish a different number
    # of iterations. Pin the release, reference boards and controller.
    # original() checks these new trials against their own pre-challenge seal.
    local = read(initial/ORIGINAL.name)
    known = read(ORIGINAL)
    for k in ("protocol","release","positions","builds"): compare(known[k],local[k],k)
    from dupre_planning import RESPONSES, sources
    responses = read(initial/RESPONSES)
    compare([digest(initial/ORIGINAL.name),sources(),digest(initial/"objectives.json")],
            [responses[k] for k in ("original","sources","oracle")])
    out.mkdir()
    from dupre_lab_package import CACHE, TESTED
    from run_dupre_native_coverage import CHECKS
    games = original(initial,CACHE/read(TESTED)["release"])
    p = games[7,"trial0"][CASE]["public"]
    compare(read(CHECKS)["inventory"][CASE]["public"],sha(p))
    before = digest(RULES)
    save(out/"board.json",p)
    ordered = untimed(engine,p,7)
    save(out/"ordered.json",ordered)
    print(ordered["resolutions"],ordered["value"],notation(ordered["line"][0]),flush=True)
    full = untimed(engine,p,7,True)
    save(out/"exact.json",full)
    equal = compare_bounds(ordered,full)
    compare(before,digest(RULES))
    save(out/"roots.json",dict(protocol=before,source=digest(Path(__file__)),ordered=sha(ordered),
                               exact=sha(full),equal=equal,position=sha(p)))
    print(full["resolutions"],full["value"],equal,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("out","engine","initial"): parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    collect(cli.out.resolve(),cli.engine.resolve(),cli.initial.resolve())

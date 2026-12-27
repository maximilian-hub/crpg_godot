"""Validate all internal generated routes and prove external commands still go through validation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from check_dupre_native import compare
from dupre_deeper import UNSUPPORTED, compile_checks, load
from dupre_deeper_order import PACKED, run, source
from dupre_native_coverage import request
from dupre_native_depth import run_search
from dupre_search_trial import Trial
from dupre_supplement import digest, read, require, save, sha
from probe_dupre_runtime import ARCHIVE as SCREEN, ROOT
from run_dupre_native_generator import compile_driver

ARCHIVE = ROOT/"validation.json"


def audit_build(path,original,generated):
    src = source(path)
    shutil.copytree(original,src)
    driver = src/"routes.cpp"
    shutil.copyfile(ROOT/"routes.cpp",driver)
    if generated:
        # Compile this definition into the resolver as well as the driver.
        for file in (driver,src/"resolve.cpp"):
            file.write_text("#define DUPRE_CHECK_GENERATED\n"+file.read_text())
    units = [src/f for f in ("codec.cpp","moves.cpp","resolve.cpp","routes.cpp")]
    exe,build = compile_driver(path,True,sources=units,name="routes")
    del build["binary"]
    return exe,build


def transcript(exe,boards):
    payload = json.dumps(list(boards.values())).encode()
    with tempfile.TemporaryFile() as raw:
        proc = subprocess.run([exe],input=payload,stdout=raw,stderr=subprocess.PIPE,timeout=240)
        require(not proc.returncode,proc.stderr[-1200:].decode(errors="replace"))
        counts = json.loads(proc.stderr)
        raw.seek(0)
        tag = sha256()
        for chunk in iter(lambda:raw.read(262144),b""): tag.update(chunk)
    compare(counts["boards"],len(boards))
    compare(counts["rejected"],5*counts["roots"]+2*counts["pending"])
    return dict(counts=counts,stream=tag.hexdigest())


def compare_cuts(first,second,boards):
    tested = {}
    for cap in (0,840):
        tasks = [request(k,p,7,cap) for k,p in boards.items()]
        first_rows = run_search(first,tasks)
        second_rows = run_search(second,tasks)
        compare(first_rows,second_rows)
        tested[str(cap)] = sha(first_rows)
    return tested


def audit(proof,comparison,out):
    exp = Trial("runtime")
    lock = exp.verified(comparison)
    boards = load(proof)
    panel = {k:v for k,v in boards.items() if k not in UNSUPPORTED}
    out.mkdir()
    files = [exp.root/"work.json",SCREEN,ROOT/"routes.cpp",Path("tools/check_dupre_runtime.py")]
    results = dict(sources={str(p):digest(p) for p in files},inputs=sha(panel),compilers={})
    base = comparison/"early"
    lean = comparison/"lean"
    for level in ("five","seven"):
        compare(lock["levels"][level]["early"]["rows"],lock["levels"][level]["lean"]["rows"])
    test = read(SCREEN)
    roots = read(base/"five.json")
    compare(test["results"],sha({k:roots[k] for k in PACKED}))
    print("All finite complete results equal",flush=True)
    for k,folder in (("early",base),("lean",lean)):
        exe,build = audit_build(out/k,source(folder),k=="lean")
        results["compilers"][k] = build
        actual = transcript(exe,panel)
        print(k,actual,flush=True)
        if k=="early": results["routes"] = actual
        else: compare(results["routes"],actual)
    results["cuts"] = compare_cuts(base/"checks",lean/"checks",boards)
    checked,_ = compile_checks(out/"lean",source(out/"lean"))
    # With validation forced back on, every search must produce the
    # identical response. This includes prompts, root order and work.
    rows = run_search(checked,[request(k,b) for k,b in boards.items()])
    compare([roots[k] for k in boards],rows)
    results["five"] = sha(dict(zip(boards,rows)))
    long = read(base/"seven.json")
    from dupre_deeper_order import long_jobs
    jobs = long_jobs(boards)
    audit_rows = run(out/"lean",jobs)
    compare([long[t["id"]] for t in jobs],audit_rows)
    results["seven"] = sha({t["id"]:r for t,r in zip(jobs,audit_rows)})
    if ARCHIVE.exists(): compare(read(ARCHIVE),results)
    save(out/"validation.json",results)
    return results


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("proof","comparison","out"): parser.add_argument("--"+name,required=True,type=Path)
    args = parser.parse_args()
    audit(args.proof.resolve(),args.comparison.resolve(),args.out.resolve())

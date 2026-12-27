"""Test stale controllers, native builds and book data using disposable copies."""
import argparse
from pathlib import Path
import shutil

from check_dupre_lab_package import FIXTURES as PRIOR, damaged
from check_dupre_native import compare
from dupre_engine_cases import resource
from dupre_opening_package import ROOT, validate
from dupre_repertoire import BOOK
from dupre_supplement import digest, read, save
from run_dupre_slime_release import CHANGED, MISMATCH, process

FIXTURES = dict(PRIOR,opening=MISMATCH,book=CHANGED,omitted=MISMATCH)
TEST = ROOT/"invalid.gd"
ARCHIVE = ROOT/"invalid.json"


def change(package,folder,key):
    if key in PRIOR: return damaged(package,folder,key)
    bad = folder/key/package.name
    shutil.copytree(package,bad)
    if key=="opening":
        with (bad/"ordered/opening.gd").open("a") as stream: stream.write("\n")
        return bad
    path = bad/"build.json"
    meta = read(path)
    if key=="book": meta["inputs"][str(BOOK)] = "0"*64
    else: del meta["inputs"][str(BOOK)]
    save(path,meta)
    new = bad.parent/digest(path)
    bad.rename(new)
    return new


def check(godot,package,out):
    validate(package,godot)
    out.mkdir()
    jobs = []
    for key in FIXTURES:
        path = change(package,out,key)
        try: validate(path,godot)
        except (ValueError,FileNotFoundError): pass
        else: raise ValueError("Unaudited content accepted "+key)
        jobs.append(dict(id=key,scene=str(path/"preview.tscn")))
    save(out/"invalid.json",jobs)
    process(godot,Path.cwd(),out,["--script",resource(TEST),"--",out])
    records = read(out/"out.json")
    compare([dict(id=k,warning=w,disabled=True,regular=True,loaded=False,ready=True)
             for k,w in FIXTURES.items()],records)
    validate(package,godot)
    result = dict(release=package.name,test=digest(TEST),script=digest(Path(__file__)),
                  helper=digest(Path("tools/check_dupre_lab_package.py")),outcomes=records)
    save(out/"invalid-checked.json",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","package","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys))
    print(len(result["outcomes"]),"damaged copies rejected")

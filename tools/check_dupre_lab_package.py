"""Deliberately damage independent copies of a lab release. Never touch its files."""
import argparse
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_engine_cases import resource
from dupre_lab_package import CONFIG, LIB, ROOT, validate
from dupre_supplement import digest, read, save
from run_dupre_slime_release import CHANGED, MISMATCH, MISSING, process

FIXTURES = {"missing":MISSING,"library":MISMATCH,"config":MISMATCH,"controller":MISMATCH,
            "manifest":MISMATCH,"rules":CHANGED,"cpu":CHANGED,"abi":MISMATCH}
TEST = ROOT/"invalid.gd"
ARCHIVE = ROOT/"invalid.json"


def damaged(package,folder,key):
    bad = folder/key/package.name
    if key=="missing":
        shutil.copytree(package,bad,ignore=shutil.ignore_patterns(LIB))
    else:
        shutil.copytree(package,bad)
        path = bad/"build.json"
        if key in ("rules","cpu","abi"):
            meta = read(path)
            if key=="abi": meta["godot"] = "wrong version"
            else: meta["inputs"]["scripts/core/pure/classic_chess_core.gd" if key=="rules" else
                                "scripts/ai/chess_cpu_player.gd"] = "0"*64
            save(path,meta)
            new = bad.parent/digest(path)
            bad.rename(new)
            bad = new
        else:
            target = bad/{"library":LIB,"config":CONFIG,"controller":"ordered/ticket.gd",
                          "manifest":"build.json"}[key]
            with target.open("ab") as stream: stream.write(b"\n")
    return bad


def check(godot,package,out):
    validate(package,godot)
    out.mkdir()
    jobs = []
    for key in FIXTURES:
        path = damaged(package,out,key)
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
    result = dict(release=package.name,test=digest(TEST),script=digest(Path(__file__)),outcomes=records)
    save(out/"invalid-checked.json",result)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","package","out")
    for k in keys: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in keys))
    print(result["release"],len(result["outcomes"]),"damaged copies rejected")

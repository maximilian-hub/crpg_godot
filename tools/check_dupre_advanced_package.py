"""Test that damaged Advanced copies leave ordinary play and both menus usable."""
import argparse
from pathlib import Path
import shutil

from check_dupre_native import compare
import check_dupre_opening_package as openings
from dupre_advanced_package import ROOT, RESPONSES, validate
from dupre_engine_cases import resource
from dupre_supplement import digest, read, require, save
from run_dupre_slime_release import CHANGED, MISMATCH, process

ARCHIVE = ROOT/"invalid-checked.json"
RULES = {p.parent.name:p.relative_to(Path.cwd()).as_posix() for p in RESPONSES}
FIXTURES = dict(openings.FIXTURES, limit=MISMATCH, target=MISMATCH, floor=MISMATCH)
for key in RULES:
    FIXTURES[key] = CHANGED
    FIXTURES["omit_"+key] = MISMATCH


def mutate(data,key):
    if key=="limit": data["tested"]["caps"]["maximum"] = 20
    elif key=="target": data["tested"]["profiles"]["balanced"]["target"] = 0
    elif key=="floor": data["tested"]["profiles"]["maximum"]["pace_from"] = 5
    elif key in RULES: data["inputs"][RULES[key]] = "0"*64
    else:
        require(key.startswith("omit_"),"Unknown invalid case")
        del data["inputs"][RULES[key[5:]]]


def change(package,out,key):
    if key in openings.FIXTURES: return openings.change(package,out,key)
    path = out/key/package.name
    shutil.copytree(package,path)
    file = path/"build.json"
    data = read(file)
    mutate(data,key)
    save(file,data)
    result = path.parent/digest(file)
    require(result!=path,"No change for "+key)
    path.rename(result)
    return result


def report(release,rows):
    compare([dict(id=k,warning=w,disabled=True,regular=True,loaded=False,ready=True)
             for k,w in FIXTURES.items()],rows)
    files = [Path(__file__),openings.TEST,Path(openings.__file__),Path("tools/check_dupre_lab_package.py")]
    return dict(release=release,checks={p.name:digest(p) for p in files},outcomes=rows)


def check(godot,package,out):
    data = validate(package,godot)
    require("paced" in data["tested"]["components"],"Expected the paced worker")
    out.mkdir()
    jobs = []
    for key in FIXTURES:
        path = change(package,out,key)
        try: validate(path,godot)
        except (ValueError,FileNotFoundError): pass
        else: raise ValueError("Unexpected acceptance of "+key)
        jobs.append(dict(id=key,scene=str(path/"preview.tscn")))
    save(out/"invalid.json",jobs)
    process(godot,Path.cwd(),out,["--script",resource(openings.TEST),"--",out])
    result = report(package.name,read(out/"out.json"))
    compare(data,validate(package,godot))
    save(out/ARCHIVE.name,result)
    return result


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","package","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = check(*(getattr(args,k).resolve() for k in keys))
    print(len(result["outcomes"]),"damaged copies rejected")

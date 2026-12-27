"""Assemble a signed local candidate. Packaging never activates a launcher."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

from build_dupre_engine import LIB, ROOT as ENGINE, checked
from check_dupre_emergency import ARCHIVE as RESERVE
from check_dupre_native import compare
from dupre_finish import ARCHIVE as SEARCH
from dupre_supplement import digest, read, require, save
from dupre_wraith_package import CONFIG, FILES, LICENSE, dependencies, files, inputs, output, rules
from time_dupre_finish import ARCHIVE as PLAY

ROOT = ENGINE/"desktop"
CACHE = Path(".cache/dupre_lab")
APP = "com.crpg.dupre.lab"
VERSION = "dupre-lab-1"
LAUNCH = Path("Play Dupre Lab.command")
PAYLOAD = {name:ROOT/("extension.txt" if name==CONFIG else name)
           for name in FILES if name not in (LIB,LICENSE)}
TESTED = ROOT/"release.json"


def version():
    library, = {t["library"] for t in read(PLAY)["builds"]["after"].values()}
    return dict(source=read(SEARCH)["source"],worker=library,search=digest(SEARCH),clock=digest(PLAY))


def assets():
    labels = {name:digest(p) for name,p in PAYLOAD.items()}
    for k,v in read(RESERVE)["build"]["controller"].items():
        compare(v,labels["ordered/"+k],"Changed emergency controller")
    return labels


def valid(release):
    require(len(release)==64 and all(c in "0123456789abcdef" for c in release),"Invalid lab release")
    return release


def validate(path,godot):
    release = valid(path.name)
    compare(release,digest(path/"build.json"))
    data = read(path/"build.json")
    compare(VERSION,data["version"])
    compare(version(),data["tested"])
    compare(output(godot,"--version"),data["godot"])
    compare(rules(),data["rules"])
    compare(inputs(Path.cwd()),data["inputs"])
    compare(files(path),data["files"])
    for k,v in assets().items(): compare(v,data["files"][k],k)
    compare(data["dependencies"],dependencies(path/LIB))
    subprocess.run(["codesign","--verify","--strict",'-R=identifier "'+APP+'"',path/LIB],check=True)
    return data


def assemble(godot,engine,out,source=None):
    info = checked(engine,source) if source else checked(engine)
    ref = version()
    compare(ref["source"],info["source"])
    compare(ref["worker"],info["worker"]["library"])
    compare(output(godot,"--version"),info["worker"]["godot"])
    target = out/CACHE
    target.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        path = Path(tmp)/"build"
        (path/"ordered").mkdir(parents=True)
        for name,src in PAYLOAD.items(): shutil.copyfile(src,path/name)
        lib = path/LIB
        shutil.copyfile(engine/LIB,lib)
        lib.chmod(0o755)
        compare(ref["worker"],digest(lib))
        deps = dependencies(lib)
        license_file = Path(output("pkg-config","--variable=libdir","libcjson")).parent/"LICENSE"
        shutil.copyfile(license_file,path/LICENSE)
        subprocess.run(["codesign","--sign","-","--identifier",APP,lib],check=True)
        save(path/"build.json",dict(version=VERSION,tested=ref,files=files(path),godot=info["worker"]["godot"],
             rules=rules(),inputs=inputs(Path.cwd()),dependencies=deps))
        release = digest(path/"build.json")
        final = target/release
        if not final.exists(): path.rename(final)
    validate(final,godot)
    return final


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","engine","out"): parser.add_argument("--"+k,required=True,type=Path)
    args = parser.parse_args()
    result = assemble(args.godot.resolve(),args.engine.resolve(),args.out.resolve())
    print(result.name)

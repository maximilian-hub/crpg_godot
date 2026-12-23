"""Stage a verified local development worker for the opt-in desktop scene."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save
from probe_dupre_native_desktop import DESKTOP, host_files, rules
from run_dupre_native_generator import output
from run_dupre_native_worker import ARCHIVE, sources

CACHE = Path(".cache/dupre_preview")
LIB = "libdupre_worker.dylib"
CONFIG = "worker.gdextension"


def install(folder):
    results = read(folder/"checks.json")
    archived = read(ARCHIVE)
    compare(results["protocol"],archived["protocol"])
    compare(results["protocol"]["sources"],sources())
    compare(read(DESKTOP/"smoke.json")["files"],host_files())
    compare(results["mirrors"],archived["mirrors"])
    compare([t["decisions"] for t in results["trials"]],[t["decisions"] for t in archived["trials"]])
    native = results["worker"]
    require(native["archs"]==["x86_64"] and digest(folder/LIB)==native["library"]
            and digest(folder/CONFIG)==native["config"]==archived["worker"]["config"],
            "Run the Intel Mac worker checks before installing")
    compare(read(DESKTOP/"smoke.json")["rows"]["automatic"]["preview"]["rules"],rules())
    license_file = Path(output("pkg-config","--variable=libdir","libcjson")).parent/"LICENSE"
    CACHE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as work:
        target = Path(work)
        for file in [LIB,CONFIG]:
            shutil.copyfile(folder/file,target/file)
        lib = target/LIB
        lib.chmod(0o755)
        subprocess.run(["codesign","--sign","-","--identifier","com.crpg.dupre.preview",lib],check=True)
        subprocess.run(["codesign","--verify","--strict",lib],check=True)
        deps = output("otool","-L",lib).splitlines()[2:]
        require(deps and all(s.strip().startswith(("/usr/lib/","/System/")) for s in deps),str(deps))
        shutil.copyfile(license_file,target/"cJSON-LICENSE.txt")
        files = {str(f):digest(f) for f in Path("scripts/core/pure").glob("*.gd")}
        for path in ("scripts/ai/chess_cpu_player.gd","scripts/ai/dupre_ai_brain.gd",
                     "tools/dupre_native/worker/ticket.gd","tools/dupre_native/worker/cpu.gd"):
            files[path] = digest(Path(path))
        save(target/"build.json",dict(build=digest(lib),config=digest(target/CONFIG),rules=rules(),
                                      inputs=files,worker=native["library"],godot=native["godot"]))
        for file in [LIB,CONFIG,"cJSON-LICENSE.txt","build.json"]:
            os.replace(target/file,CACHE/file)
    print("Installed local preview",digest(CACHE/LIB))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker",type=Path,required=True)
    install(parser.parse_args().worker.resolve())

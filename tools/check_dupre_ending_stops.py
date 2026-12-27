"""Trip a clock and a cancellation at every read in the exact Classic player."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess

from build_dupre_engine import CORE,files
from build_dupre_ending_trial import layout
from check_dupre_ending_trial import ARCHIVE as PLAYER
from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH,apply
from dupre_supplement import digest,read,require,save,sha
from run_dupre_native_generator import compile_driver
from solve_dupre_endings import ROOT

ARCHIVE = ROOT/"stops.json"
CUT = ROOT/"cut.cpp"
CLOCK = DEPTH/"ticks.patch"


def check(book,trial,out):
    compare(layout(trial,book),read(PLAYER)["trial"])
    out.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=out) as temp:
        folder = Path(temp)
        src = folder/"src"
        shutil.copytree(trial/"src",src)
        apply(src,CLOCK)
        modified = sha(files(src))
        sources = ["-I",src,CUT,*(src/k for k in CORE if k not in ("search_wire.cpp","codec.cpp"))]
        exe,info = compile_driver(folder,True,sources=sources,name="interrupt")
        r = subprocess.run([exe],capture_output=True,text=True,timeout=90)
        require(r.returncode==0 and not r.stderr,r.stderr[-1200:])
        n = int(r.stdout)
        require(n>=100,"Incomplete clock probe")
        return dict(build=modified,compiler=info["compiler"],flags=info["flags"],
                    player=digest(PLAYER),script=digest(Path(__file__)),clock=digest(CLOCK),
                    driver=digest(CUT),cases=10,deadlines=n,cancellations=n)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("book","trial","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = check(args.book.resolve(),args.trial.resolve(),args.out.resolve())
    save(args.out/ARCHIVE.name,result)
    print(result["cases"],result["deadlines"],result["cancellations"])

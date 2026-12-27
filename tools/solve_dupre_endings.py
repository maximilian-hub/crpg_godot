"""Build and verify the three-man Classic results with the measured Openings rules."""
import argparse
from collections import Counter
from pathlib import Path
import os
import subprocess

from build_dupre_book import players
from build_dupre_engine import ROOT as ENGINE
from check_dupre_native import compare
from dupre_supplement import digest,read,require,save,sha

ROOT = ENGINE/"endings"
PLAN = ROOT/"plan.json"
ARCHIVE = ROOT/"solution.json"
BANDS = {"bare":(0,1),"queen":(1,65),"rook":(65,129),"bishop":(129,193),
         "knight":(193,257),"pawn":(257,305),"initial":(305,313),"castle":(313,315)}
STRIP = 8192
SIZE = 315*STRIP
VALID = 2*64*63 + 312*2*63*62 + 2*2*62
INVALID = -128
FLAGS = ["-std=c++17","-Wall","-Wextra","-Werror","-O3"]


def identity(book):
    app = players(book)[2]
    cxx = os.environ.get("CXX","clang++")
    code = [ROOT/"solve.cpp",ROOT/"classic.hpp",PLAN,Path(__file__)]
    return dict(source=app["source"],code={p.name:digest(p) for p in code},
                compiler=subprocess.check_output([cxx,"--version"],text=True).splitlines()[0],flags=FLAGS)


def table(path):
    values = memoryview(path.read_bytes()).cast("b")
    compare(SIZE,len(values))
    return values


def group(values,label):
    low,high = BANDS[label]
    start,end = low*STRIP,high*STRIP
    result = {}
    for actor in (0,1):
        entries = values[start+actor:end:2]
        hist = Counter(entries)
        hist.pop(INVALID,None)
        longest = max(hist)
        resisted = min(hist)
        def first(v): return start+actor+2*next(i for i,x in enumerate(entries) if x==v)
        result[("own","other")[actor]] = dict(n=sum(hist.values()),
             wins=sum(n for k,n in hist.items() if k>0),holds=hist[0],
             losses=sum(n for k,n in hist.items() if k<0),
             maximum=longest,minimum=resisted,examples=[first(longest),first(resisted)],
             distribution={str(k):hist[k] for k in sorted(hist)})
    return result


def description(path):
    cells = table(path)
    groups = {label:group(cells,label) for label in BANDS}
    total = sum(v["n"] for band in groups.values() for v in band.values())
    compare(VALID,total)
    return dict(positions=total,bytes=len(cells),values=digest(path),summary=groups)


def verified(book,out):
    report = read(out/ARCHIVE.name)
    compare(identity(book),report["build"])
    compare(digest(out/"solve"),report["binary"])
    compare(report["table"]["values"],digest(out/"classic.bin"))
    compare(report,read(ARCHIVE))
    return report


def build(book,out):
    out.mkdir()
    info = identity(book)
    exe = out/"solve"
    data = out/"classic.bin"
    src = book/"src"
    cxx = os.environ.get("CXX","clang++")
    subprocess.run([cxx,*FLAGS,"-I",src,ROOT/"solve.cpp",src/"moves.cpp",src/"resolve.cpp","-o",exe],
                   check=True,timeout=120)
    lines = []
    for task in ("solve","verify"):
        print(task,flush=True)
        lines.extend(subprocess.check_output([exe,task,data],text=True,timeout=600).splitlines())
        print(lines[-1][:140],flush=True)
    compare(len(lines),4)
    white,black = [line.split() for line in lines[-2:]]
    compare(["white","black"],[white[0],black[0]])
    compare(white[1:],black[1:])
    compare(int(white[1]),VALID)
    cells = table(data)
    hist = Counter(cells)
    hist.pop(INVALID)
    compare({str(k):v for k,v in hist.items()},{x:int(y) for x,y in (q.split(":") for q in white[3:])})
    report = dict(build=info,binary=digest(exe),checks=sha(lines),edges=int(white[2]),
                  table=description(data))
    save(out/ARCHIVE.name,report)
    return report


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("book","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    result = build(args.book.resolve(),args.out.resolve())
    print("Verified",result["table"]["positions"],result["edges"])

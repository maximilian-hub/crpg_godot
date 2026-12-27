"""Reproduce an archived lab engine in a new directory. Normal builds use the editable source."""
import argparse
from pathlib import Path
import shutil

from build_dupre_engine import ROOT, files
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_engine_baseline import verified
from dupre_supplement import read, sha


def snapshot(baseline,name,out):
    info = verified(baseline)
    record = ROOT/name
    expected = read(record/("rules.json" if name in {"passes","minotaur"} else "checks.json"))["source"]
    origin = baseline/"standalone"
    compare(info["build"]["files"],files(origin))
    shutil.copytree(origin,out)
    apply(out,record/"changes.diff")
    compare(expected,sha(files(out)))
    return expected


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--revision",choices=sorted(p.parent.name for p in ROOT.glob("*/changes.diff")),required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    print(snapshot(args.baseline.resolve(),args.revision,args.out.resolve()))

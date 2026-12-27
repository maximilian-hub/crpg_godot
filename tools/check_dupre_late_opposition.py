"""Challenge each new pair of outcomes from the deferred memory comparison."""
import argparse
from pathlib import Path

from build_dupre_book import players
from check_dupre_late_memory import ARCHIVE as TEST, PLAN, setup
from check_dupre_native import compare
from dupre_supplement import digest, read, save, sha
from review_dupre_alternatives import challenge, original

ARCHIVE = TEST.parent/"late-opposition.json"


def compare_responses(godot,book,trial,source,out):
    study = read(TEST)
    compare(study,read(source/TEST.name))
    compare(study["version"],setup(godot,book,trial))
    compare(digest(PLAN),study["plan"])
    raw = read(source/"positions.json")
    compare(study["positions"],sha(raw))
    choices,boards = {},{}
    for k,v in study["changed"].items():
        choices[k] = dict(v,players={})
        for role,r in v["players"].items():
            b = raw[r["board"]]
            code = sha(b)
            compare(b,boards.setdefault(code,b))
            choices[k]["players"][role] = dict(r,board=code)
    out.mkdir(exist_ok=True)
    data = challenge(godot,players(book)[0],out,choices,boards,original,"experiment")
    save(out/ARCHIVE.name,dict(trial=digest(TEST),script=digest(Path(__file__)),results=data))
    print(data["summary"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","trial","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    compare_responses(*(getattr(args,k).resolve() for k in keys))

"""Give the opponent new five, six and seven ply searches after each distinct departure."""
import argparse
from pathlib import Path

from check_dupre_loops import ARCHIVE as VISITS
from check_dupre_restarts import ARCHIVE as PURSUITS, ARMS
from dupre_supplement import digest,save
from review_dupre_development import challenge

STUDIES = {"memory":(VISITS,("experiment",)),"pursuit":(PURSUITS,ARMS)}


def review(tag,godot,book,source,out):
    dataset,players = STUDIES[tag]
    record = challenge(godot,book,source,out,study=dataset,contenders=players)
    record.update(experiment=tag,driver=digest(Path(__file__)))
    save(out/"opposition.json",record)
    return record["summary"]


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",choices=tuple(STUDIES))
    keys = ("godot","book","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(review(args.study,*(getattr(args,k).resolve() for k in keys)))

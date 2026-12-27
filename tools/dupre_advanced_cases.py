"""Freeze the 587 control requests and 57 deeper questions independently of scratch paths."""
import argparse
import base64
from collections import Counter
import json
from pathlib import Path
import zlib

from check_dupre_native import compare
from dupre_advanced import ROOT
from dupre_nodes import ARCHIVE as SEARCH, TIMED, questions
from dupre_supplement import digest,read,require,save,sha

FIXTURE = ROOT/"positions.json"
TACTICS = ROOT/"tactics.json"


def groups():
    return read(TIMED)["groups"]


def header():
    answers = read(SEARCH)["results"]["both"]
    return dict(version=1,source=digest(SEARCH),groups=sha(groups()),
                requests={k:dict(n=a["tests"],digest=a["inputs"]) for k,a in answers.items()})


def checked(data):
    spec = header()["requests"]
    compare(["regression","work"],list(data))
    for k,rows in data.items():
        compare(spec[k],dict(n=len(rows),digest=sha(rows)))
    compare([587,57],list(map(len,data.values())))
    ids = [q["id"] for q in data["work"]]
    compare(57,len(set(ids)))
    compare(Counter(ids),Counter(k for group in groups().values() for k in group))
    return data


def load(path=FIXTURE):
    pack = read(path)
    compare(header(),pack["header"])
    raw = zlib.decompress(base64.b64decode(pack["zlib"],validate=True))
    require(len(raw)==pack["bytes"],"Truncated fixture")
    return checked(json.loads(raw))


def encode(baseline,book,direct,source,out):
    data = checked(questions(baseline,book,direct,source))
    raw = json.dumps(data,ensure_ascii=True,separators=(",",":")).encode()
    pack = dict(header=header(),bytes=len(raw),zlib=base64.b64encode(zlib.compress(raw,9)).decode())
    out.mkdir(exist_ok=True)
    path = out/FIXTURE.name
    save(path,pack)
    compare(data,load(path))
    print("Packed",len(raw),"as",path.stat().st_size,digest(path),flush=True)


def tactics(path=TACTICS):
    from check_dupre_pairs import ARCHIVE as GAMES
    from check_dupre_delay import LAST
    pack = read(path)
    compare([digest(GAMES),digest(LAST)],[pack["original"],pack["proof"]])
    data = json.loads(zlib.decompress(base64.b64decode(pack["zlib"],validate=True)))
    compare(pack["positions"],{k:sha(p) for k,p in data.items()})
    compare(["split102","raise18","cannon104"],list(data))
    return data


def extra(source,review,out):
    """Retain original decisions, including one expensive forced loss."""
    from check_dupre_pairs import ARCHIVE as GAMES
    from check_dupre_delay import LAST
    from play_dupre_pairs import restore
    records = read(GAMES)["series"]["games"]
    boards = {}
    for key,match,turn in (("split102","cannon-slime-white",102),("raise18","necromancer-necromancer-white",18)):
        task, = read(source/match/"in.json")
        info,rows = restore(source,match,task)
        compare(records[match],info)
        boards[key] = rows[turn-1]["public"]
    cases = read(review/"games.json")
    stamp = read(LAST)
    compare(stamp["inputs"],sha(cases))
    query = cases["cannon/maximum.white20-black20/15"]["query"]
    compare(2,stamp["distinct"][query["id"]]["proved"])
    boards["cannon104"] = query["position"]
    raw = json.dumps(boards,separators=(",",":")).encode()
    path = out/TACTICS.name
    save(path,dict(original=digest(GAMES),proof=digest(LAST),positions={k:sha(p) for k,p in boards.items()},
                   zlib=base64.b64encode(zlib.compress(raw,9)).decode()))
    compare(boards,tactics(path))
    print("Tactics",digest(path),flush=True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("baseline","book","direct","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--review",type=Path,help="Also archive tactics from the final-reply study")
    args = cli.parse_args()
    encode(*(getattr(args,k).resolve() for k in keys))
    if args.review: extra(args.source.resolve(),args.review.resolve(),args.out.resolve())

"""Allow verified development after a declined book proposal. Keep every book match."""
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_engine import build,checked,files
from check_dupre_native import compare
import dupre_after_rook as early
from dupre_deeper import apply
from dupre_grants import primary
from dupre_supplement import digest,read,require,sha

ROOT = early.ROOT
PLAN = ROOT/"declined.json"
PATCH = ROOT/"declined.patch"
ARCHIVE = ROOT/"declined-checked.json"
COMBINED = ROOT/"declined-combined.json"
GAMES = ROOT/"declined-games.json"
LABEL = "declined"
CASES = {"classic":("2733addc860e75aa9407186d1a64bc8afdc120ffc804a40c2b4c34a465ac1752","b8c6")}


def enable(folder):
    path = folder/"search.cpp"
    with TemporaryDirectory() as tmp:
        copy = Path(tmp)/path.name
        copy.write_bytes(path.read_bytes())
        apply(copy.parent,PATCH)
        require(copy.read_bytes()!=path.read_bytes(),"Missing book exception")
        path.write_bytes(copy.read_bytes())


def prepare(base,src):
    compare(read(early.ARCHIVE)["version"]["source"],early.prepare(base,src))
    enable(src)
    return sha(files(src))


def setup(godot,book,trial):
    trial.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        expected = prepare(book/"src",Path(tmp)/"src")
    src,engine = trial/"src",trial/"engine"
    if not src.exists(): prepare(book/"src",src)
    compare(expected,sha(files(src)))
    if not engine.exists(): build(engine,src,godot=godot)
    data = checked(engine,src)
    compare(expected,data["source"])
    return dict(source=expected,binary=data["drivers"]["checks"]["binary"],worker=data["worker"]["library"],
                patch=digest(PATCH),plan=digest(PLAN),parent=read(early.ARCHIVE)["version"]["source"])


def ordinary(q):
    return {k:v for k,v in q.items() if k!="opening"}


def eligible(q,r):
    return ("opening" in q and r["stop"]!="book" and early.eligible(ordinary(q),r) and
            primary(q["opening"]["action"])!=primary(r["iterations"][-1]["line"][0]))


def inspect(q,r):
    require(eligible(q,r),"Book recommendation or ineligible turn")
    require(primary(q["opening"]["action"])!=primary(r["line"][0]),"Disguised book match")
    early.inspect(ordinary(q),r)


def same(q,before,r):
    inspect(q,r)
    early.same(ordinary(q),before,r)

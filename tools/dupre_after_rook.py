"""Require a safe equal developing move before switching away from an opening rook."""
from pathlib import Path
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_engine import build,checked,files
from build_dupre_development import ROOT
from check_dupre_native import compare
import dupre_advanced_ties as ties
from dupre_deeper import apply
from dupre_supplement import digest,read,require,sha

PLAN = ROOT/"after.json"
PATCH = ROOT/"after.patch"
ARCHIVE = ROOT/"after-checked.json"
COMBINED = ROOT/"after-combined.json"
GAMES = ROOT/"after-games.json"
LABEL = "after"


def enable(src):
    # Verify the patch against a temporary copy. Do not distribute patch backups.
    path = src/"search.cpp"
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/path.name).write_bytes(path.read_bytes())
        apply(root,PATCH)
        changed = (root/path.name).read_bytes()
    require(changed!=path.read_bytes(),"Missing development rule")
    path.write_bytes(changed)


def prepare(base,src):
    compare(read(ties.ARCHIVE)["version"]["source"],ties.prepare(base,src))
    enable(src)
    return sha(files(src))


def setup(godot,book,trial):
    with TemporaryDirectory() as tmp:
        expected = prepare(book/"src",Path(tmp)/"src")
    parent = players(book)[2]
    trial.mkdir(exist_ok=True)
    src,engine = trial/"src",trial/"engine"
    if not src.exists(): prepare(book/"src",src)
    compare(expected,sha(files(src)))
    if not engine.exists(): build(engine,src,godot=godot)
    info = checked(engine,src)
    compare(expected,info["source"])
    return dict(source=expected,patch=digest(PATCH),parent=parent["source"],plan=digest(PLAN),
                worker=info["worker"]["library"],binary=info["drivers"]["checks"]["binary"])


def piece(p,m):
    found, = [u for u in p["pieces"] if u["id"]==m["piece_id"]]
    return found


def eligible(q,r):
    if "opening" in q or "tried" in q or q.get("exact") or r.get("depth",0)<6: return False
    p = q["position"]
    if p["global_turn_number"]>8 or len(p["pieces"])<24 or p.get("autonomous_entities"): return False
    original = r["iterations"][-1]["line"][0]
    rook = piece(p,original)
    return (r["verification"]=="none" and rook["type"]=="rook" and not original["kind"] and
            rook["color"]==p["current_turn"] and original["from"]==rook["coordinate"] and
            len(original["path"])==1 and not any(u["coordinate"]==original["target"] for u in p["pieces"]))


def inspect(q,r):
    require(eligible(q,r),"Ineligible rook review")
    meta = r["variation"]
    require(set(meta)=={"work","probes","limited","changed"} and
            all(type(meta[k]) is bool for k in ("limited","changed")) and
            all(type(meta[k]) is int for k in ("work","probes")),"Invalid variation fields")
    normal = ties.normal(r)
    require(r["stop"] in ("","target","work","clock") and r["depth"]==r["attempted"],"Incomplete lead")
    compare(r["value"],r["iterations"][-1]["score"])
    require(normal["resolutions"]>=r["iterations"][-1]["resolutions"] and
            0<=meta["probes"]<=len(r["root_rows"]) and
            0<meta["work"]<=min(normal["resolutions"]//2,ties.CAP),"Invalid development work")
    if meta["limited"]:
        compare([min(normal["resolutions"]//2,ties.CAP),False],[meta["work"],meta["changed"]])
    if not meta["changed"]:
        compare(normal["line"],r["line"])
        return
    require(meta["probes"] and r["status"]=="completed" and r["stop"] in ("","target"),
            "Unfinished development")
    a = r["line"][0]
    p = q["position"]
    u = piece(p,a)
    home = 7 if p["current_turn"]=="white" else 0
    require(a["kind"]==0 and len(a["path"])==1 and len(r["line"])<=r["depth"] and
            not u["has_moved"] and not u["granted_movement_types"] and
            u["color"]==p["current_turn"] and u["coordinate"]==a["from"] and
            not any(v["coordinate"]==a["target"] for v in p["pieces"]),"Nonquiet alternative")
    if u["type"]=="pawn":
        require(a["from"][0]==(6 if home==7 else 1) and a["from"][1] in (3,4)
                and a["target"][1]==a["from"][1],"Noncentral pawn")
        bishop = [home,2 if a["from"][1]==3 else 5]
        require(any(v["coordinate"]==bishop and v["type"]=="bishop" and v["color"]==u["color"]
                    for v in p["pieces"]),"No bishop behind the pawn")
    else:
        require(u["type"] in ("knight","bishop") and a["from"][0]==home and
                0<a["target"][1]<7,"Unexpected development")
    require(dict(action=a,value=r["value"],bound="upper") in r["root_rows"],"Missing tied bound")


def same(q,old,new):
    if "variation" not in new:
        compare(old,new)
        return
    inspect(q,new)
    restored = ties.normal(new)
    for k in ("depth","attempted","iterations","tables","root_rows","line","value","verification","resolutions"):
        compare(old[k],restored[k],k)
    compare(old.get("estimated_work"),new.get("estimated_work"))
    if new["stop"] not in ("work","clock"):
        compare([old["status"],old["stop"]],[new["status"],new["stop"]])

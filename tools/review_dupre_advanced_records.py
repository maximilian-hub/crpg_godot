"""Prepare blind seven-ply questions from explicitly supplied Advanced exports.

The optional second pass links recorded decisions and flag numbers. It never
uses comments as answers. Run from the project root after qualification.
"""
import argparse
from collections import Counter
from pathlib import Path

from check_dupre_native import compare
from dupre_advanced_package import TESTED
from dupre_native_coverage import request,notation
from dupre_supplement import digest,read,require,save,sha
from review_dupre_matches import frame_reports
from run_dupre_wraith_targets import integers

# The native reader requires each stream, but the observer must not learn
# any private generator state. This roster uses only public deterministic rules.
PUBLIC = {"archer_volley":"1","lunacy":"2","wraith_curse_mark":"3"}


def select(paths):
    """Keep the longest consistent history of a recording, including all flags on earlier saves."""
    games = {}
    for path in paths:
        require(path.is_file() and path.suffix==".crpggame","Specify individual .crpggame exports")
        record = integers(read(path))
        compare(["crpg_chess_record",2],[record["schema"],record["version"]])
        ident,frames = record["record_id"],record["frames"]
        require(isinstance(ident,str) and ident and len(frames)>1,"Missing game")
        fingerprints = []
        for i,f in enumerate(frames):
            compare(i,f["index"])
            fingerprints.append(sha([f["kind"],f["position"],f.get("action"),f.get("selections"),
                                     f.get("ai",{}).get("native_preview")]))
        key = sha(ident)
        item = games.setdefault(key,dict(prints=[],frames=[],copies=[]))
        n = min(len(item["prints"]),len(frames))
        require(item["prints"][:n]==fingerprints[:n],"Conflicting branches of the same recording")
        if n<len(frames): item.update(prints=fingerprints,frames=frames)
        item["copies"].append(path)
    return games


def clean(p):
    compare(set(PUBLIC),set(p["random_states"]))
    return dict(p,random_states=PUBLIC.copy())


def observe(ai,action,position,release):
    info = ai["native_preview"]
    compare(["development",release["release"],release["worker"],release["rules"]],
            [info[k] for k in ("study","release","build","rules")])
    require(info["player"]!="regular","This pairing used regular Dupré. Review supported Advanced games separately.")
    spec = release["version"]["profiles"][info["pace"]]
    compare([spec["depth"],spec["target"],spec["pace_from"]],
            [info[k] for k in ("depth_cap","target","pace_from")])
    compare([position["current_turn"]]*2,[action["color"],ai["color"]])
    player = info["player"]
    require(player in ("worker","emergency"),"Unknown controller")
    compare("dupre_experimental" if player=="worker" else "emergency",ai["brain_id"])
    hit = bool(info["book"].get("hit"))
    solved = info["verification"]=="tablebase"
    d = info["depth"]
    require(type(d) is int and 0<=d<=spec["depth"],"Invalid depth")
    require(not (hit and solved),"Conflicting decisions")
    if hit:
        require(d==0 and info["book_enabled"] and info["checked_plies"] in (5,6),"Invalid book credit")
    else:
        compare(0,info["checked_plies"])
    if solved: compare(0,d)
    if player=="emergency": require(info["fallback"] and d==0,"Invalid emergency")
    for k in ("work","elapsed_us"):
        require(type(info[k]) is int and info[k]>=0,"Invalid recorded cost")
    return dict(side=ai["color"],move=notation(action),source=player,book=hit,pace=info["pace"],
                depth=d,verification=info["verification"],stop=info["stop"],elapsed_us=info["elapsed_us"],
                work=info["work"],fallback=info["fallback"],variation=info.get("variation",{}))


def collect(games,release):
    questions,played = {},{}
    for label,game in sorted(games.items()):
        frames = game["frames"]
        turns = {}
        for i,f in enumerate(frames[1:],1):
            ai = f.get("ai",{})
            if "native_preview" not in ai:
                require(ai.get("brain_id")!="dupre_experimental","Missing native identity")
                continue
            compare("gameplay",f["kind"])
            p = clean(frames[i-1]["position"])
            case = sha(p)
            row = observe(ai,f["action"],p,release)
            # Never condition on the flag, answers, book, history, score or time.
            questions[case] = request(case,p,depth=7)
            turns[str(i)] = dict(row,case=case,action=f["action"],selections=f["selections"])
        require(turns,"No Advanced decisions in one of these recordings")
        played[label] = turns
    require(questions,"No questions")
    return [questions[k] for k in sorted(questions)],played


def leads(paths):
    rows = set()
    for path in paths:
        record = integers(read(path))
        for flag in frame_reports(record,path.stem):
            i = flag["flagged_frame"]
            require(type(i) is int and 0<=i<len(record["frames"]),"Flag outside recording")
            rows.add(i)
    return sorted(rows)


def survey(paths,release,out,*,reveal=False):
    # The questions cannot distinguish changes to the final decision, notes
    # or controller metadata. Bind both passes to the same set of exports
    # without exposing filenames, record identities or comments to search.
    files = tuple(paths)
    def seal():
        return sha(sorted(digest(p) for p in files))
    sealed = seal()
    link = out/"exports.json"
    if reveal:
        require(read(link)==sealed,"The supplied exports changed after the blind pass")
    games = select(files)
    questions,played = collect(games,release)
    path = out/"blind.json"
    if not reveal:
        compare(sealed,seal())
        out.mkdir()
        save(link,sealed)
        save(path,questions)
        return dict(positions=len(questions),blind=sha(questions))
    compare(questions,read(path))
    destination = out/"played.json"
    require(not destination.exists() and not destination.is_symlink(),"Use a fresh review")
    rows = [r for turns in played.values() for r in turns.values()]
    summary = dict(games=len(games),decisions=len(rows),positions=len(questions),
                   advice=sum(r["book"] for r in rows),emergency=sum(r["source"]=="emergency" for r in rows),
                   depths=Counter(str(r["depth"]) for r in rows if r["verification"]=="none" and r["depth"]),
                   solved=sum(r["verification"]=="tablebase" for r in rows),
                   over_seven=sum(r["elapsed_us"]>7_000_000 for r in rows))
    recordings = {k:dict(flags=leads(games[k]["copies"]),turns=v) for k,v in played.items()}
    compare(sealed,seal())
    save(destination,dict(blind=sha(questions),release=release["release"],summary=summary,recordings=recordings))
    return summary


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--reveal",action="store_true",help="Link decisions after independent analysis")
    parser.add_argument("records",type=Path,nargs="+")
    opt = parser.parse_args()
    print(survey(opt.records,read(TESTED),opt.out,reveal=opt.reveal))

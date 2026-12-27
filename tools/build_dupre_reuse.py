"""Make isolated search trials from the verified seven-ply Openings source."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_engine import ROOT as ENGINE,build,checked,files
from build_dupre_horizon import replace
from check_dupre_native import compare
from dupre_supplement import digest,read,require,save,sha

ROOT = ENGINE/"reuse"
PLAN = ROOT/"plan.json"
ARMS = ("passage","carry","window")


def insert(code,where,body):
    return replace(code,where,body+"\n"+where)


def passage(code,body):
    code = insert(code,"// A slot index is a hint",body+"\n")
    return replace(code,"!strict(e.board.last,b.last)","!interchangeable(e.board.last,b.last)")


def carry(code,body):
    code = insert(code,"    void poll() const {",body+"\n")
    code = replace(code,"        Line best;\n        Replies replies{};","        Replies replies{};")
    code = insert(code,"        const bool remember =",'''        Line best;
        const bool suggest = ply && left>=2 && ply+left>=3;
        const auto hint_tag = suggest ? memo::address(b,ply,0) : 0;
        auto advise = [&]() {
            if (!suggest) return;
            const Bound bound = initial.bound(best.score);
            if (initial.maximize ? bound != Bound::upper : bound != Bound::lower)
                advice.store(hint_tag,ply+left,best.moves[0].action);
        };''')
    code = insert(code,"                    if (remember) table.store(","                    advise();")
    code = insert(code,"\n        if (remember) table.store(","\n        advise();")
    return insert(code,"        if (!ply && out.iterations.size() >= 2 && b.pursuit.count)",'''        if (suggest && !ordered.empty() && ordered.front().category < 3) {
            if (const Action *first_hint = advice.probe(hint_tag,ply+left)) {
                auto it = std::find_if(ordered.begin(),ordered.end(),[&](const Ranked &r) {
                    return r.action == *first_hint;
                });
                if (it != ordered.end() && it != ordered.begin())
                    std::rotate(ordered.begin(),it,it+1);
            }
        }''')


def window(code,body):
    code = insert(code,"            Line child = explore(b,r.action,left,ply,probe,",body)
    return replace(code,"if (scout && child.score > local.lo && child.score < local.hi) {",
                   """if ((scout && child.score > local.lo && child.score < local.hi) ||
                (narrow && probe.bound(child.score) != Bound::exact)) {""")


def prepare(src,arms):
    require(arms and set(arms)<=set(ARMS) and len(set(arms))==len(arms),"Invalid search change")
    for arm in arms:
        unit = src/("memo.hpp" if arm=="passage" else "search.cpp")
        method = {"passage":passage,"carry":carry,"window":window}[arm]
        unit.write_text(method(unit.read_text(),(ROOT/(arm+".inc")).read_text().rstrip()))
    return sha(files(src))


def trial(arm,book,folder,compile_now):
    version = players(book)[2]
    place = folder/arm
    if compile_now:
        place.mkdir()
        shutil.copytree(book/"src",place/"src")
        prepare(place/"src",[arm])
        build(place/"engine",place/"src")
    measured = checked(place/"engine",place/"src")
    with TemporaryDirectory() as tmp:
        expected = Path(tmp)/"expected"
        shutil.copytree(book/"src",expected)
        compare(version["source"],sha(files(expected)))
        compare(prepare(expected,[arm]),measured["source"])
    return dict(parent=version["source"],source=measured["source"],compiler=measured["drivers"]["checks"],
                change=digest(ROOT/(arm+".inc")))


def trials(book,out,*,create=False):
    out.mkdir(exist_ok=True)
    marks = {}
    for arm in ARMS:
        marks[arm] = trial(arm,book,out,create and not (out/arm).exists())
    data = dict(arms=marks,protocol=digest(PLAN),script=digest(Path(__file__)))
    if create and not (out/"trials.json").exists(): save(out/"trials.json",data)
    compare(data,read(out/"trials.json"))
    return data


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("book","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    info = trials(args.book.resolve(),args.out.resolve(),create=True)
    print({k:v["source"] for k,v in info["arms"].items()})

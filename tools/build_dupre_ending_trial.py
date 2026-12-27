"""Add the compact, checked Classic answers to an isolated Openings player."""
import argparse
from pathlib import Path
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_book import players
from build_dupre_engine import LIB,build,checked,files
from build_dupre_horizon import replace
from check_dupre_endings import ARCHIVE as RULES
from check_dupre_native import compare
from dupre_supplement import digest,read,save,sha
from solve_dupre_endings import ARCHIVE as TABLE,FLAGS,ROOT,SIZE,STRIP,verified

PLAN = ROOT/"trial.json"
PREFIX = (ROOT/"classic.hpp",ROOT/"lookup.hpp")
BODY = ROOT/"root.inc"
PROBE = ROOT/"probe.cpp"
SCRIPT = Path(__file__)


def compact(raw):
    compare(SIZE,len(raw))
    take = [0]
    for base in [1,65,129,193]:
        take.extend(base+r*8+c for r in range(4) for c in range(r+1))
    take.extend(257+r*8+c for r in range(7) for c in range(4))
    compare(69,len(take))
    windows = [raw[i*STRIP:(i+1)*STRIP] for i in take]
    windows.extend(raw[i*STRIP+60*128:i*STRIP+61*128] for i in (313,314))
    packed = b"".join(windows)
    compare(565504,len(packed))
    return packed


def header(packed):
    # Decimal bytes in a generated temporary file. The deployed
    # library needs no runtime path to a writable table or file.
    lines = ["#pragma once",'#include "classic.hpp"',"namespace dupre::ending {",
             "inline constexpr Value data[] = {"]
    values = memoryview(packed).cast("b")
    lines.extend(",".join(map(str,values[i:i+128]))+"," for i in range(0,len(values),128))
    lines.extend(["};","}",""])
    return "\n".join(lines)


def extend(src):
    h = src/"search.hpp"
    text = replace(h.read_text(),"reply_win, strategy_win };","reply_win, strategy_win, tablebase };")
    h.write_text(replace(text,"    bool book{};","    bool book{};\n    int distance{};\n    std::vector<Row> solution;"))
    cpp = src/"search.cpp"
    text = replace(cpp.read_text(),'#include "memo.hpp"','#include "memo.hpp"\n#include "lookup.hpp"')
    text = replace(text,"    void run() {",BODY.read_text()+"\n    void run() {")
    text = replace(text,"        if (legal.empty()) throw Stop::unsupported;",
                  "        if (legal.empty()) throw Stop::unsupported;\n        if (solved_ending()) return;")
    cpp.write_text(text)
    wire = src/"search_wire.cpp"
    text = replace(wire.read_text(),'"reply_win","strategy_win"};', '"reply_win","strategy_win","tablebase"};')
    wire.write_text(replace(text,"        const int depth = r.iterations.size();",'''        if (r.verification == Verification::tablebase) {
            const auto answer = record({{"outcome",text(r.distance>0 ? "win" : r.distance<0 ? "loss" : "hold")},
                                        {"distance",number(std::abs(r.distance))},
                                        {"options",number(r.solution.size())}});
            if (tables) cJSON_AddItemToObject(answer,"routes",rows(r.solution));
            cJSON_AddItemToObject(dst,"tablebase",answer);
        }
        const int depth = r.iterations.size();'''))


def identity(folder,book):
    version = players(book)[2]
    src = folder/"src"
    before,after = files(book/"src"),files(src)
    compare(read(TABLE)["build"]["source"],version["source"])
    compare(digest(TABLE),read(RULES)["table"])
    compare(["search.cpp","search.hpp","search_wire.cpp"],sorted(k for k,v in before.items() if after[k]!=v))
    compare(["classic.hpp","lookup.hpp","values.hpp"],sorted(set(after)-set(before)))
    fast,guard = [checked(folder/k,src) for k in ("engine","guard")]
    scripts = [PLAN,BODY,PROBE,*PREFIX,SCRIPT,TABLE,RULES]
    return dict(prior=version["source"],source=sha(after),scripts={p.name:digest(p) for p in scripts},
                optimized=fast["drivers"]["checks"]["binary"],sanitized=guard["drivers"]["checks"]["binary"],
                library=fast["worker"]["library"],bytes=[(p/"engine"/LIB).stat().st_size for p in (book,folder)])


def layout(folder,book):
    stamp = read(folder/"trial.json")
    compare(identity(folder,book),stamp["build"])
    return stamp


def build_player(godot,book,source,out):
    solution = verified(book,source)
    data = source/"classic.bin"
    packed = compact(data.read_bytes())
    out.mkdir()
    src = out/"src"
    shutil.copytree(book/"src",src,ignore=shutil.ignore_patterns("*.rej","*.orig"))
    for path in PREFIX: shutil.copyfile(path,src/path.name)
    (src/"values.hpp").write_text(header(packed))
    extend(src)
    with TemporaryDirectory(dir=out) as temp:
        prog = Path(temp)/"probe"
        subprocess.run([os.environ.get("CXX","clang++"),*FLAGS,"-I",src,PROBE,"-o",prog],
                       check=True,timeout=120)
        report = list(map(int,subprocess.check_output([prog,data],text=True,timeout=120).split()))
        compare([SIZE,len(packed)],report)
        print("Lookup checked",report,flush=True)
    build(out/"engine",src,godot=godot)
    build(out/"guard",src,sanitize=True)
    save(out/"trial.json",dict(build=identity(out,book),packed=sha(list(packed)),entries=report,
                               covered=solution["table"]["positions"]))
    return layout(out,book)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","book","source","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(build_player(*(getattr(args,k).resolve() for k in keys))["build"]["bytes"])

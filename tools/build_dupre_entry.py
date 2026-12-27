"""Allow the Classic ending solver to answer a covered search node inside a four-piece position."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_ending_trial import layout as parent
from build_dupre_engine import build, checked, files
from build_dupre_horizon import replace
from check_dupre_ending_trial import ARCHIVE as PLAYER
from check_dupre_native import compare
from dupre_supplement import digest, read, save, sha

ROOT = PLAYER.parent
PLAN = ROOT/"entry.json"
CODE = ROOT/"entry.inc"


def extend(src):
    # Preserve the size of a saved line. The worker and diagnostic wire
    # still use ordinary integers for counts. Only the native field shrinks.
    h = src/"search.hpp"
    text = replace(h.read_text(),"    int count{};\n    void prepend", """    static_assert(max_depth + 1 < 32768);
    std::int16_t count{};
    std::int16_t ending = -128; // signed distance for the actor at line end
    void prepend""")
    h.write_text(replace(text,"    int distance{};","    int distance{};\n    Total entries{};"))
    path = src/"search.cpp"
    key = "        if (!left || b.result != Result::ongoing) {"
    path.write_text(replace(path.read_text(),key,CODE.read_text()+key))
    path = src/"search_wire.cpp"
    text = replace(path.read_text(),'        cJSON_AddItemToObject(dst,"line",line(r.selected));','''        cJSON_AddItemToObject(dst,"line",line(r.selected));
        if (r.entries) cJSON_AddNumberToObject(dst,"ending_probes",r.entries);
        if (r.scored && r.selected.ending != -128)
            cJSON_AddNumberToObject(dst,"ending_distance",r.selected.ending);''')
    path.write_text(replace(text,'            cJSON_AddItemToObject(item,"line",line(it.line));','''            cJSON_AddItemToObject(item,"line",line(it.line));
            if (it.line.ending != -128)
                cJSON_AddNumberToObject(item,"ending_distance",it.line.ending);'''))
    return sha(files(src))


def copy(trial,dst):
    shutil.copytree(trial/"src",dst,ignore=shutil.ignore_patterns("*.orig","*.rej"))
    return extend(dst)


def layout(book,trial,out,*,godot=None):
    prior = parent(trial,book)
    src = out/"src"
    if godot and not src.exists():
        out.mkdir(exist_ok=True)
        copy(trial,src)
    with TemporaryDirectory() as tmp:
        expected = copy(trial,Path(tmp)/"candidate")
    compare(expected,sha(files(src)))
    if godot:
        if not (out/"engine").exists(): build(out/"engine",src,godot=godot)
        if not (out/"guard").exists(): build(out/"guard",src,sanitize=True)
    opt,guard = [checked(out/name,src) for name in ("engine","guard")]
    compare(expected,opt["source"])
    compare(expected,guard["source"])
    record = dict(input=sha(prior),source=expected,driver=digest(Path(__file__)),plan=digest(PLAN),
                  method=digest(CODE),optimized=opt["drivers"]["checks"],guard=guard["drivers"]["checks"],
                  library=opt["worker"]["library"],verification=digest(PLAYER))
    if godot and not (out/"trial.json").exists(): save(out/"trial.json",record)
    compare(record,read(out/"trial.json"))
    return record


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","trial","out"): cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    print(layout(args.book.resolve(),args.trial.resolve(),args.out.resolve(),godot=args.godot.resolve())["source"])

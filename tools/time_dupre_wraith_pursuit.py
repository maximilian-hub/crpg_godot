"""Repeat the equal-work comparison on the same two compiled engines."""
import argparse
from pathlib import Path
from resource import RUSAGE_CHILDREN, getrusage
from statistics import median

from check_dupre_native import compare
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_native_settlement import native
from run_dupre_wraith_pursuit import ARCHIVE


def child_seconds():
    usage = getrusage(RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def repeat(out):
    compare(read(ARCHIVE),read(out/"checks.json"))
    original = read(ARCHIVE.with_name("cost.json"))
    engines = [("mixed",out/"previous/checks"),("pursuit",out/"checks")]
    for name,exe in engines: compare(original[name],digest(exe))
    boards = {r["id"]:r["position"] for r in read(out/"inventory/grade.out")}
    tasks = [dict(position=boards[key.split(".")[0]],depth=5,work=-1,ms=-1,witness=True)
             for key in original["boards"]]
    compare(original["inputs"],sha(tasks))

    def sample(exe):
        start = child_seconds()
        data = native(exe,"search",tasks)
        cpu = child_seconds()-start
        compare(original["decisions"],sha(stable(data)))
        compare(original["resolutions"],sum(r["resolutions"] for r in data))
        return [r["iterations"][-1]["elapsed_us"] for r in data],cpu

    for _,exe in engines: sample(exe)
    pairs, seconds = [], []
    for i in range(6):
        pair, cpu = {}, {}
        for name,exe in engines:
            pair[name],cpu[name] = sample(exe)
        pairs.append(pair)
        seconds.append(cpu)
        print("Pair",i+1,sum(pair["mixed"]),sum(pair["pursuit"]),cpu,flush=True)
        engines.reverse()
    cost = dict(original,pairs=pairs,child_seconds=seconds,
                ratio=median(sum(p["pursuit"])/sum(p["mixed"]) for p in pairs),
                cpu_ratio=median(p["pursuit"]/p["mixed"] for p in seconds))
    save(out/"repeat.json",cost)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,required=True)
    folder = parser.parse_args().build.resolve()
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use an offline build folder")
    repeat(folder)

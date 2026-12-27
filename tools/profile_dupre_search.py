"""Collect a statistical CPU profile in an isolated macOS CLI search process."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

from build_dupre_engine import DRIVERS, compile_driver, files
from build_dupre_reuse import trials
from check_dupre_native import compare
from compare_dupre_reuse import ARCHIVE as WORK, ROOT, positions, request
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable

DRIVER = ROOT/"profile.cpp"
ARCHIVE = ROOT/"cpu.json"


def summarize(out):
    values = (out/"self.sample").read_text().splitlines()
    instructions = sorted({x for x in values if x.startswith("0x")})
    addresses = out/"addrs"
    addresses.write_text("\n".join(instructions)+"\n")
    text = subprocess.check_output(["atos","-o",out/"measure","-f",addresses],text=True)
    compare(len(instructions),len(text.splitlines()))
    symbols = dict(zip(instructions,text.splitlines()))
    functions,sites = Counter(),Counter()
    for pc in values:
        symbol = symbols.get(pc,pc.split()[-1])
        if pc.startswith("external "):
            label = "copy" if "memmove" in symbol or "memcpy" in symbol else "other external"
        else:
            method = symbol.split(" (in measure)")[0].replace("dupre::","").replace("(anonymous namespace)::","")
            label = method.split("(")[0]
            if "__sort" in label: label = "sort"
            elif "visit_as<" in label: label = label.split("visit_as<")[-1].split(",")[0].split(">")[0]
            elif "std::" in label: label = "other standard library"
            if label.startswith("0x"): label = "unknown"
        functions[label] += 1
        site = re.search(r"\(([^ )]+\.cpp:\d+)\)$",symbol)
        sites[site.group(1) if site else label] += 1
    require(len(values)>1000 and functions["evaluate"]>0,"No statistical sample")
    return dict(samples=len(values),instructions=len(symbols),functions=dict(functions.most_common()),
                sites=dict(sites.most_common(24)))


def profile(baseline,book,direct,source,builds,out):
    out.mkdir(exist_ok=True)
    arm = "passage"
    master = read(WORK)
    inputs = trials(book,builds)["arms"][arm]
    _,boards = positions(baseline,book,direct,source)
    jobs = {k:request(k,p,7,work=master["work"]) for k,p in boards.items()}
    compare(master["inputs"],sha(jobs))
    payload = [{k:v for k,v in t.items() if k!="id"} for t in jobs.values()]
    src = builds/arm/"src"
    compare(inputs["source"],sha(files(src)))
    flags = ["-gline-tables-only"]
    exe,meta = compile_driver(out,False,sources=[*flags,*(src/n for n in DRIVERS["checks"]),DRIVER],name="measure")
    with (out/"local.out").open("w") as result,(out/"self.sample").open("w") as log:
        subprocess.run([exe,"search"],input=json.dumps(payload),text=True,stdout=result,stderr=log,check=True,timeout=600)
    return report(out,meta["compiler"],inputs["source"])


def report(out,compiler,source):
    controls = read(WORK)["players"]["passage"]
    rows = stable(read(out/"local.out"))
    compare([r["output"] for r in controls.values()],[sha(v) for v in rows])
    return dict(source=source,controls=digest(WORK),script=digest(Path(__file__)),compiler=compiler,
                measure=digest(DRIVER),requests=len(rows),outputs=sha(rows),summary=summarize(out))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("baseline","book","direct","source","builds","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    args = cli.parse_args()
    info = profile(*(getattr(args,k).resolve() for k in keys))
    save(args.out/ARCHIVE.name,info)
    print(info["summary"]["samples"])

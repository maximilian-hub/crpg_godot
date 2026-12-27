"""Solve Classic positions with one extra per side into a fresh external directory."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
import zlib

from build_dupre_engine import ROOT as ENGINE
from check_dupre_native import compare
from check_dupre_trade_proof import ARCHIVE as TRADE
from dupre_lessons_transfer import ARCHIVE as HELD
from dupre_supplement import digest,read,require,save,sha
import solve_dupre_endings as base

ROOT = ENGINE/"four"
PLAN = ROOT/"plan.json"
DRIVER = ROOT/"retrograde.cpp"
REFERENCE = ROOT/"rooks.json"
ARCHIVE = ROOT/"distances.json"
FAMILIES = ("RB","RN","QQ","QR","QB","QN","RR","BB","BN","NN","QP","RP","BP","NP","PP")
STRIP = base.STRIP
INVALID = base.INVALID
ROOKS = FAMILIES[:2]


def shape(tag):
    require(tag in FAMILIES,"Unknown four-piece family")
    if tag=="PP": return 24*48*STRIP,24*47*62*61*2
    bands = 24 if tag[1]=="P" else 10
    return bands*64*STRIP,bands*63*62*61*2


def dependencies(tag):
    return FAMILIES[10:14] if tag=="PP" else FAMILIES[:10] if tag.endswith("P") else ()


def engine(book,source,cxx):
    earlier = base.verified(book,source)
    paths = (PLAN,DRIVER,ROOT/"index.hpp",base.ROOT/"classic.hpp")
    return dict(rules=earlier["build"]["source"],three=earlier["table"]["values"],
                code={p.name:digest(p) for p in paths},flags=base.FLAGS,
                compiler=subprocess.check_output([cxx,"--version"],text=True).splitlines()[0])


def build(book,source,out):
    out.mkdir(exist_ok=True)
    cxx = os.environ.get("CXX","clang++")
    header = engine(book,source,cxx)
    exe = out/"solve"
    if not (out/"build.json").exists():
        require(not exe.exists(),"Unmarked output file")
        src = book/"src"
        subprocess.run([cxx,*base.FLAGS,"-I",src,"-I",base.ROOT,DRIVER,
                        src/"moves.cpp",src/"resolve.cpp","-o",exe],check=True,timeout=180)
        save(out/"build.json",dict(version=header,solver=digest(exe)))
    info = read(out/"build.json")
    compare(info,dict(version=header,solver=digest(exe)))
    return info


def validate_raw(tag,raw):
    size,total = shape(tag)
    compare(size,len(raw))
    counts = Counter(memoryview(raw).cast("b"))
    compare(size-total,counts.pop(INVALID))
    require(sum(counts.values())==total and counts[1]>0,"Missing distances")
    require(all(v==0 or (v>0)==(v%2==1) for v in counts),"Wrong distance parity")
    compressed = zlib.compress(raw,6)
    require(raw==zlib.decompress(compressed),"Invalid compression")
    return dict(bytes=size,deflated=len(compressed),wins=sum(n for v,n in counts.items() if v>0),
                losses=sum(n for v,n in counts.items() if v<0),holds=counts[0],
                first=raw.index(max(counts)),last=raw.index(min(counts)%256),
                longest_win=max(counts),longest_loss=-min(counts),
                distribution={str(v):n for v,n in sorted(counts.items())})


def verify_prior(tag,raw,counts,trade,held):
    if tag=="RN":
        graph = read(HELD)["header"]["graphs"]["RN"]
        compare(graph,read(held/"RN/verified.json"))
        baseline,ref,goal = held/"RN/graph.bin",graph["values"],graph["counts"]
    else:
        compare("RB",tag)
        goal = read(TRADE)["graphs"]["rook"]
        baseline,ref = trade/"rook.bin",goal["binary"]
    compare(ref,digest(baseline))
    for k in ("states","edges","terminals","captures","promotions"): compare(goal[k],counts[k],k)
    compare(goal["unknown"],0)
    # Both old bounds must equal the sign of the new distance at every
    # valid index. Include empty slots, where an invalid mark is mandatory.
    values = bytes(v if v==128 else 255 if v>128 else int(v>0) for v in range(256))
    signs = raw.translate(values)
    require(baseline.read_bytes()==signs+signs,"Previous outcomes contradicted by "+tag)
    return ref


def parse(tag,log):
    records = {}
    fields = ("states","edges","terminals","captures","promotions","quiet")
    for line in log.splitlines():
        label,*parts = line.split()
        require(len(parts)==len(fields) and label not in records,"Unexpected solver report")
        records[label] = dict(zip(fields,map(int,parts)))
    compare(["solved","verified","reversed"],list(records))
    check = records["solved"]
    for v in records.values(): compare(check,v)
    compare(shape(tag)[1],check["states"])
    require(check["edges"]>check["states"] and min(check["terminals"],check["captures"],check["quiet"])>0,
            "Incomplete graph")
    compare(tag.endswith("P"),check["promotions"]>0)
    return check


def collect(info,source,out,trade,held,labels,run):
    records = {}
    for tag in labels:
        earlier = {d:records[d]["binary"] for d in dependencies(tag)}
        path = out/(tag+".bin")
        mark = out/(tag+".json")
        record = dict(build=sha(info),dependencies=earlier,tag=tag)
        if run and not mark.exists():
            require(not path.exists(),"Unverified existing solution "+tag)
            print("Starting",tag,flush=True)
            with TemporaryDirectory(dir=out) as tmp:
                dest = Path(tmp)
                for d in earlier: os.link(out/(d+".bin"),dest/(d+".bin"))
                start = time.monotonic()
                proc = subprocess.run([out/"solve",tag,source/"classic.bin",dest],
                                      capture_output=True,text=True,timeout=7200)
                require(not proc.returncode and not proc.stderr,str(proc.returncode)+" "+proc.stderr[-650:])
                elapsed = round(time.monotonic()-start,3)
                counts = parse(tag,proc.stdout)
                output = dest/path.name
                raw = output.read_bytes()
                data = validate_raw(tag,raw)
                prior = verify_prior(tag,raw,counts,trade,held) if tag in ROOKS else ""
                record.update(binary=digest(output),counts=counts,data=data,reference=prior)
                output.rename(path)
                save(mark,record)
                print(tag,counts["states"],counts["edges"],data["longest_win"],data["longest_loss"],
                      data["deflated"],elapsed,flush=True)
        else:
            prior = read(mark)
            for k,v in record.items(): compare(v,prior[k])
            record = prior
            compare(record["binary"],digest(path))
            if tag in ROOKS:
                compare(record["reference"],verify_prior(tag,path.read_bytes(),record["counts"],trade,held))
        records[tag] = record
    return records


def report(info,records):
    count = Counter()
    for record in records.values():
        count.update(record["counts"])
        count.update({k:record["data"][k] for k in ("wins","losses","holds","bytes","deflated")})
    compare(count["states"],count["wins"]+count["losses"]+count["holds"])
    return dict(build=info,code=digest(Path(__file__)),previous=digest(TRADE),held=digest(HELD),
                totals=dict(count),families=records)


def verify(book,source,out,trade,held,archive=ARCHIVE):
    info = read(out/"build.json")
    compare(info["version"],engine(book,source,os.environ.get("CXX","clang++")))
    compare(info["solver"],digest(out/"solve"))
    labels = ROOKS if archive.name==REFERENCE.name else FAMILIES
    result = report(info,collect(info,source,out,trade,held,labels,False))
    compare(result,read(out/archive.name))
    compare(result,read(archive))
    return result


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("book","source","out","trade","held"): cli.add_argument("--"+key,type=Path,required=True)
    cli.add_argument("--rooks",action="store_true",help="Only solve and cross-check RB and RN")
    cli.add_argument("--verify",action="store_true")
    args = cli.parse_args()
    book,source,out,trade,held = [getattr(args,k).resolve() for k in ("book","source","out","trade","held")]
    archive = REFERENCE if args.rooks else ARCHIVE
    if args.verify: result = verify(book,source,out,trade,held,archive)
    else:
        info = build(book,source,out)
        result = report(info,collect(info,source,out,trade,held,ROOKS if args.rooks else FAMILIES,True))
        if not (out/archive.name).exists(): save(out/archive.name,result)
        compare(result,read(out/archive.name))
    print(result["totals"])

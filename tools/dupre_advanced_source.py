"""Archive a checked Advanced revision for a clean build after source edits."""
import argparse
import base64
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

from build_dupre_engine import ROOT as ENGINE, files
from check_dupre_native import compare
from dupre_advanced import ROOT, check
from dupre_supplement import digest, read, require, save, sha

SOURCE = ROOT/"native.json"
COMPOSITION = ROOT/"composition.json"
CURRENT = ENGINE/"src"


def inventory(data,expected):
    require(isinstance(data,dict) and data,"Missing native source")
    for name in data:
        require(Path(name).name==name and Path(name).suffix in (".hpp",".cpp")
                and name.isascii() and ".." not in name,"Unexpected source path")
    compare(expected["files"],data)
    compare(expected["source"],sha(data))


def restore(out,archive=SOURCE,composition=COMPOSITION):
    expected = read(composition)
    record = read(archive)
    compare(digest(composition),record["composition"])
    raw = zlib.decompress(base64.b64decode(record["zlib"],validate=True))
    compare(record["length"],len(raw))
    units = json.loads(raw)
    inventory(expected["files"],expected)
    compare(list(expected["files"]),list(units))
    out.mkdir()
    for name,text in units.items(): (out/name).write_text(text)
    inventory(files(out),expected)
    return out


def freeze(book,table,build,out):
    """Store editable text only. Do not rely on the signatures of an installed binary."""
    spec = read(build/"expected.json")
    options = list(spec["components"])[1:]
    compare(spec,check(book,table,options,build))
    require({"defense","paced","both","retained","classic","rescue","split"}<=set(options),
            "Missing controls for Advanced")
    folder = build/"src"
    inventory(files(folder),spec)
    raw = json.dumps({name:(folder/name).read_text() for name in spec["files"]},
                     separators=(",",":"),ensure_ascii=True).encode()
    out.mkdir(exist_ok=True)
    archive,composition = out/SOURCE.name,out/COMPOSITION.name
    require(not archive.exists() and not composition.exists(),"Select a fresh archive")
    save(composition,spec)
    save(archive,dict(composition=digest(composition),length=len(raw),
                      zlib=base64.b64encode(zlib.compress(raw,9)).decode()))
    with TemporaryDirectory(dir=out) as temp:
        verify = restore(Path(temp)/"src",archive,composition)
        compare(files(folder),files(verify))
    return spec["source"]


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--archive",action="store_true",help="Freeze the selected build instead of extracting it")
    for key in ("book","table","build"): cli.add_argument("--"+key,type=Path)
    args = cli.parse_args()
    if args.archive:
        require(args.book and args.table and args.build,"Need the three verified inputs")
        print(freeze(args.book,args.table,args.build,args.out))
    else:
        print(sha(files(restore(args.out))))

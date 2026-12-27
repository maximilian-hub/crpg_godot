"""Build a separate Advanced desktop preview. Installation and release are separate steps."""
import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from build_dupre_engine import LIB,ROOT as ENGINE,checked
from build_dupre_horizon import replace
from build_dupre_loops import MEMORY
from check_dupre_native import compare
from dupre_advanced import ROOT,SOURCES,check
from dupre_advanced_budget import settings
from dupre_advanced_replay import CONTROLLER,POLICY
from dupre_deeper import apply
from dupre_lab_package import LICENSE,dependencies,output,rules,valid
import dupre_opening_package as parent
from dupre_supplement import digest,read,require,save,sha
from time_dupre_root_order import stamp

CACHE = Path(".cache/dupre_advanced")
LAUNCH = Path("Play Dupre Advanced.command")
TESTED = ROOT/"release.json"
PANEL = ROOT/"panel.patch"
VERSION = "dupre-advanced-1"
APP = "com.crpg.dupre.advanced"
RESPONSES = (POLICY,ENGINE/"raise/response.gd",ENGINE/"flight/response.gd")


def responses():
    return {p.relative_to(Path.cwd()).as_posix():digest(p) for p in RESPONSES}


def limits(maximum,balanced):
    require(all(type(n) is int and 7<=n<=20 for n in (balanced,maximum))
            and maximum>=balanced,"Invalid Advanced profile")
    return dict(maximum=maximum,balanced=balanced)


def configure(composition,worker,caps):
    """Use the tested native revision and response pair. Allow independent optional orders."""
    options = list(composition["components"])
    required = {"book","both","retained","classic","rescue","split"}
    optional = {"pursuit","memory","bishop","leader","paced","confirmed","development","declined"}
    require("declined" not in options or "development" in options,"No verified post-search development")
    require("confirmed" not in options or "memory" in options,"Confirmation requires visit history")
    require("development" not in options or ("confirmed" in options and
            not {"bishop","leader"}.intersection(options)),"Use one verified development rule")
    capacity = {"defense","ceiling"}.intersection(options)
    require(len(capacity)==1 and not {"bishop","leader"}<=set(options) and
            required<=set(options)<=required|optional|capacity and
            options==[k for k in SOURCES if k in options],"Invalid Advanced selection")
    compare(composition["source"],sha(composition["files"]))
    profile = settings() if "paced" in options else {}
    if profile: compare({k:v["depth"] for k,v in profile.items()},caps)
    return dict(source=composition["source"],worker=worker,components=options,
                composition=sha(composition),caps=limits(**caps),profiles=profile,parent=digest(parent.TESTED),
                memory=digest(MEMORY) if "memory" in options else "",controller=digest(CONTROLLER),
                panel=digest(PANEL),responses=responses())


def files():
    return {**parent.data_files(),**responses()}


def paced_ticket(body,profile):
    """Emit the same settings on the wire and in the saved game."""
    compare(settings(),profile)
    maximum,balanced = profile["maximum"],profile["balanced"]
    compare(maximum["target"],balanced["target"])
    constants = (f'const TARGET_WORK := {maximum["target"]}\n'
                 f'const MAXIMUM_FROM := {maximum["pace_from"]}\n'
                 f'const BALANCED_FROM := {balanced["pace_from"]}')
    body = replace(body,"const BALANCED_WORK := 1500000",constants)
    floor = "BALANCED_FROM if balanced else MAXIMUM_FROM"
    body = replace(body,'"target":%d,"work":%d','"target":%d,"pace_from":%d,"work":%d')
    body = replace(body,"BALANCED_WORK if balanced else 0,brain.max_reply_leaves",
                   "TARGET_WORK,"+floor+",brain.max_reply_leaves")
    body = replace(body,'"target":BALANCED_WORK if balanced else 0,',
                   '"target":TARGET_WORK,"pace_from":'+floor+',')
    require("BALANCED_WORK" not in body,"Old pace survived")
    return body


def guard_profiles(body,profiles):
    """The preview and worker must describe the same pair of limits."""
    marker = "\tvar v := Engine.get_version_info()"
    checks = ["\tif not data.get(\"tested\") is Dictionary or " +
              "not data.tested.get(\"profiles\") is Dictionary or " +
              "not data.tested.get(\"caps\") is Dictionary: return MISMATCH"]
    for mode,fields in profiles.items():
        spec = "data.tested.profiles."+mode
        checks.append(f'\tif not data.tested.profiles.get("{mode}") is Dictionary: return MISMATCH')
        checks.append(f'\tif data.tested.caps.get("{mode}")!={fields["depth"]}: return MISMATCH')
        checks.extend(f'\tif {spec}.get("{k}")!={value}: return MISMATCH' for k,value in fields.items())
    return replace(body,marker,"\n".join([*checks,marker]))


def stage(path,version):
    """Reuse the entire Openings runtime before applying the tested controller changes."""
    parent.stage(path)
    folder = path/"ordered"
    if version["memory"]: apply(folder,MEMORY)
    apply(folder,CONTROLLER)
    apply(path,PANEL)
    ticket = folder/"ticket.gd"
    body = ticket.read_text()
    caps = limits(**version["caps"])
    body = replace(body,"const MAX_DEPTH := 7",
                   f"const MAX_DEPTH := {caps['maximum']}\nconst BALANCED_DEPTH := {caps['balanced']}")
    for point in ("body,MAX_DEPTH,",'"depth_cap":MAX_DEPTH,'):
        body = replace(body,point,point.replace("MAX_DEPTH","BALANCED_DEPTH if balanced else MAX_DEPTH"))
    if version["profiles"]:
        body = paced_ticket(body,version["profiles"])
        runtime = path/"runtime.gd"
        runtime.write_text(guard_profiles(runtime.read_text(),version["profiles"]))
        preview = path/"preview.gd"
        text = replace(preview.read_text(),
            '"Use the full search budget." if slower else "Stop earlier on expensive positions."',
            '"Aim for seven plies before checking the cost of going deeper." if slower else '
            '"Check the cost of going deeper after five plies."')
        preview.write_text(text)
    ticket.write_text(body)
    return stamp(folder)


def validate(path,godot,*,expected=None):
    compare(valid(path.name),digest(path/"build.json"))
    data = read(path/"build.json")
    compare([VERSION,output(godot,"--version"),rules()],[data["version"],data["godot"],data["rules"]])
    if "paced" in data["tested"]["components"]:
        compare(settings(),data["tested"]["profiles"])
        compare({k:v["depth"] for k,v in settings().items()},data["tested"]["caps"])
    if expected is not None: compare(expected,data["tested"])
    compare(files(),data["inputs"])
    compare(parent.manifest(path),data["files"])
    compare(stamp(path/"ordered"),data["controller"])
    compare(dependencies(path/LIB),data["dependencies"])
    subprocess.run(["codesign","--verify","--strict",'-R=identifier "'+APP+'"',path/LIB],check=True)
    return data


def assemble(godot,engine,src,composition,caps,out):
    build = checked(engine,src)
    reference = configure(composition,build["worker"]["library"],caps)
    compare([composition["files"],reference["source"],output(godot,"--version")],
            [build["files"],build["source"],build["worker"]["godot"]])
    target = out/CACHE
    target.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=target) as temp:
        folder = Path(temp)
        controls = stage(folder/"staged",reference)
        dest = folder/"build"
        (dest/"ordered").mkdir(parents=True)
        for name in parent.FILES:
            if name not in (LIB,LICENSE): shutil.copyfile(folder/"staged"/name,dest/name)
        lib = dest/LIB
        shutil.copyfile(engine/LIB,lib)
        lib.chmod(0o755)
        compare(reference["worker"],digest(lib))
        deps = dependencies(lib)
        notice = Path(output("pkg-config","--variable=libdir","libcjson")).parent/"LICENSE"
        shutil.copyfile(notice,dest/LICENSE)
        subprocess.run(["codesign","--sign","-","--identifier",APP,lib],check=True)
        save(dest/"build.json",dict(version=VERSION,tested=reference,files=parent.manifest(dest),
            godot=build["worker"]["godot"],rules=rules(),inputs=files(),dependencies=deps,controller=controls))
        result = target/digest(dest/"build.json")
        if not result.exists(): dest.rename(result)
    validate(result,godot,expected=reference)
    return result


def attest(godot,book,table,build,package):
    data = validate(package,godot)
    expected = read(build/"expected.json")
    check(book,table,list(expected["components"])[1:],build)
    worker = checked(build/"engine",build/"src")["worker"]
    version = configure(expected,worker["library"],data["tested"]["caps"])
    compare(version,data["tested"])
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        compare(data["controller"],stage(path,version))
        for name in parent.FILES:
            if name not in (LIB,LICENSE): compare(digest(path/name),data["files"][name])
    return data


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","book","table","build","out"): cli.add_argument("--"+k,type=Path,required=True)
    for k in ("maximum","balanced"): cli.add_argument("--"+k,type=int,required=True)
    args = cli.parse_args()
    godot,build = args.godot.resolve(),args.build.resolve()
    book,table = args.book.resolve(),args.table.resolve()
    options = list(read(build/"expected.json")["components"])[1:]
    expected = check(book,table,options,build)
    result = assemble(godot,build/"engine",build/"src",expected,limits(args.maximum,args.balanced),args.out.resolve())
    print(result)

"""Stage an external preview using the frozen worker and ordered request path."""
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_supplement import digest, read, save, sha
from dupre_wraith_horizon import earlier
from dupre_wraith_worker import boards_for_play
from install_dupre_slime import ACTIVE, CONFIG, LIB, PREVIEW, ROOT as SIX, validate
from refresh_dupre_wraith import RELEASE
from run_dupre_mixed import ordered_player, prior
from run_dupre_slime_release import process
from run_dupre_wraith_targets import integers
from run_dupre_wraith_wins import ARCHIVE as WINS, ROOT as LAST, sources as win_sources

ROOT = LAST.parent/"readiness"
COVERAGE = ROOT.parents[1]/"coverage/checks.json"
HOST = ROOT.parents[1]/"desktop/host.gd"


def boards(worker):
    inventory,panel,_ = earlier(worker)
    packed = {k:r["position"] for k,r in inventory.items()}
    compare({k:r["public"] for k,r in read(COVERAGE)["inventory"].items()},
            {k:sha(v) for k,v in packed.items()})
    _,extra = boards_for_play(inventory)
    return packed,panel,extra


def current(godot):
    compare(RELEASE,ACTIVE.read_text().strip())
    return validate(Path.cwd(),RELEASE,godot)


def candidate(out,wins,installed):
    expected = read(WINS)["candidate"]
    compare(read(WINS)["sources"],win_sources())
    ordered_player(out)
    def local(p): return str(out/p)
    def resource(p): return "res://"+str(p)
    prior.substitute(HOST,out/"host.gd",[
        ("res://tools/dupre_native/worker/cpu.gd",local("ordered/base.gd"))])
    prior.substitute(SIX/"preview.gd",out/"preview.gd",[
        (resource(HOST),local("host.gd")),
        (resource(SIX/"runtime.gd"),local("runtime.gd")),
        ("res://tools/dupre_native/handoff/cpu.gd",local("ordered/guard.gd")),
        ('&"slime_king"]','&"slime_king",&"wraith_king"]')])
    prior.substitute(SIX/"preview.tscn",out/"preview.tscn",[
        (resource(SIX/"preview.gd"),local("preview.gd"))])
    cache = out/"cache"
    cache.mkdir()
    prior.substitute(SIX/"runtime.gd",out/"runtime.gd",[
        ("res://.cache/dupre_slime/",str(cache)+"/"),("slime-1","wraith-offline-1")])
    files = [*out.glob("*.gd"),out/"preview.tscn",*out.glob("ordered/*.gd")]
    code = {str(f.relative_to(out)):sha(f.read_text().replace(str(out),"<stage>")) for f in sorted(files)}
    manifest = dict(installed,version="wraith-offline-1",build=expected["library"],
                    worker=expected["library"],staged=code)
    del manifest["license"]
    save(cache/"manifest.json",manifest)
    release = digest(cache/"manifest.json")
    dest = cache/release
    dest.mkdir()
    shutil.copyfile(cache/"manifest.json",dest/"build.json")
    for file,key in ((CONFIG,"config"),(LIB,"build")):
        shutil.copyfile(wins/"fast"/file,dest/file)
        compare(manifest[key],digest(dest/file))
    compare(expected["compiler"]["binary"],digest(wins/"fast/checks"))
    (cache/"active").write_text(release)
    return release


def stage(godot,wins,out):
    installed = current(godot)
    builds = {"six":RELEASE}
    for arm in ("six","seven"):
        folder = out/arm
        folder.mkdir()
        if arm=="seven": builds[arm] = candidate(folder,wins,installed)
        paths = [("res://"+str(PREVIEW/f),"res://"+str(SIX/f) if arm=="six" else str(folder/f))
                 for f in ("preview.gd","preview.tscn")]
        prior.substitute(PREVIEW/"check.gd",folder/"base.gd",paths)
        prior.substitute(ROOT/"scene.gd",folder/"scene.gd",[
            ("res://"+str(PREVIEW/"check.gd"),str(folder/"base.gd"))])
    return builds


def exercise(godot,out,arm,name,positions,turns=None,faults=None):
    folder = out/arm/name
    folder.mkdir()
    save(folder/"cases.json",positions)
    save(folder/"options.json",dict(order=list(positions),turns=turns or {},faults=faults or {}))
    process(godot,Path.cwd(),folder,["--script",folder.parent/"scene.gd","--",folder])
    game = integers(read(folder/"results.json"))
    compare([],game["errors"])
    expected = [[k,i] for k in positions for i in range((turns or {}).get(k,1))]
    compare(expected,[[r["id"],r["index"]] for r in game["results"]])
    print(name,arm,len(expected),"commits",flush=True)
    return game["results"]


def openings():
    kings = ("classic","cannon","necromancer","arakne","quarterly_initiative","slime","wraith")
    return {"start/"+a+"/"+b:None for a in kings for b in kings if "wraith" in (a,b)}


def controls(worker,wins):
    from copy import deepcopy
    from dupre_mixed import positions
    _,panel,extra = boards(worker)
    old = read(wins/"fast/forward/out.json")
    compare(read(WINS)["guards"]["inputs"],sha([g["turns"][3]["public"] for g in old]))
    cases = {k:v for k,v in positions().items() if k.startswith("mixed_first.")}
    cases.update({k:panel[k] for k in ("impact.insertion","impact.sorted")})
    prior_cases = cases.copy()
    turns,faults = {},{}
    for side in ("white","black"):
        for prefix,n in (("chase.",2),("pass_raise.",5),("boundary.",1)):
            k = prefix+side
            cases[k] = panel.get(k) or extra[k]
            turns[k] = n
        key = "pass_raise."+side
        game, = [g for g in old if g["id"]==key]
        p = deepcopy(game["turns"][3]["public"])
        king, = [u for u in p["pieces"] if u["type"]=="wraith_king"]
        king["stun_timer"] = 1
        cases["recover."+side] = p
        for fault in ("expire","late","zero","bounded"):
            k = fault+"."+side
            cases[k] = panel["ambush."+side]
            faults[k] = fault
    return prior_cases,cases,turns,faults

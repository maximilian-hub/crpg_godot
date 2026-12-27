"""Run bounded changes through a validated copy of the Openings desktop controllers."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from build_dupre_engine import checked
from check_dupre_book_handoff import ARCHIVE as BUFFER
from check_dupre_native import compare
from dupre_deeper import apply
from dupre_opening_trial import prepare
from dupre_raise_observer import monitor, substitute
from dupre_supplement import digest,read,save,sha
from play_dupre_pairs import PACE, collect, restore, series
from time_dupre_book import identity
from time_dupre_root_order import stamp

MODULE = Path(__file__)


def patch_controller(folder,patches):
    for patch in patches: apply(folder,patch)
    return dict(controller=stamp(folder),ticket=digest(folder/"ticket.gd"))


def stage(godot,base,package,book,trial,folder,patches):
    engine = trial/"engine"
    cfg = prepare(godot,base,package,book,engine,folder)
    for mode,info in cfg.items():
        info.update(patch_controller(folder/mode/"ordered",patches))
    save(folder/"builds.json",cfg)
    return cfg


def confirm(source,folder,direct,trial,patches):
    """Rebuild *only* the allowed edits from the qualified control."""
    original = read(BUFFER)["mark"]["stage"]["buffered"]
    compare(original,read(source/"runtime/builds.json"))
    identity(source/"runtime",original,direct)
    lib = checked(trial/"engine",trial/"src")["worker"]["library"]
    expected = {}
    with TemporaryDirectory(dir=folder) as temp:
        for mode,cfg in original.items():
            path = Path(temp)/mode
            before = source/"runtime"/mode/"ordered"
            shutil.copytree(before,path)
            # The generated fixtures preload each other by absolute
            # path. Rebase the control copy before applying any trial
            # edits. Its normalized contents must still match the seal.
            for script in path.glob("*.gd"):
                text = script.read_text()
                if str(before) in text:
                    script.write_text(text.replace(str(before),str(path)))
            compare(cfg["controller"],stamp(path))
            expected[mode] = dict(cfg,library=lib,**patch_controller(path,patches))
    compare(expected,read(folder/"builds.json"))
    return identity(folder,expected,direct)[0]


def policy_driver(root,writing,response=None):
    text = monitor(root,PACE,writing)
    if not response: return text
    # Preserve the baseline observer. In a response trial we change
    # exactly the checked forecast as well as the actual CPU's policy.
    body = root/("report-"+PACE+".gd")
    watch = root/("probe-"+PACE+".gd")
    forecast = root/"forecast.gd"
    observer = root/"reaction.gd"
    player = substitute(body.read_text(),"var expected = Policy.policy_option(step.state, step.choice)",
                        "var expected = Updated.forecast(step.state, step.choice)")
    player += '\nconst Updated := preload("res://'+response.as_posix()+'")\n'
    source = substitute(watch.read_text(),str(body),str(forecast))
    for f,code in ((forecast,player),(observer,source)):
        if writing: f.write_text(code)
        compare(code,f.read_text())
    return substitute(text,str(watch),str(observer))


def setup(book,direct,trial,source,out,patches,version,prepare_args=None,*,response=None,include=None):
    control,jobs = series(book,direct,source)
    if include is not None:
        jobs = {k:t for k,t in jobs.items() if k in include}
        compare(set(include),set(jobs))
    folder = out/"runtime"
    if prepare_args:
        out.mkdir()
        stage(*prepare_args,book,trial,folder,patches)
    mark = confirm(source,folder,direct,trial,patches)
    code = policy_driver(folder,bool(prepare_args),response)
    runner = folder/"rounds.gd"
    if prepare_args: runner.write_text(code)
    compare(code,runner.read_text())
    seal = dict(source=sha(control),version=version,stage=sha(mark),scripts=[digest(p) for p in patches],
                response=digest(response) if response else "",signature=sha(code.replace(str(folder),"<runtime>")),
                jobs=sha(jobs),tool=digest(MODULE))
    if prepare_args: save(out/"setup.json",seal)
    compare(seal,read(out/"setup.json"))
    return seal,jobs


def play(godot,base,package,book,direct,trial,source,out,patches,version,**kwargs):
    params = (book,direct,trial,source,out,patches,version)
    seal,jobs = setup(*params,None if out.exists() else (godot,base,package),**kwargs)
    played = {}
    for k,t in jobs.items():
        if not (out/k).exists():
            print("Playing",k,flush=True)
            collect(godot,out,k,t)
        r,_ = restore(out,k,t)
        played[k] = r
        print(k,r["length"],r["last"],flush=True)
    verified,again = setup(*params,**kwargs)
    compare([seal,jobs],[verified,again])
    final = dict(setup=sha(seal),games=played)
    if not (out/"series.json").exists(): save(out/"series.json",final)
    compare(final,read(out/"series.json"))
    return final


def load(book,direct,trial,source,out,patches,version,**kwargs):
    seal,jobs = setup(book,direct,trial,source,out,patches,version,**kwargs)
    played = {k:restore(out,k,v)[0] for k,v in jobs.items()}
    final = dict(setup=sha(seal),games=played)
    compare(final,read(out/"series.json"))
    return final,jobs

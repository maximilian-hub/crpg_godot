"""Play a staged worker through real CPU controllers and replay what it committed."""
import shutil

from build_dupre_engine import LIB, checked
from check_dupre_native import compare
from dupre_deeper import REFERENCE
from dupre_deeper_order import run
from dupre_deeper_timed import harness, library, prepare, prior, run_batch, turns
from dupre_engine_baseline import verified
from dupre_native_coverage import request
from dupre_native_depth import play_request
from dupre_pace import TARGETS
from dupre_supplement import digest, read, require, save, sha
from run_dupre_challenger import stable
from run_dupre_deeper_timed import committed, record
from run_dupre_wraith_targets import integers
from run_dupre_wraith_worker import check_row
from time_dupre_pace import extra_request, ticket_changes, verify

INSTALLED = "installed"


def stage(godot,out,engine,profiles,baseline=None):
    """The old worker is rebuilt separately and checked against the release.
    Nothing in the local installation is edited."""
    require(set(profiles)<=set(TARGETS),"Unknown pace")
    info = checked(engine)
    prepare(godot,out)
    builds = {}
    for name in ([INSTALLED] if baseline else [])+list(profiles):
        target = out/name
        target.mkdir()
        if name==INSTALLED:
            verified(baseline)
            src = baseline/"five/src/tools/dupre_native"
            path = library(godot,out,target,src,[])
            compare(read(REFERENCE)["candidate"]["library"],digest(path))
            depth,limit = 5,None
        else:
            path = target/LIB
            shutil.copyfile(engine/LIB,path)
            compare(info["worker"]["library"],digest(path))
            depth,limit = 7,TARGETS[name]
        ticket = target/"ordered/ticket.gd"
        harness(out,target,depth)
        if limit is not None: prior.substitute(ticket,ticket,ticket_changes(limit))
        builds[name] = dict(library=digest(path),ticket=digest(ticket),target=limit,depth=depth)
    save(out/"builds.json",builds)
    return builds


def tasks(boards,build,*,responses=()):
    return [dict(play_request(request(k,p,build["depth"],ms=7000)),respond=k in responses)
            for k,p in boards.items()]


def check_stage(out,name,build):
    folder = out/name
    compare(build["ticket"],digest(folder/"ordered/ticket.gd"))
    compare(build["library"],digest(folder/LIB))
    return folder


def play(godot,out,batch,name,jobs):
    folder = check_stage(out,name,read(out/"builds.json")[name])
    run_batch(godot,folder,batch,jobs)


def read_games(out,batch,name,jobs):
    folder = check_stage(out,name,read(out/"builds.json")[name])/batch
    compare(jobs,read(folder/"in.json"))
    rows = integers(read(folder/"out.json"))
    compare([t["id"] for t in jobs],[r["id"] for r in rows])
    return rows


def check_games(out,batch,name,jobs,engine,lines):
    games = read_games(out,batch,name,jobs)
    limit = read(out/"builds.json")[name]["target"]
    queries,records = {},[]
    if name!=INSTALLED:
        compare(TARGETS[name],limit)
        compare(checked(engine)["worker"]["library"],digest(out/name/LIB))
        for game in games:
            for row in turns(game):
                job = extra_request(stable(row),limit)
                if job: queries[job["id"]] = job
        fresh = dict(zip(queries,run(engine,list(queries.values()))))
    for task,game in zip(jobs,games):
        board = task["position"]
        for i,row in enumerate(turns(game)):
            r = stable(row)
            if name==INSTALLED:
                committed(r,board)
                # The control is used on known unsupported starts only.
                check_row(r,board,{"status":"unsupported"},"unsupported")
            else:
                q = extra_request(r,limit)
                verify(r,board,limit,fresh[q["id"]] if q else None,False)
            f = row["forecast"]
            item = record(row)
            item.update(index=i,case=task["id"],partial=f.get("pair"),estimate=f.get("estimated_work"),
                        verification=f.get("verification",""),choices=row["played"]["choices"])
            for it in f.get("iterations",[]):
                tag = sha([r["public"],it["line"],it["score"]])
                lines[tag] = (tag,r["public"],it,50)
            records.append(item)
            board = row["settled"]
    return dict(rows=records,inputs=sha(jobs),transcript=sha(games),checks=sha(queries) if queries else None)

"""Play the actual movement grants in the verified forecast continuations."""
import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import build_dupre_ordered_forecast as build
import check_dupre_guided_grants as grant
import check_dupre_ordered_forecast as ordered
from check_dupre_native import compare
from dupre_forcing import ROOT,clean
from dupre_grants import OPTIONS,name,primary
from dupre_raise_observer import substitute
from dupre_supplement import digest,invoke,read,require,sha
from run_dupre_wraith_targets import integers
from time_dupre_advanced_regular import stamp
from time_dupre_executable import SCRIPT

SIGNAL = """
	var prompts := []
	board.movement_type_selection_requested.connect(func(king,target,options):
		prompts.append({"king":king.piece_id,"recipient":target.piece_id,
			"owner":king.color,"square":[target.coordinate.x,target.coordinate.y],
			"options":options.duplicate()}))"""
STOP = """
		if commands.size()>=2 and board.is_settled(): break"""
CHECK = """
	# A manual step can resume inside the model's grant signal. Release
	# that call stack before disposing the test CPU or reading the target.
	await process_frame
	if not _require(prompts.size()==1 and commands.size()==2 and board.is_settled(),"missing grant"): return {}
	var unit := board.find_piece_by_id(prompts[0].recipient)
	if not _require(unit!=null,"missing recipient"): return {}
	return {"id":item.id,"history":decisions,"commands":commands,"question":prompts.front(),
		"powers":unit.granted_movement_types.duplicate(),"total":Time.get_ticks_usec()-start}"""


def program():
    code = SCRIPT.read_text()
    begin = code.index('\n\treturn {"id":item.id,"history":decisions')
    end = code.index("\n\n\nfunc _play",begin)
    code = code[:begin]+CHECK+code[end:]
    token = "var decisions := []"
    code = substitute(code,token,token+SIGNAL)
    token = "if not decisions.is_empty() and decisions.front().node.is_empty():"
    return substitute(code,token,STOP.strip()+"\n\t\t"+token)


def candidates(godot,out,rows,tests):
    found = {}
    for key,r in rows.items():
        p = r["extension_win"]
        if not p["granted"]: continue
        trace = grant.trace(godot,out,tests,{key:r})[key]
        compare(["",p["granted"]],[trace["error"],len(trace["grants"])])
        for idx,pick in trace["grants"].items():
            v = trace["restarts"][int(idx)]
            b = clean(v["position"])
            depth = p["latest"]-v["ply"]
            require(1<=depth<=10,"Cannot resume at this depth")
            hint = grant.check.hint(b,depth,v["portable"])
            accepted, = grant.check.run(out,"verify",[hint])
            info = accepted["extension_win"]
            grant.packets.inspect_resume(out,hint,accepted,info["tokens"])
            cmd, = accepted["line"]
            king, = [x for x in b["pieces"] if x["id"]==cmd["piece_id"]]
            compare([pick,1,b["current_turn"],"quarterly_initiative_king",cmd["from"]],
                    [cmd["grant"],cmd["kind"],king["color"],king["type"],king["coordinate"]])
            unit, = [x for x in b["pieces"] if x["coordinate"]==cmd["target"]]
            compare(trace["recipients"][str(idx)],dict(id=unit["id"],square=cmd["target"]))
            compare(unit["color"],b["current_turn"])
            after = list(unit["granted_movement_types"])
            if pick not in after: after.append(pick)
            expected = dict(command=cmd,powers=after,latest=info["latest"],local=info["tokens"],
                            question=dict(king=cmd["piece_id"],recipient=unit["id"],owner=unit["color"],
                                          square=cmd["target"],options=OPTIONS))
            code = sha(hint)
            item = dict(hint=hint,expected=expected)
            compare(item,found.setdefault(code,item))
    return found


def sample(godot,root,out,series,metadata):
    found,refs = {},{}
    # The search report names its reviewer under "method". The staged
    # worker names the builder there. Bind both scripts separately and
    # compare the actual generated sources, builds and release unchanged.
    compare(digest(Path(build.__file__)),metadata["method"])
    versions = {k:v for k,v in metadata.items() if k!="method"}
    for part in series:
        path = ROOT/("ordered-"+part+".json")
        d = read(path)
        compare([d.pop("check"),digest(path)],[sha(d),digest(out/path.name)])
        compare([part,versions,digest(Path(ordered.__file__)),digest(Path(grant.__file__))],
                [d["series"],{k:d[k] for k in versions},d["method"],d["grade"]])
        jobs,events,_ = grant.inputs(root,part)
        _,selected = ordered.select(events,jobs)
        compare(d["queries"],sha(selected))
        tasks = {k:selected[k] for k,v in d["results"].items() if v.get("grants")}
        rows = ordered.queries(out,tasks)
        for k,r in rows.items(): ordered.tie(r,d["results"][k])
        for k,item in candidates(godot,out,rows,tasks).items():
            compare(item,found.setdefault(k,item))
        refs[part] = digest(path)
    return found,refs


def demonstration(godot,out):
    study = read(Path("tests/fixtures/dupre_advanced/Quarterly-68.crpggame"))
    before = clean(study["frames"][4]["position"])
    activation = study["frames"][5]["action"]
    after = clean(study["frames"][5]["position"])
    reply = study["frames"][6]["action"]
    finish = study["frames"][7]["action"]
    compare("black",before["current_turn"])
    compare("white",after["current_turn"])
    job = grant.request(before,[dict(activation,grant="knight"),reply,finish])
    tests = {sha(job):job}
    return candidates(godot,out,ordered.queries(out,tests),tests)


def assess(item,row):
    event, = row["history"]
    action,choice = row["commands"]
    mark = item["expected"]
    cmd = mark["command"]
    owner = mark["question"]["owner"]
    compare([mark["powers"],mark["question"],primary(cmd),owner,"primary","movement_type_grant",cmd["grant"]],
            [row["powers"],row["question"],primary(action["value"]),action["value"]["color"],
             action["kind"],choice["kind"],choice["value"]])
    tokens = mark["local"]
    selected = event["move"]
    compare([owner,primary(cmd),cmd["grant"],None],
            [selected["color"],primary(selected),selected["grant"],selected.get("promotion")])
    compare([0,"continue_win","extended_win",tokens,0,0,{},sum(max(1,-i) for i in tokens),mark["latest"]],
            [event[k] for k in ("at","stop","verification","node","depth","search","ordinary","audit","latest")])
    require(0<event["us"]<=row["total"]<=7000000,"Late or inverted timings")
    return dict(move=name(cmd),owner=owner,recipient=mark["question"]["recipient"],proof=sha(tokens),
                us=event["us"],total=row["total"],receipt=sha(row))


def trials(godot,folder,driver,items):
    jobs = []
    for key,v in items.items():
        for auto in (False,True):
            for balanced in (False,True):
                job = dict(id=key+"/"+str(int(auto))+str(int(balanced)),position=v["hint"]["position"],
                           hint=v["hint"]["carry"],opposition={},auto=auto,balanced=balanced)
                jobs.append(job)
    rows = {}
    for i in range(0,len(jobs),16):
        results = integers(invoke(godot,folder,"play",jobs[i:i+16],script=driver))
        for r in results: rows[r["id"]] = assess(items[r["id"].split("/")[0]],r)
        print("Committed",len(rows),"/",len(jobs),flush=True)
    compare(4*len(items),len(rows))
    return rows


def run(godot,root,out,series,label,smoke):
    with TemporaryDirectory(dir=out) as tmp:
        folder = Path(tmp)
        meta = build.stage(godot,out,folder/"trial")
        driver = folder/"play.gd"
        driver.write_text(program().replace("<trial>",str(folder/"trial")))
        if smoke:
            items,refs = demonstration(godot,out),{}
            compare(1,len(items))
        else:
            items,refs = sample(godot,root,out,series,{k:v for k,v in meta.items() if k!="runtime"})
        rows = trials(godot,folder,driver,items)
    summary = dict(distinct=len(items),played=len(rows),max_us=max((r["total"] for r in rows.values()),default=0),
                   movements=dict(Counter(r["owner"]+"/"+r["move"].split("/")[-1] for r in rows.values())))
    doc = dict(meta,script=digest(Path(__file__)),review=digest(Path(ordered.__file__)),
               sources=refs,program=sha(program()),input=sha(items),
               outputs=rows,summary=summary)
    print(summary,flush=True)
    if not smoke: stamp(out/f"movements-{label}.json",dict(doc,check=sha(doc)),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out","root"): cli.add_argument("--"+k,required=True,type=lambda v:Path(v).resolve())
    cli.add_argument("--series",nargs="+")
    cli.add_argument("--smoke",action="store_true")
    cli.add_argument("--label",choices=("original","reset"),default="original")
    args = cli.parse_args()
    require(args.smoke or args.series,"Supply case groups")
    run(args.godot,args.root,args.out,args.series,args.label,args.smoke)

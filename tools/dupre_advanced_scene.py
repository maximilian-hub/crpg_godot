"""Drive the actual Advanced sandbox. Archive results of every completed group."""
import argparse
from pathlib import Path
import tempfile

from build_dupre_horizon import replace
from check_dupre_native import compare
import dupre_advanced_cases as samples
from dupre_advanced_package import validate
from dupre_engine_baseline import verified
import dupre_opening_scene as earlier
from dupre_supplement import digest,read,require,save,sha
from run_dupre_slime_release import process
from run_dupre_wraith_targets import integers

GROUPS = (*earlier.GROUPS,"proofs","tactics")
RECORDS = Path(__file__).parent/"dupre_engine/advanced/records.gd.in"
DEVELOPMENT = {
    "opening.bishop":("84a0f18ae1b3cb0f601e669489994c20b49aa48910c33fcf4b3471256886ed14","f8e7"),
    "opening.knight":("d03b65ee44ac45d080c2a9a8ddd4be498839b5dd9827c97bfbc150c953846b70","g8f6"),
}


def cases(boards,label,development=False):
    if label in earlier.GROUPS: return earlier.cases(boards,label)
    require(label in GROUPS,"Unknown test group")
    turns = {}
    if label=="proofs":
        positions = {key:boards[key] for side in ("white","black") for key in
                     ("knight_"+side,"queen_"+side,"grant_"+side,"chase."+side)}
        positions.update((q["id"],q["position"]) for q in samples.load()["work"] if q["id"].startswith("rook."))
        positions["cannon104"] = samples.tactics()["cannon104"]
        compare(11,len(positions))
        quick = {key:earlier.BOTH for key in positions if key.endswith("black")}
        images = ["rook.white","cannon104"]
    else:
        positions = samples.tactics()
        del positions["cannon104"]
        if development:
            from check_dupre_advanced_development import requests
            _,jobs = requests()
            by_id = {q["id"]:q for q in jobs.values()}
            for key,(tag,_) in DEVELOPMENT.items():
                q = by_id[tag]
                compare([5,False],[q["pace_from"],"opening" in q])
                positions[key] = q["position"]
        turns["split102"] = 2
        quick = {key:earlier.BOTH for key in positions}
        images = ["split102"]
    return positions,dict(order=list(positions),turns=turns,balanced=quick,images=images,faults={},seeds={},
                          skip={k:earlier.BOTH for k in positions})


def scripts(folder,package,label):
    earlier.scripts(folder,package,label)
    if label not in earlier.MODES:
        path = folder/"launch.gd"
        body = replace(path.read_text(),"meta.unverified==(row.info.depth==0 and not hit)",
                       'meta.unverified==(row.info.depth==0 and not hit and row.info.verification!="tablebase")')
        mark = '                row["before"] = before'.replace("    ","\t")
        body = replace(body,mark,'\t\t\t\tif not check(("Solved ending ·" in row.text)==(row.info.verification=="tablebase"),"wrong solved label"): return\n'+mark)
        if label=="starts":
            mark = "\t\tbox.model.primary_action_committed.disconnect(committed)"
            note = ('\t\t\tif key=="start/classic/classic" and i in [0,4] and not add_note(i+1): return\n'
                    '\t\tif key=="start/classic/classic" and not save_notes(): return\n')
            body = replace(body,mark,note+mark).rstrip()+"\n\topen_notes()\n\n\n"+RECORDS.read_text()
        if label=="tactics" and "development" in read(package/"build.json")["tested"]["components"]:
            body = body.rstrip()+"""
	box.record_save_clean = true
	var export_path := folder+"/variation.crpggame"
	box._save_game_record_file(export_path)
	box._open_game_record_file(export_path)
	if not check(box.replay_mode and box.replay_record.frames.size()==2 and box.replay_warnings.is_empty(),
			"cannot reopen development choice"): return
	var development: Dictionary = box._validate_replay_turn(0,1)
	if not check(development.ok,"invalid development choice"): return
	print("VALIDATED development 1 turn")
"""
        path.write_text(body)
    return {p.name:sha(p.read_text().replace(str(folder),"<folder>").replace(str(package),"<package>"))
            for p in sorted(folder.glob("*.gd"))}


def group(boards,package,out,label,rendered,godot=None):
    options = read(package/"build.json")["tested"]["components"]
    inputs,opts = cases(boards,label,"development" in options)
    folder = out/label
    new = godot is not None and not (folder/"seal.json").exists()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        if new:
            folder.mkdir(exist_ok=True)
            save(folder/"cases.json",inputs)
            save(folder/"options.json",opts)
            controller = scripts(folder,package,label)
            print("Starting",label,flush=True)
            process(godot,Path.cwd(),folder,["--script",folder/"launch.gd","--",folder],rendered)
        else:
            controller = scripts(Path(tmp),package,label)
            for name in controller:
                compare(controller[name],sha((folder/name).read_text().replace(str(folder),"<folder>").replace(str(package),"<package>")))
    compare(inputs,read(folder/"cases.json"))
    compare(opts,read(folder/"options.json"))
    data = integers(read(folder/"results.json"))
    compare([rendered,[]],[data["rendered"],data["errors"]])
    record = dict(label=label,release=package.name,script=digest(Path(__file__)),render=rendered,
                  controller=controller,inputs=sha(inputs),options=sha(opts),results=sha(data))
    if label=="starts":
        record["exports"] = {k:digest(folder/(k+".crpggame")) for k in ("annotated","clean")}
    if label=="tactics" and "development" in options:
        record["exports"] = dict(variation=digest(folder/"variation.crpggame"))
    if new: save(folder/"seal.json",record)
    compare(record,read(folder/"seal.json"))
    if godot: print("Checked",label,len(data["results"]),record["results"],flush=True)
    return inputs,opts,data,record


def play(godot,baseline,package,out,labels,rendered=False):
    verified(baseline)
    validate(package,godot)
    boards = read(baseline/"boards.json")
    out.mkdir(exist_ok=True)
    for label in labels: group(boards,package,out,label,rendered,godot)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    keys = ("godot","baseline","package","out")
    for k in keys: cli.add_argument("--"+k,type=Path,required=True)
    cli.add_argument("--groups",nargs="+",choices=GROUPS,default=GROUPS)
    cli.add_argument("--render",action="store_true")
    args = cli.parse_args()
    play(*(getattr(args,k).resolve() for k in keys),args.groups,args.render)

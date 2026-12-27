"""Finish the Quarterly questions by saving table space for earlier decisions."""
import argparse
from collections import Counter
from pathlib import Path

import check_dupre_branches as original
from check_dupre_native import compare
import dupre_branch_proof as proof
from dupre_forcing import ROOT
from dupre_raise_observer import substitute
from dupre_supplement import digest,read,require,save,sha
from time_dupre_advanced_regular import stamp

PLAN = ROOT/"deep.json"
CONTROL = ROOT/"branch-controls.json"
EARLIER = original.ADV/"quarterly-later.json"


def source():
    # Keep the first experiment byte-for-byte reproducible. Late positions
    # are searched again during emission. Reuse a completed proof only when
    # it would pass the exact same independent position check as before.
    body = proof.SOURCE.read_text()
    compare(2,body.count("turn && left>=2"))
    body = body.replace("turn && left>=2","turn && left>=4")
    body = substitute(body,"if (b.actor==target && left>=3)", "if (left>=2)")
    body = substitute(body,"auto p=*b.at(a.from);","""auto p=*b.at(a.from);
                if (p.type==Type::pawn && (row(a.to)==0 || row(a.to)==7)) return true;""")
    body = substitute(body,"int work{},hits{},writes{},refs{},tests{};","""int work{},hits{},writes{},refs{},tests{};
    std::optional<Action> suggestion{};
    int first_depth{};""")
    body = substitute(body,"const auto screen = threatened(b);","""if (suggestion && left==first_depth)
            std::stable_partition(indices.begin(),indices.end(),[&](int i){return legal[i]==*suggestion;});
        const auto screen = threatened(b);""")
    body = substitute(body,"cJSON_GetArraySize(item)==5",
                      "cJSON_GetArraySize(item)==5+int(cJSON_GetObjectItemCaseSensitive(item,\"suggestion\")!=nullptr)")
    return substitute(body,"const bool winning=sol.search", """if (const auto *v=cJSON_GetObjectItemCaseSensitive(item,"suggestion")) {
            const auto hint = command(s,v).action;
            if (hint.id && legal(s.board,hint)) {
                sol.suggestion=hint;
                sol.first_depth=depth;
            }
        }
        const bool winning=sol.search""")


def build(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    parent = read(CONTROL)
    plan = read(PLAN)
    compare([10,35_000_000,900000,4],[plan[k] for k in ("depth","budget","capacity","cache_from")])
    signature = dict(engine=sha(proof.files(proof.SRC)),strategy=digest(proof.HEADER),source=digest(proof.SOURCE))
    compare([parent[k] for k in ("game","inputs","judge","referee","body","checks")],
            [digest(proof.TESTED),signature,digest(proof.JUDGE),digest(proof.REFEREE),
             digest(Path(proof.__file__)),digest(Path(original.__file__))])
    game = read(proof.TESTED)
    compare([game["rules"],game["godot"]],[proof.rules(),proof.output(godot,"--version")])
    src = out/"deep.cpp"
    if not src.exists(): src.write_text(source())
    compare(source(),src.read_text())
    version = dict(source=digest(src),base=digest(CONTROL),plan=digest(PLAN),driver=digest(Path(__file__)))
    record = out/"build.json"
    if not record.exists():
        units = ["-I",proof.SRC,"-I",ROOT,
                 *(proof.SRC/f for f in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),src]
        compilers = {}
        for exe,guard in (("probe",False),("sanitized",True)):
            _,compilers[exe] = proof.compile_driver(out,guard,sources=units,name=exe)
        save(record,dict(version=version,compilers=compilers))
    manifest = read(record)
    compare(version,manifest["version"])
    for k in ("probe","sanitized"):
        compare(digest(out/k),manifest["compilers"][k]["binary"])
    return manifest


def controls(godot,out,root):
    parent = read(CONTROL)
    jobs = {k:dict(v,limit=2000000) for k,v in original.tactical.jobs().items()}
    jobs.update(original.en_passant())
    for n,pair in original.cannon(root).items():
        for board in pair:
            for depth in (1,2,3):
                key = f"cannon-{n}-{board['current_turn']}-{depth}"
                jobs[key] = original.goal(board,"black",True,depth,limit=2000000)
    compare(parent["questions"],sha(jobs))
    rows = proof.proposal(out,jobs)
    verdict = proof.verify(godot,out,jobs,rows)
    compare({k:v["result"] for k,v in parent["verdict"].items()},{k:v["result"] for k,v in verdict.items()})
    bad = original.damage(godot,out,jobs,rows)
    compare(set(parent["bad"]),set(bad))
    hints = {k:dict(q,suggestion={"action":dict(piece_id="absent",kind=0,color="white",
                  path=[[3,2]],target=[3,2],**{"from":[2,2]})}) for k,q in jobs.items()}
    compare(rows,proof.proposal(out,hints))
    empty = proof.proposal(out,{"none":dict(jobs["bare.white"],limit=0)})["none"]
    compare(["limit",[]],[empty["status"],empty["tokens"]])
    results = Counter(v["result"] for v in verdict.values())
    print(len(jobs),"controls",results,len(bad),"rejected",flush=True)
    return dict(results=dict(results),verified=sha(verdict),costs=sha(rows),bad=bad,invalid=sha(hints))


def questions(root):
    observations = read(EARLIER)["positions"]
    jobs = {}
    for tag,q in original.tasks(root,"quarterly").items():
        entry = observations[tag]
        compare([q["side"],10,read(PLAN)["budget"]],[entry["who"],q["depth"],q["limit"]])
        first = entry["choices"]["9"]["move"]
        actor = q["position"]["current_turn"]
        item = dict(q,suggestion=dict(action=dict(first,color=actor)))
        jobs[actor+"-ten"] = item
        if actor=="black": jobs["black-nine"] = dict(item,depth=9)
    compare({"white-ten","black-ten","black-nine"},set(jobs))
    return jobs


def run(godot,out,root):
    version = build(godot,out)
    jobs = questions(root)
    checks = controls(godot,out,root)
    linked = dict(build=version,checks=checks,forecast=digest(EARLIER),games=digest(original.ADV/"quiet-checked.json"),
                  questions=sha(jobs))
    results = {}
    for key in ("black-ten","white-ten","black-nine"):
        path = out/(key+".json")
        q = jobs[key]
        header = dict(parent=sha(linked),question=sha(q))
        if not path.exists():
            print("Checking",key,flush=True)
            rows = proof.proposal(out,{key:q})
            costs = proof.costs(rows[key])
            print(key,costs,flush=True)
            v = proof.verify(godot,out,{key:q},rows)
            stamp(path,dict(header,costs=costs,answer=v.get(key)),True)
        row = read(path)
        compare(header,{k:row[k] for k in header})
        results[key] = row
        print(key,row["answer"],flush=True)
    stamp(out/"deep-checked.json",dict(linked,results=results),True)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("godot","out","root"):
        cli.add_argument("--"+k,type=lambda x:Path(x).resolve(),required=True)
    args = cli.parse_args()
    run(args.godot,args.out,args.root)

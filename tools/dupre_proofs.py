"""Offline strategies for forcing a result or surviving to a given horizon.

The C++ finder proposes. Only the independent replay of *every* branch in
Godot verifies a strategy. An unsuccessful proposal is always inconclusive.
"""
import argparse
import json
from pathlib import Path
import subprocess

from build_dupre_engine import ROOT as ENGINE, SRC, compile_driver, files
from check_dupre_native import compare
from dupre_engine_cases import group, resource
from dupre_supplement import digest, read, require, save, sha
from run_dupre_wraith_targets import integers

ROOT = ENGINE/"proofs"
FINDER = ROOT/"finder.cpp"
JUDGE = ROOT/"proof.gd"


def build(out,sanitize=False,src=SRC):
    out.mkdir()
    sources = ["-I",src,*(src/f for f in ("moves.cpp","codec.cpp","resolve.cpp","judgment.cpp")),FINDER]
    _,info = compile_driver(out,sanitize,sources=sources,name="finder")
    info.update(finder=digest(FINDER),engine=sha(files(src)))
    save(out/"build.json",info)
    return info


def checked(folder,src=SRC):
    data = read(folder/"build.json")
    compare([sha(files(src)),digest(FINDER),digest(folder/"finder")],[data[k] for k in ("engine","finder","binary")])
    return data


def goal(position,side,win,depth,*,limit=1_000_000,guide=None,first=None):
    require(type(win) is bool and side in ("black","white"),"Invalid objective")
    require(type(depth) is int and 0<=depth<=24 and type(limit) is int and 0<=limit<=10**9,"Invalid bounds")
    job = dict(position=position,side=side,win=win,depth=depth,limit=limit)
    if guide: job["guide"] = guide
    if first is not None:
        require(side==position["current_turn"] and depth>0 and type(first) is int and first>=0,"Invalid restriction")
        job["first"] = first
    return job


def propose(folder,tests,*,src=SRC):
    checked(folder,src)
    proc = subprocess.run([folder/"finder"],input=json.dumps(list(tests.values())),text=True,capture_output=True,timeout=900)
    require(proc.returncode==0 and not proc.stderr.strip(),proc.stderr[-900:])
    rows = json.loads(proc.stdout)
    compare(len(tests),len(rows))
    for t,r in zip(tests.values(),rows):
        require(r["status"] in ("limit","candidate","unknown") and 0<=r["work"]<=t["limit"],str(r)[:100])
        if r["status"]!="candidate": compare([],r["tokens"])
        elif "first" in t: compare(t["first"]+1,r["tokens"][0])
    return dict(zip(tests,rows))


def question(k,t,tokens):
    # The referee sees neither ordering hints nor work, scores or proposals
    # for unchosen lines. It generates the options itself at every node.
    return dict(id=k,tokens=tokens,**{field:t[field] for field in ("position","side","win","depth")})


def judge(godot,folder,data):
    require(data,"No evidence")
    commands = sum(max(1,-i) for item in data for i in item["tokens"])
    if commands < 150_000:
        rows = integers(group(godot,folder,data,resource(JUDGE)))
    else:
        # Larger certificates can exceed the general test runner's
        # 600-second limit on a laptop. This is an untimed oracle.
        folder.mkdir()
        src,dest = folder/"grade.json",folder/"grade.out"
        save(src,data)
        p = subprocess.run([godot,"--headless","--path",".","--log-file",folder/"grade.log",
                            "--script",resource(JUDGE),"--","grade",src,dest],
                           text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                           timeout=max(900,commands//200))
        require(p.returncode==0 and "SCRIPT ERROR" not in p.stdout and dest.exists(),p.stdout[-800:])
        rows = integers(read(dest))
    compare([t["id"] for t in data],[r["id"] for r in rows])
    return {r["id"]:r for r in rows}


def verified(godot,folder,tests,answers):
    compare(list(tests),list(answers))
    questions = []
    for k,t in tests.items():
        r = answers[k]
        require(r["status"]=="candidate","Inconclusive "+k)
        questions.append(question(k,t,r["tokens"]))
    checks = judge(godot,folder,questions)
    result = {}
    for k,t in tests.items():
        r = checks[k]
        require(not r["error"],k+" "+r["error"])
        s = r["summary"]
        compare(s["all"]+s["selected"],len(answers[k]["tokens"]))
        compare(s["leaves"],sum(s["results"].values()))
        compare(s["actions"]+s["prompts"]+1,s["all"]+s["selected"]+s["leaves"])
        compare(s["prompts"],sum(s["answers"].values()))
        allowed = {t["side"]} if t["win"] else {t["side"],"draw","live"}
        require(s["leaves"] and s["latest"]<=t["depth"] and set(s["results"])<=allowed,k)
        result[k] = dict(board=sha(t["position"]),side=t["side"],win=t["win"],depth=t["depth"],
                         work=answers[k]["work"],tokens=answers[k]["tokens"],summary=s)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--sanitize",action="store_true")
    args = parser.parse_args()
    print(build(args.out.resolve(),args.sanitize))

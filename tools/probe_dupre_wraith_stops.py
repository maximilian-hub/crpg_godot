"""Find the first safe decision at each work limit near the four verified defenses."""
import argparse
from pathlib import Path

from check_dupre_native import compare
from dupre_native_coverage import notation, request
from dupre_native_depth import run_search
from dupre_supplement import digest, read, require, save, sha
from dupre_wraith_play import ROOT, defenses
from run_dupre_wraith_play import ARCHIVE as PLAY, bare

ARCHIVE = ROOT/"stops.json"


def sweep(exe,t,ref):
    full, = run_search(exe,[t])
    target = full["iterations"][ref["enabled"]-1]["resolutions"]
    tasks = [dict(t,work=n) for n in range(target+2)]
    results = run_search(exe,tasks)
    compare(results,run_search(exe,tasks))
    legal = [bare(r["action"]) for r in full["tables"][0]]
    require(len(set(map(notation,legal)))==len(legal),"Ambiguous defense")
    changes = []
    for work,s in enumerate(results):
        choice = s["line"][0]
        require(choice in legal and s["stop"]=="work" and s["resolutions"]==work,"Invalid stop")
        depth = s["depth"]
        compare(full["iterations"][:depth],s["iterations"])
        if s["status"]=="last_completed":
            compare(s["iterations"][-1]["line"],s["line"])
            compare(s["iterations"][-1]["score"],s["value"])
        else:
            require(s["value"] is None and len(s["line"])==1,"Scored incomplete move")
            if s["status"]=="partial_comparison":
                pair = s["pair"]
                a,b = pair["prior"],pair["alternative"]
                compare(pair["depth"],depth+1)
                compare(a["action"],s["iterations"][-1]["line"][0])
                compare(b["action"],choice)
                require(a in s["tables"][-1] and b in s["tables"][-1] and
                        a["bound"]==b["bound"]=="exact" and a["value"]<b["value"],"Unproved switch")
            else:
                compare("unverified_fallback",s["status"])
        tag = notation(choice)
        point = dict(status=s["status"],depth=depth,move=tag,safe=ref["scores"][tag]>-999990)
        if not changes or point!=changes[-1]["decision"]:
            changes.append(dict(work=work,decision=point))
    safe = next(c["work"] for c in changes if c["decision"]["safe"])
    require(safe<target and all(c["decision"]["safe"] for c in changes if c["work"]>=safe),
            "Lost defense before completion")
    return dict(first_safe=safe,completed=target,limits=len(tasks),changes=changes,results=sha(results))


def probe(out):
    info = read(PLAY)
    compare(info,read(out/"checks.json"))
    exe = out/"hints/checks"
    compare(info["build"]["hints"]["compiler"]["binary"],digest(exe))
    report = {k:sweep(exe,request(k,p),info["proof"][k]) for k,p in defenses().items()}
    data = dict(driver=digest(Path(__file__)),inputs=sha(defenses()),play=digest(PLAY),cases=report)
    save(out/"stops.json",data)
    if ARCHIVE.exists(): compare(read(ARCHIVE),data)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",type=Path,required=True)
    folder = parser.parse_args().build.resolve()
    require(Path.cwd() not in folder.parents and folder!=Path.cwd(),"Use the offline build")
    for name,r in probe(folder).items():
        print(name,"safe at",r["first_safe"],"iteration complete at",r["completed"])

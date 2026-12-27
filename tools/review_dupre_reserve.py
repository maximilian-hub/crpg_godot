"""Review all changed zero-work moves against all legal replies, including prompt owners."""
import argparse
from pathlib import Path

from build_dupre_engine import checked
from check_dupre_native import compare
from check_dupre_reserve import ARCHIVE as FIRST, ROOT, ORACLE, batch, index, panel, request
from dupre_engine_cases import group, resource
from dupre_native_coverage import notation
from dupre_supplement import digest, read, require, save, sha

ARCHIVE = ROOT/"review.json"


def check(godot,rules,before,source,engine,out):
    out.mkdir()
    parent = read(FIRST)
    compare(read(rules/"rules.json")["source"],checked(before,source)["source"])
    compare(parent["source"],checked(engine)["source"])
    inputs = []
    for name,(pos,rows) in panel(rules).items():
        altered = set(parent[name]["after"]["changed"])
        inputs += [dict(id=r["id"],position=p) for p,r in zip(pos,rows) if r["id"] in altered]
    compare(len(inputs),len(set(r["id"] for r in inputs)))
    oracle = group(godot,out/"answers",inputs,resource(ORACLE))
    tasks = [request(t["id"],t["position"],7,0) for t in inputs]
    a,b = [batch(p/"checks",tasks) for p in (before,engine)]
    report = dict(parent=digest(FIRST),script=digest(Path(__file__)),truth=sha(oracle),
                  inputs=sha(inputs),replies=sum(r["replies"] for r in oracle),
                  choices=sum(r["choices"] for r in oracle),cases={})
    for old,new,t in zip(a,b,oracle):
        def activity(response):
            m = response["line"][0]
            choice = t["actions"][index([x["action"] for x in t["actions"]],m)]
            return dict(move=notation(m),held=choice["survives"],result=choice["winner"])
        prev,now = activity(old),activity(new)
        require(prev!=now,"Expected a different fallback")
        report["cases"][t["id"]] = dict(before=prev,after=now,safe=sum(r["survives"] for r in t["actions"]))
    for flag,first,last in (("held",False,True),("lost",True,False)):
        report[flag] = [k for k,v in report["cases"].items() if
                        v["before"]["held"]==first and v["after"]["held"]==last]
    save(out/"review.json",report)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    args = ("godot","rules","before","source","engine","out")
    for k in args: parser.add_argument("--"+k,type=Path,required=True)
    cli = parser.parse_args()
    result = check(*(getattr(cli,k).resolve() for k in args))
    print(result["replies"],"replies",result["held"],"saved",result["lost"],"lost")

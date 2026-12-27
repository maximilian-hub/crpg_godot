"""Repeat a full-width experiment with the same oracle, worker and development panel.

Each recipe names a previous measured engine and patches to it. The parent
directory, supported panel and completion requirements are independently
verified. A recipe can compare changed interiors, or require an identical
entire search for changes that only lower the cost of a transition.
"""
import argparse
from pathlib import Path
import shutil

from check_dupre_native import compare
from dupre_deeper import ROOT as DEPTH, apply, compile_checks, fingerprint, load
from dupre_deeper_order import (check_build, equal, long_jobs, run, shallow, source)
from dupre_supplement import digest, read, require, save, sha
from run_dupre_deeper_order import ARCHIVE as FIRST, summarize
from run_dupre_wraith_horizon import replay


class Trial:
    def __init__(self, name):
        self.root = DEPTH/name
        self.file = self.root/"protocol.json"
        self.rule = read(self.file)
        self.parent = DEPTH/self.rule["parent"]/"work.json"
        self.ref = self.rule["reference"]
        self.patch = self.rule["arms"]
        self.arms = (self.ref,*self.patch)
        self.timed = tuple(self.rule["timed"])
        self.exact = self.rule.get("identical",[])
        require(len(self.timed)==len(set(self.timed))==3 and set(self.timed)<=set(self.arms)
                and self.ref not in self.patch and self.ref in self.timed,"Invalid arm selection")
        require(set(self.exact)<=set(self.patch),"Unknown exact arm")

    def sources(self):
        files = [self.file,self.parent,FIRST,Path("tools/dupre_search_trial.py"),
                 Path("tools/dupre_deeper_order.py"),Path("tools/run_dupre_deeper_order.py")]
        files.extend(self.root/path for arm in self.patch.values() for path in arm)
        return {str(p):digest(p) for p in files}

    def baseline(self,previous):
        data = read(self.parent)
        compare(data,read(previous/"work.json"))
        folder = previous/self.ref
        compare(data["builds"][self.ref],check_build(folder))
        for level in ("five","seven"):
            compare(data["levels"][level][self.ref]["rows"],sha(read(folder/(level+".json"))))
        return folder

    def assemble(self,original,arm,folder):
        src = source(folder)
        shutil.copytree(source(original),src)
        for file in self.patch[arm]:
            apply(src,self.root/file)
        return src

    def build(self,proof,previous,out):
        original = self.baseline(previous)
        out.mkdir()
        shutil.copytree(original,out/self.ref,ignore=shutil.ignore_patterns("raw"))
        jobs = long_jobs(load(proof))
        before = read(original/"seven.json")
        for arm in self.patch:
            folder = out/arm
            src = self.assemble(original,arm,folder)
            _,compiler = compile_checks(folder,src)
            save(folder/"build.json",dict(source=fingerprint(src),compiler=compiler))
            shallow(proof,folder)
            data = {}
            for task in jobs:
                k = task["id"]
                row, = run(folder,[task])
                equal(before[k],row,k,7)
                data[k] = row
            save(folder/"seven.json",data)

    def audit_sources(self,previous,out):
        original = self.baseline(previous)
        compare(check_build(out/self.ref),check_build(original))
        for arm in self.patch:
            folder = out/arm
            target = out/"verify"/arm
            src = self.assemble(original,arm,target)
            compare(fingerprint(src),check_build(folder)["source"])

    def review(self,godot,proof,previous,out):
        self.audit_sources(previous,out)
        boards = load(proof)
        jobs = long_jobs(boards)
        parent = read(self.parent)
        report = dict(sources=self.sources(),inputs=sha(boards),deep=sha(jobs),
                      builds={arm:check_build(out/arm) for arm in self.arms},levels={})
        for field in ("inputs","deep"):
            compare(parent[field],report[field])
        extra = {t["id"]:t["position"] for t in jobs}
        inputs = {**boards,**extra}
        lines = {}
        for cap,level,keys in ((5,"five",boards),(7,"seven",extra)):
            base = read(out/self.ref/(level+".json"))
            original = parent["levels"][level][self.ref]
            compare(original["rows"],sha(base))
            compare(sorted(keys),sorted(base))
            results = {}
            for arm in self.arms:
                rows = read(out/arm/(level+".json"))
                if arm in self.exact: compare(base,rows,arm)
                results[arm] = r = summarize(rows,base,cap)
                compare(original["decisions"],r["decisions"])
                compare([],r["limited"])
                for k,row in rows.items():
                    for j,it in enumerate(row.get("iterations",[])):
                        if it["line"]==base[k]["iterations"][j]["line"]: continue
                        key = sha([inputs[k],it["line"],it["score"]])
                        lines[key] = (key,inputs[k],it,50)
                print(level,arm,r["groups"]["packed"]["total"]["resolutions"],flush=True)
            report["levels"][level] = results
        report["replay"] = replay(godot,out,list(lines.values())) if lines else {}
        return self.finish(out,"work",report)

    def finish(self,out,name,data):
        file = name+".json"
        if (self.root/file).exists(): compare(read(self.root/file),data)
        save(out/file,data)
        return data

    def verified(self,out):
        data = read(self.root/"work.json")
        compare(data,read(out/"work.json"))
        compare(self.sources(),data["sources"])
        for arm in self.arms:
            compare(data["builds"][arm],check_build(out/arm))
            for level in ("five","seven"):
                compare(data["levels"][level][arm]["rows"],sha(read(out/arm/(level+".json"))))
        return data

    def guard(self,godot,proof,comparison,out):
        from check_dupre_deeper_order import (ARCHIVE, diffs, exercise, safety, sanitized, sweep,
                                              sources as check_sources)
        self.verified(comparison)
        out.mkdir()
        boards = load(proof)
        counts,truth = safety(godot,boards,out)
        frozen = read(ARCHIVE)
        compare(frozen["sources"],check_sources())
        compare([frozen["limits"],frozen["truth"]],[counts,sha(truth)])
        control = frozen["arms"]["ordinary"]["unsafe"]
        data = dict(work=digest(self.root/"work.json"),oracle=digest(ARCHIVE),arms={})
        for arm in self.arms:
            folder = comparison/arm
            unsafe = sweep(folder,boards,counts,truth)
            if arm==self.ref:
                earlier = read(self.parent.parent/"interrupts.json")
                compare(earlier["arms"][arm]["unsafe"],unsafe)
            info = dict(unsafe=unsafe,original=diffs(control,unsafe))
            data["arms"][arm] = info
            if arm==self.ref: continue
            info["diff"] = diffs(data["arms"][self.ref]["unsafe"],unsafe)
            print(arm,"changed cuts",[(k,len(v["lost"]),len(v["recovered"])) for k,v in info["diff"].items()],
                  flush=True)
            if arm in self.timed:
                info["guard"] = exercise(out/(arm+"-guard"),source(folder))
                info["open"] = sanitized(out/(arm+"-sanitized"),source(folder),folder/"checks",boards,
                                         read(folder/"seven.json"))
            save(out/(arm+".json"),info)
        return self.finish(out,"interrupts",data)

    def transfer(self,godot,proof,comparison,public,cached,out):
        from probe_dupre_deeper_transfer import ARCHIVE, compare_sample, control, inputs
        self.verified(comparison)
        boards,games = inputs(public)
        before = control(proof,boards,cached)
        out.mkdir()
        engines = {k:comparison/k for k in self.patch}
        data = compare_sample(godot,out,engines,boards,games,before)
        compare(read(ARCHIVE)["public"],data["public"])
        if self.exact:
            previous = read(self.parent.parent/"transfer.json")["arms"][self.ref]
            for arm in self.exact: compare(previous["checks"],data["arms"][arm]["checks"])
        data.update(work=digest(self.root/"work.json"),reference=digest(ARCHIVE),
                    probe=digest(Path("tools/probe_dupre_deeper_transfer.py")))
        return self.finish(out,"transfer",data)

    def time(self,godot,proof,comparison,out):
        from time_dupre_deeper_order import measure, stage
        self.verified(comparison)
        builds = stage(godot,comparison,out,self.timed)
        compare(read(self.parent.parent/"clock.json")["builds"][self.ref],builds[self.ref])
        measure(godot,proof,out,self.timed)

    def grade(self,godot,proof,comparison,out):
        from time_dupre_deeper_order import grade
        lock = self.verified(comparison)
        result = grade(godot,proof,comparison,out,self.timed,lock["levels"]["seven"])
        result["work"] = digest(self.root/"work.json")
        save(out/"clock.json",result)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name",help="Name of the experiment under tools/dupre_native/deeper")
    parser.add_argument("phase",choices=("work","guard","transfer","clock","grade"))
    for key in ("godot","proof","out"): parser.add_argument("--"+key,required=True,type=Path)
    parser.add_argument("--previous",type=Path,help="Prior work directory for the work phase")
    parser.add_argument("--comparison",type=Path,help="This experiment's measured work for other phases")
    parser.add_argument("--public",type=Path,help="Locked public roots, for optional transfer only")
    parser.add_argument("--cached",type=Path,help="Optional original development search outputs, checked by digest")
    args = parser.parse_args()
    experiment = Trial(args.name)
    godot,proof,out = args.godot.resolve(),args.proof.resolve(),args.out.resolve()
    if args.phase=="work":
        if not args.previous: parser.error("work requires --previous")
        previous = args.previous.resolve()
        experiment.build(proof,previous,out)
        print(experiment.review(godot,proof,previous,out)["replay"])
        return
    if not args.comparison: parser.error("this phase requires --comparison")
    comparison = args.comparison.resolve()
    if args.phase=="transfer":
        if not args.public: parser.error("transfer requires --public")
        print(experiment.transfer(godot,proof,comparison,args.public,args.cached,out)["replay"])
    elif args.phase=="guard":
        experiment.guard(godot,proof,comparison,out)
    else:
        if args.phase=="clock": experiment.time(godot,proof,comparison,out)
        print(experiment.grade(godot,proof,comparison,out)["replay"])


if __name__=="__main__":
    main()

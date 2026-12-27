"""Independently reconstruct the expected native changes for the Advanced trial.

Audit tool only. Ordinary builds compile the editable engine directly. Each
component starts at the approved Openings source, and must reproduce its
own recorded source before contributing any change to the comparison.
"""
import argparse
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from build_dupre_engine import ROOT as ENGINE, files
import build_dupre_ending_trial as endings
import build_dupre_horizon as horizon
import build_dupre_planned as planned
import build_dupre_variant as variant
import check_dupre_late_memory as memory
from check_dupre_native import compare
import dupre_advanced_budget as pace
import dupre_advanced_ties as ties
import dupre_after_rook as development
import dupre_declined_rook as declined
from dupre_deeper import apply
import dupre_delay as defense
import dupre_flight as split
import dupre_nodes as nodes
from dupre_supplement import digest,read,require,save,sha
from solve_dupre_endings import ARCHIVE as TABLE

ROOT = ENGINE/"advanced"
PLAN = ROOT/"plan.json"
SOURCES = {
    "book":("opening-lab/release","version"),
    "passage":("reuse/limits","arms.passage.worker"),
    "attacks":("reuse/equivalent","record.players.both"),
    **{k:("reuse/nodes-checked","record.players."+k) for k in nodes.ARMS},
    "retained":("planned/checked","build"),
    "classic":("endings/games","player.build.build"),
    "rescue":("raise/rescue-checked","version"),
    "split":("flight/general-checked","header.version"),
    "bishop":("development/diagnosis","builds.arms.bishop"),
    "leader":("development/leader-checked","version"),
    "pursuit":("restarts/decisions","versions.dismiss"),
    "memory":("loops/late-checked","version"),
    "ceiling":("horizon/limits","build.sources"),
    "defense":("horizon/last-checked","version"),
    "paced":("advanced/pace-checked","version"),
    "confirmed":("advanced/ties-checked","version"),
    "development":("development/after-checked","version"),
    "declined":("development/declined-checked","version"),
}
SPEED = ("passage","attacks",*nodes.ARMS)


def source(key,folder):
    name,fields = SOURCES[key]
    path = ENGINE/(name+".json")
    value = read(path)
    for field in fields.split("."): value = value[field]
    observed = sha(files(folder))
    compare(value["source"],observed,key)
    return dict(source=observed,evidence=digest(path))


def clone(parent,dest):
    shutil.copytree(parent,dest,ignore=shutil.ignore_patterns("*.orig","*.rej"))


def make(key,base,table,dest):
    if key in SPEED:
        from build_dupre_reuse import prepare as reuse
        from dupre_cost import update
        clone(base,dest)
        reuse(dest,["passage"])
        if key!="passage":
            path = dest/"judgment.cpp"
            path.write_text(update("both",path.read_text()))
        if key in ("active","both"): nodes.scratch(dest)
        if key in ("first","both"): nodes.first(dest)
    elif key=="retained": planned.prepare(base,dest)
    elif key=="classic":
        clone(base,dest)
        path = table/"classic.bin"
        compare(read(TABLE)["table"]["values"],digest(path))
        data = endings.compact(path.read_bytes())
        (dest/"values.hpp").write_text(endings.header(data))
        for p in endings.PREFIX: shutil.copyfile(p,dest/p.name)
        endings.extend(dest)
    elif key=="rescue": variant.prepare("rescue",base,dest)
    elif key=="split":
        clone(base,dest)
        split.revise(dest)
    elif key in ("bishop","leader"):
        clone(base,dest)
        apply(dest,ENGINE/"development"/(key+".patch"))
    elif key=="pursuit": variant.prepare("dismiss",base,dest)
    elif key=="memory": memory.revise(base,dest)
    elif key=="confirmed": ties.prepare(base,dest)
    elif key=="development": development.prepare(base,dest)
    elif key=="declined": declined.prepare(base,dest)
    elif key in ("ceiling","defense","paced"):
        horizon.prepared(base,dest)
        if key!="ceiling":
            source("ceiling",dest)
            if key=="paced": pace.enable(dest)
            else: defense.revise(dest,last=True)
    else: raise ValueError("Unknown component")
    return source(key,dest)


def combine_unit(name,original,branches):
    """Apply non-overlapping line edits to one immutable parent.

    Two trials extend the same verification enum. Preserve the matching
    translation to stable wire strings. Root tie orders can add independent
    blocks at one insertion point. No replacement wins a conflict silently.
    """
    lines = original.splitlines(keepends=True)
    edits = defaultdict(list)
    for component,new in branches.items():
        right = new.splitlines(keepends=True)
        for kind,i,j,a,b in SequenceMatcher(None,lines,right,autojunk=False).get_opcodes():
            if kind=="equal": continue
            body = right[a:b]
            # The repeated closing brace lets a diff put the two later
            # orders just inside the previous-best block. Move each to
            # its actual scope, after the brace. The rook test alone
            # belongs inside the block, where "prior" is defined.
            if (name=="search.cpp" and component in ("pursuit","memory") and kind=="insert"
                    and i<len(lines) and body[0]==lines[i]=="        }\n"):
                require(i>0 and lines[i-1].strip()=="if (it != ordered.begin()) std::rotate(ordered.begin(),it,it+1);"
                        and i+1<len(lines) and lines[i+1].strip()=="for (const Ranked &r : ordered) {",
                        "Unexpected scope for root order")
                i += 1
                j += 1
                body = body[1:]+[body[0]]
            edits[i,j].append((component,body))
    output = []
    last = 0
    for (i,j),parts in sorted(edits.items()):
        require(i>=last,"Overlapping changes in "+name)
        output.extend(lines[last:i])
        if len(parts)==1:
            output.extend(parts[0][1])
        elif i==j:
            require(name=="search.cpp" and {k for k,_ in parts}=={"pursuit","memory"},
                    "Multiple insertions in "+name)
            for _,body in parts: output.extend(body)
        else:
            require(name in ("search.hpp","search_wire.cpp") and [k for k,_ in parts]==["classic","defense"]
                    and j==i+1 and len(parts[0][1])==1 and parts[1][1],"Unreviewed conflict in "+name)
            quoted = name=="search_wire.cpp"
            # The source-checked defense writer adds its own data immediately
            # after the enum names. Only the name array overlaps Classic.
            extra = parts[1][1][1:]
            if extra:
                require(quoted and len(extra)==12 and extra[0].startswith("        if (r.defense_work)") and
                        extra[1].strip()=="if (r.verification == Verification::longest_defense) {" and
                        extra[-1].strip()=="}","Unexpected verification payload")
            def label(s): return '"'+s+'"' if quoted else s
            sep = "," if quoted else ", "
            prior = label("strategy_win")
            text = lines[i]
            compare(1,text.count(prior))
            for (_,body),tag in zip(parts,("tablebase","longest_defense")):
                compare(text.replace(prior,prior+sep+label(tag)),body[0])
            answer = sep.join(label(t) for t in ("strategy_win","tablebase","longest_defense"))
            output.append(text.replace(prior,answer))
            output.extend(extra)
        last = j
    output.extend(lines[last:])
    return "".join(output)


def compose(book,table,options,out):
    require(options and "book" not in options and len(options)==len(set(options)) and
            set(options)<=set(SOURCES),"Invalid component selection")
    require(len(set(options).intersection(SPEED))<=1 and not {"ceiling","defense"}<=set(options),
            "Select one speed variant and one capacity")
    require("paced" not in options or {"ceiling","defense"}.intersection(options),
            "Pacing requires capacity for the approved profiles")
    require(not {"bishop","leader"}<=set(options),"Use one opening order at a time")
    require("confirmed" not in options or "memory" in options,"Confirmation requires visit history")
    require("development" not in options or ("confirmed" in options and
            not {"bishop","leader"}.intersection(options)),"Use one verified development rule")
    require("declined" not in options or "development" in options,"No verified post-search development")
    base = book/"src"
    marks = {"book":source("book",base)}
    parent = files(base)
    changed = defaultdict(dict)
    with TemporaryDirectory() as tmp:
        for k in SOURCES:
            if k not in options: continue
            path = Path(tmp)/k
            marks[k] = make(k,base,table,path)
            inventory = files(path)
            require(parent.keys()<=inventory.keys(),"Missing parent unit")
            # Pacing and visit history extend the same request. Apply the
            # verified wire edits once, after resolving the other branches.
            if k in ("paced","confirmed","development","declined"): continue
            for name,value in inventory.items():
                if parent.get(name)!=value: changed[name][k] = (path/name).read_text()
    src = out/"src"
    out.mkdir(exist_ok=True)
    clone(base,src)
    for name,updates in changed.items():
        dest = src/name
        if dest.exists(): body = combine_unit(name,dest.read_text(),updates)
        else:
            require(len(updates)==1 and set(updates)=={"classic"},"Unexpected additional file")
            body = updates["classic"]
        dest.write_text(body)
    summary = {name:list(v) for name,v in changed.items()}
    if "paced" in options:
        before = files(src)
        pace.enable(src)
        delta = {p for p,v in files(src).items() if before.get(p)!=v}
        compare({"search.hpp","search.cpp","search_wire.cpp"},delta)
        for p in sorted(delta): summary.setdefault(p,[]).append("paced")
    if "confirmed" in options:
        ties.enable(src)
        for p in sorted(ties.CHANGES): summary.setdefault(p,[]).append("confirmed")
    if "development" in options:
        development.enable(src)
        summary["search.cpp"].append("development")
    if "declined" in options:
        declined.enable(src)
        summary["search.cpp"].append("declined")
    info = dict(source=sha(files(src)),files=files(src),components=marks,plan=digest(PLAN),
                changes=summary,tool=digest(Path(__file__)))
    save(out/"expected.json",info)
    return info


def check(book,table,options,folder):
    with TemporaryDirectory() as tmp:
        expected = compose(book,table,options,Path(tmp))
    compare(expected,read(folder/"expected.json"))
    compare(expected["files"],files(folder/"src"))
    return expected


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("book","table","out"): cli.add_argument("--"+k,required=True,type=Path)
    cli.add_argument("--options",nargs="+",required=True,choices=tuple(SOURCES)[1:])
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    task = check if args.check else compose
    print(task(args.book.resolve(),args.table.resolve(),args.options,args.out.resolve())["source"])

"""Untimed M4 grader. No code here is called from a decision."""
import json
import subprocess
from run_dupre_depth_exam import read, save, sha, engine, source, notation
from run_dupre_m4 import search, scoring_arm, sibling_arm, check_distance_control, recorded_protocol


def wraith_safety(a, version):
    # v1 required a material answer to the actual queen-taking reply.
    # Preserve that fact for comparisons without treating it as a verdict
    # on the value of the pressure against the opposing king.
    compensated = (a["floor_witnesses"][1] == a["material_reply"] and not a.get("answer_unsettled",1)
                   and (a.get("answer_wins") or a.get("material_answer",{}).get("balance",-999) >= a["before"][2]))
    held = a["floor"][1] >= a["before"][1]
    return dict(safe=not a["loss"] and (version != 1 or held or bool(compensated)),
                queen_held=held, material_compensation=bool(compensated))


def credit(r, sound, forecast, adapts, added):
    return (r["status"] in ("completed","last_completed") and r["depth"]>=3 and len(r["line"])>=3
            and sound and forecast and adapts and added)


def test_grader():
    good=dict(status="last_completed",depth=3,line=[1,2,3])
    assert credit(good,True,True,True,True)
    assert not credit(good,False,True,True,True)  # refuted beyond nominal horizon
    assert not credit(good,True,False,True,True)  # successful second decision, no forecast
    assert not credit(dict(good,status="unverified_fallback"),True,True,True,True)
    assert not credit(good,True,True,True,False)  # already known one ply shallower


def helper(g,out,script,marker,*args):
    p=subprocess.run([g,"--headless","--path",".","--log-file",str(out/"grader.log"),
        "--script","res://tools/"+script,"--",*map(str,args)],capture_output=True,text=True)
    rows=[json.loads(l[len(marker):]) for l in p.stdout.splitlines() if l.startswith(marker)]
    if p.returncode or len(rows)!=1 or "SCRIPT ERROR" in p.stderr+p.stdout:
        raise RuntimeError((p.stderr+p.stdout)[-2000:])
    return rows[0]


def moves(line):
    return [notation(m) for m in line]


def write_scorecard(path,report):
    # One timed decision per line for useful diffs, including the native paths.
    compact=lambda v: json.dumps(v,separators=(",",":"))
    fields=[]
    for k,v in report.items():
        if k=="cases":
            value="{\n"+",\n".join(compact(n)+":[\n"+",\n".join(map(compact,rows))+"\n]" for n,rows in v.items())+"\n}"
        else:
            value=compact(v)
        fields.append(compact(k)+":"+value)
    path.write_text("{\n"+",\n".join(fields)+"\n}\n")


def counterfactuals(out,g,report):
    # Independent matched-depth controls even if the full gameplay gate fails:
    # distinguish a good root from adaptation and an already-known promotion.
    report["shallow_controls"]={}
    for name,original in (("cannon158",read(out/"cannon158.uncapped4.json")),("promotion",read(out/"promotion.0.trial.json"))):
        d=original["depth"]-1
        if d<1: continue
        check=search(out,g,name,d,-1)
        prev=original["iterations"][-2]
        assert check["depth"]==d and check["line"]==prev["line"] and check["value"]==prev["score"]
        report["shallow_controls"][name]=dict(depth=d,pv=moves(check["line"]),score=check["value"])
    def step(name,prefix,**kwargs):
        req=out/"control.request.json"
        save(req,dict(prefix=prefix,**kwargs))
        return helper(g,out,"dupre_m4_branch.gd","BRANCH ",out/(name+".json"),req)
    def reply(name,label,prefix,b):
        child=f"{name}.{label}.follow"
        save(out/(child+".json"),{"position":b["position"]})
        result=search(out,g,child,4)
        save(out/(child+".result.json"),result)
        return result,step(name,prefix+[b["challenge"],result["line"][0]])
    # Counterfactual controls are NEVER substituted for the actual decisions.
    m1=read("tools/dupre_planning_baseline.json")["challenges"]["cannon34"]
    line=next(row["escape_after_shot"] for row in m1 if row["escape_after_shot"])[:3]
    b=step("cannon34",line,challenge="evade",anchor=line[2]["target"])
    assert b["challenge"] and b["facts"][2]["shot_targets"]
    fresh,_=reply("cannon34","offered_setup",line,b)
    report["offered_cannon34_control"]=dict(line=moves(line+[b["challenge"]]),
        threatened=b["facts"][2]["shot_targets"],answer=moves(fresh["line"]),elapsed_us=fresh["elapsed_us"],credit=False)
    prefix=read(out/"promotion.0.trial.json")["line"][:1]
    if notation(prefix[0])=="c6-c7":
        b=step("promotion",prefix,challenge="Kh7")
        fresh,post=reply("promotion","alternative",prefix,b)
        report["promotion_alternative"]=dict(reply=notation(b["challenge"]),answer=moves(fresh["line"]),
            elapsed_us=fresh["elapsed_us"],promoted=post["facts"][-1]["type_at_target"]=="queen")
    if report["uncapped"][-1].get("followup",{}).get("immediate")=="loses":
        # Did the search not see Bc8, value it incorrectly, or see forced
        # losses for both? Open all root windows outside the timed trials.
        name="cannon158.full4.follow"
        fresh=search(out,g,name,4,-1,"exact-roots")
        save(out/"follow.exact.json",fresh)
        assert fresh["depth"]==4 and all(v["bound"]=="exact" for v in fresh["root_rows"])
        report["follow_exact"]={notation(v["action"]):v["value"] for v in fresh["root_rows"]}
        report["follow_iterations"]=[dict(depth=v["depth"],value=v["score"],pv=moves(v["line"])) for v in fresh["iterations"]]


def grade(out,g):
    test_grader()
    spec=recorded_protocol(out)
    panel=spec["panel"]
    inputs={name:out/(name+".json") for name in panel}
    trials={name:[read(out/f"{name}.{i}.trial.json") for i in range(3)] for name in panel}
    uncapped=[read(out/f"cannon158.uncapped{d}.json") for d in (3,4)]
    build=read(out/"build.json")
    report=dict(protocol_version=spec["version"],protocol_sha256=sha(spec),positions={n:sha(read(f)["position"]) for n,f in inputs.items()},
                build={k:build[k] for k in ("godot","host","head","inputs_sha256")},cases={},uncapped=[])
    report["terminal_scoring"]=scoring_arm(out)
    report["sibling_first"]=sibling_arm(out)
    assert all(r.get("sibling_first",False)==report["sibling_first"] for rs in [*trials.values(),uncapped] for r in rs)
    assert all(r.get("terminal_scoring","flat")==report["terminal_scoring"] for rs in [*trials.values(),uncapped] for r in rs)
    if report["terminal_scoring"]=="distance":
        ctrl=read(out/"qb8.control.json")
        assert ctrl.get("sibling_first",False)==report["sibling_first"]
        check_distance_control(ctrl)
        report["qb8_control"]=dict(value=ctrl["value"],pv=moves(ctrl["line"]),native_line=ctrl["line"],
            elapsed_us=ctrl["elapsed_us"],resolutions=ctrl["resolutions"],
            roots=[v for v in ctrl["root_rows"] if notation(v["action"]) in ("a6-c8","@e8-d6")])
    audits={}; challenges={}; proofs={}
    for name in panel:
        runs=trials[name]+(uncapped if name=="cannon158" else [])
        # Include shallower roots so their consequences can be compared without
        # assuming the deeper move is the only reasonable one.
        choices={sha(m):m for r in runs for l in [r["line"]]+[i["line"] for i in r["iterations"]] for m in l[:1]}
        dest=out/(name+".choices.json");save(dest,list(choices.values()))
        res=engine(g,out,inputs[name],"audit","--reply-facts=on","--audit-choices="+str(dest))["audit"]
        assert len(res)==len(choices) and not any(a["unsettled"] for a in res)
        save(out/(name+".audit.json"),res)
        def indexed(rows,field):
            # Extra audit fields aren't part of the native move identity.
            return {sha({k:(r[field] if field else r)[k] for k in ("from","target","piece_id","kind","path")}):r for r in rows}
        audits[name]=indexed(res,None)
        assert set(audits[name])==set(choices)
        if name in ("quarterly100","promotion","cannon34"):
            data=helper(g,out,"dupre_exam_challenges.gd","CHALLENGE ",inputs[name],dest,
                        "race_control" if name=="promotion" else name)
            challenges[name]=indexed(data,"action")
            save(out/(name+".challenges.json"),data)
        if name=="cannon158":
            f=read(inputs[name])
            f["study"]=source(next(c for c in read(out/"frozen.json")["cases"] if c["id"]==name),archive_dir=None)["grader"]
            path=out/"cannon.grader.json";save(path,f)
            for key,m in choices.items():
                p=engine(g,out,path,"previous-defense","--challenge="+json.dumps(m),"--all-answers=on")
                proofs[key]=p
            save(out/"survival.json",proofs)
    def branch(name,prefix,**kwargs):
        req=out/"branch.request.json";save(req,dict(prefix=prefix,**kwargs))
        return helper(g,out,"dupre_m4_branch.gd","BRANCH ",inputs[name],req)

    shallow={}
    def follow(name,label,prefix,b):
        child_name=f"{name}.{label}.follow"
        save(out/(child_name+".json"),{"position":b["position"]})
        fresh=search(out,g,child_name,4)
        save(out/(child_name+".result.json"),fresh)
        post=branch(name,prefix+[b["challenge"],fresh["line"][0]],immediate=True)
        return fresh,post
    def assess(name,r,label):
        line=r["line"]; root=line[0]; key=sha(root); a=audits[name][key]
        prev=next((v for v in r["iterations"] if v["depth"]==r["depth"]-1),{})
        row={k:r[k] for k in ("depth","attempted","status","stop","nodes","leaves","resolutions","cutoffs","elapsed_us","value","overrun_us")}
        row.update(selected=root,pv=moves(line),native_line=line,shallower_pv=moves(prev.get("line",[])),
            checked_replies=a["reply_count"],floor=a["floor"],immediate_loss=a["loss"],immediate_win=a["win"],
            legal_roots_considered=[notation(v["action"]) for v in r["root_rows"]])
        sound=not a["loss"]
        if name in ("race","win44"):
            row["safe"]=sound and a["win"]
            return row
        if name=="quarterly100":
            row["survival"]=challenges[name][key]["survive_to_impact"]
            row["safe"]=sound and row["survival"]==1
            return row
        if name=="wraith42":
            row["queen_reply"]=notation(a["floor_witnesses"][1])
            row["material_answer"]=a.get("material_answer")
            row.update(wraith_safety(a,spec["version"]))
            return row
        forecast=False; adapts=False; added=False
        facts=branch(name,line)["facts"]
        def promoted(fs): return any(v["type_before"]=="pawn" and v["type_at_target"]=="queen" for v in fs[::2])
        if name=="cannon158":
            proof=proofs[key]
            sound &= proof["status"]=="holds all setups"
            row["survival"]=proof["status"]
            row["refuting_reply"]=notation(proof.get("setup"))
            row["defenses_refuted"]=proof.get("answer",{}).get("defenses")
            if len(line)>=3:
                forecast=branch(name,line[:3],immediate=True)["immediate"]["status"]=="holds"
            challenge="Qb8"
            if prev:
                pre=proofs[sha(prev["line"][0])]
                added=pre["status"]!="holds all setups" or len(prev["line"])<3
        elif name=="promotion":
            sound &= challenges[name][key]["first_promotion_or_king_result"]==1
            forecast=promoted(facts)
            added=bool(prev) and not promoted(branch(name,prev["line"])["facts"])
            challenge="f2"
        else:
            # No predictive credit for an unrelated ordinary capture. Only a
            # forecast showing actual high-value pressure can be challenged.
            def shot(fs):
                return next((i for i,v in enumerate(fs) if i%2==0 and
                    any(t["type"] in ("queen","rook") or t["type"].endswith("_king") for t in v["shot_targets"])),None)
            idx=shot(facts)
            forecast=idx is not None and len(line)>=3
            added=forecast and bool(prev) and shot(branch(name,prev["line"])["facts"]) is None
            challenge="evade"
        row["safe"]=not a["loss"]
        # Unsurvivable roots have no valid defense to demonstrate. Always
        # challenge a real Cannon offense; absent one, use a separate control.
        if (sound and name!="cannon34") or (name=="cannon34" and forecast):
            params=dict(challenge=challenge)
            prefix=line[:1]
            if name=="cannon34":
                prefix=line[:idx+1]; params["anchor"]=line[idx]["target"]
            b=branch(name,prefix,**params)
            if b.get("challenge") and not b["position"]["battle"]["over"]:
                fresh,post=follow(name,label,prefix,b)
                row["challenge"]=notation(b["challenge"])
                row["followup"]=dict(pv=moves(fresh["line"]),depth=fresh["depth"],status=fresh["status"],elapsed_us=fresh["elapsed_us"],
                    immediate=post["immediate"]["status"])
                if name=="cannon158":
                    adapts=post["immediate"]["status"]=="holds"
                elif name=="promotion":
                    adapts=post["facts"][-1]["type_at_target"]=="queen" and post["facts"][-1]["type_before"]=="pawn"
                else:
                    # Conservative: duplicate fire at empty squares isn't proof.
                    adapts=post["immediate"]["status"]=="holds" and bool(post["facts"][-1]["shot_targets"])
                row["predicted_challenge"]=len(line)>len(prefix) and line[len(prefix)]==b["challenge"]
        if credit(r,sound,forecast,adapts,added):
            d=r["depth"]-1
            if (name,d) not in shallow:
                shallow[name,d]=search(out,g,name,d,-1)
                save(out/f"{name}.independent{d}.json",shallow[name,d])
            check=shallow[name,d]
            assert check["status"]=="completed" and check["line"]==prev["line"] and check["value"]==prev["score"]
            row["independent_shallower"]=d
        row.update(sound=sound,forecast=forecast,adapted=adapts,added=added,planning_credit=credit(r,sound,forecast,adapts,added))
        return row
    for name in panel:
        report["cases"][name]=[assess(name,r,str(i)) for i,r in enumerate(trials[name])]
    report["uncapped"]=[assess("cannon158",r,"full"+str(r["depth"])) for r in uncapped]
    for row,r in zip(report["uncapped"],uncapped):
        row["diagnostic_roots"]=[v for v in r["root_rows"] if notation(v["action"]) in ("d3-a6","d3-e4")]
    counterfactuals(out,g,report)
    if not report["uncapped"][-1]["sound"]:
        exact=search(out,g,"cannon158",4,-1,"exact-roots");save(out/"exact.json",exact)
        report["exact_root_scores"]={notation(v["action"]):v["value"] for v in exact["root_rows"] if v["bound"]=="exact"}
    report["motif_pass_counts"]={n:sum(r["planning_credit"] for r in report["cases"][n]) for n in ("cannon158","cannon34","promotion")}
    report["safety_pass"]=all(r["safe"] for rows in report["cases"].values() for r in rows)
    report["pass"]=report["safety_pass"] and sum(v>=2 for v in report["motif_pass_counts"].values())>=2
    write_scorecard(out/"m4.scorecard.json",report)

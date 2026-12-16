"""Trace the ordinary desktop-sandbox search at seven seconds and at natural completion."""
import argparse
import json
from pathlib import Path

from compare_dupre_completion import load_case, NECRO
from review_dupre_fallback import identity, selected
from review_dupre_matches import fixture
from review_dupre_quality import engine
from summarize_dupre_fallback import join
from summarize_dupre_quality import notation

def run(godot, out, paired):
    out.mkdir(parents=True, exist_ok=False)
    for name, record, frame in [("wraith42","android_player_QI_v_dupre_wraith",42),
                                ("necro42",NECRO,42),("minotaur44","laptop_player_wraith_v_dupre_minotaur",44)]:
        fx = (load_case(name,record,frame) if name == "necro42" else
              fixture(json.loads(Path("saved_matches",record+".crpggame").read_text()),record,frame))
        path = out/(name+".fixture.json")
        choices, tests = {}, []
        for budget in ("seven","full"):
            timed = budget == "seven"
            fx["review_context"]["settings"].update(unlimited_time=not timed,unlimited_replies=not timed,think_seconds=7)
            path.write_text(json.dumps(fx))
            r = engine(godot,out,path,"recorded","--attack-query=mask","--deadline-evidence=on","--decisive-detail=on","--pair-screen="+paired)
            assert r["restored_rng"] and not r["performance"]["invalid_root_candidates"] and r["performance"]["backend"]=="classic_core"
            assert r["limits"][:2] == ([7000,4096] if timed else [-1,-1])
            if not timed: assert not r["performance"]["unverified"] and not r["performance"]["fallback_used"]
            (out/f"{name}.{budget}.json").write_text(json.dumps(r))
            choices.update({identity(c["action"]):c["action"] for c in r["deadline_roots"]})
            tests.append(r)
            print(name,budget,r["selected"],r["performance"]["selected_status"],len(r["committed"]),flush=True)
        path_choices = out/(name+".choices.json")
        path_choices.write_text(json.dumps(list(choices.values())))
        a = engine(godot,out,path,"audit","--reply-facts=on","--audit-choices="+str(path_choices))
        (out/(name+".audit.json")).write_text(json.dumps(a))
        for r in tests:
            roots = join(r,a)
            assert any(identity(c["action"])==identity(selected(r)) for c,_,_ in roots)
        assert set(choices)=={identity(v) for v in a["audit"]}

def report(out):
    for name in ("wraith42","necro42","minotaur44"):
        def read(tag): return json.loads((out/f"{name}.{tag}.json").read_text())
        limited, full, audit = read("seven"), read("full"), read("audit")
        targets = {identity(selected(t)) for t in (limited,full)}
        if name == "wraith42":
            targets.update(identity(r["action"]) for r in limited["deadline_roots"] if r["collateral"])
        for label, trial in (("seven",limited),("full",full)):
            print(name,label,notation(selected(trial)),trial["performance"]["selected_status"],
                  len(trial["committed"]),"committed replies",flush=True)
            indexes = {i["index"]: [] for i in trial["deadline_roots"]}
            for seq,e in enumerate(trial["committed"],1): indexes[e["index"]].append((seq,e))
            for r, a, joined in join(trial,audit):
                if identity(r["action"]) not in targets: continue
                # First committed witness of the worst one-reply material floor.
                # If after-root material is already the floor, a reply need not be responsible.
                floor = a["floor"][2]
                witness = next(((seq,round(t/1e6,3),notation(v["reply"])) for (seq,_),(t,v)
                                in zip(indexes[r["index"]],joined) if v["facts"][2]==floor),None)
                print(" ", notation(r["action"]),r["reason"],r["status"],r["covered"],"/",r["total"],
                      "audited hp/queens/material/rooks",a["floor"],"material floor witness",witness)

def compare(before, after):
    for name in ("wraith42","necro42","minotaur44"):
        def full(d): return json.loads((d/(name+".full.json")).read_text())
        a,b = full(before),full(after)
        def roots(t): return [(identity(r["action"]),r["status"],r["covered"],r["score"]) for r in t["deadline_roots"]]
        def ordered(t): return [(e["index"],identity(e["reply"])) for e in t["committed"]]
        assert a["source"] == b["source"] and identity(selected(a)) == identity(selected(b)) and roots(a) == roots(b)
        for k in ("core_resolution_count","legal_action_generation_count","covered_reply_count"):
            assert a["performance"][k] == b["performance"][k], (name,k)
        assert (ordered(a) != ordered(b)) == (name == "wraith42"), name
        ao,bo = ordered(a),ordered(b)
        assert all([e for e in ao if e[0]==root["index"]] == [e for e in bo if e[0]==root["index"]] for root in a["deadline_roots"])
        if name == "wraith42":
            assert ao[:12] == bo[:12]  # All twelve roots receive their first forcing reply in ordinary order.
        print(name, "full search parity; changed visit order:",ordered(a)!=ordered(b))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--pair-screen",choices=("off","on"),default="on")
    p.add_argument("--compare-to",type=Path)
    args = p.parse_args()
    if args.godot: run(args.godot,args.out.resolve(),args.pair_screen)
    report(args.out.resolve())
    if args.compare_to: compare(args.compare_to.resolve(),args.out.resolve())

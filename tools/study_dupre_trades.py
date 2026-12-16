"""Offline Wraith score explanation and forced queen-sacrifice control. Run from project root."""
import argparse
from pathlib import Path

from grade_dupre_m4 import helper
from run_dupre_depth_exam import fixture, notation, read, run, save, sha
from run_dupre_planning_exam import source


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--godot",required=True); p.add_argument("--out",required=True,type=Path)
    args=p.parse_args(); out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()): p.error("use a fresh output directory")
    previous=read("tools/dupre_terminal_leaf_results.json")
    c=next(c for c in read("tools/dupre_planning_exam.json")["cases"] if c["id"]=="wraith42")
    pos=source(c)["fixture"]["position"]
    assert sha(pos)==c["position_sha256"]==previous["positions"]["wraith42"]
    def audit(name,doc):
        path=out/(name+".json"); save(path,doc)
        return helper(args.godot,out,"dupre_trade_audit.gd","TRADES ",path)
    known=previous["post_hoc_wraith_exact_roots"]
    assert len(known)==6
    sac=next(r for r in known if r["mode"]=="full4" and notation(r["line"][0])=="b4-e1")
    wraith=audit("wraith42",dict(position=pos,lines=known,accepted_prefix=sac["line"][:2]))
    w=wraith["records"]
    assert all(r["line"]==old["line"] and r["steps"][-1]["value"]==old["value"] for r,old in zip(w,known))
    # Promotions are already part of material: count actual fresh queen IDs,
    # not a presumed pawn move or a second evaluator bonus.
    assert [sum(bool(s.get("changes",{}).get("promotion")) for s in r["steps"]) for r in w if r["mode"]=="full4"]==[2,1]
    report={"position_sha256":sha(pos),"source_lines_sha256":sha(known),"wraith":w,
            "accepted_prefix":sac["line"][:2],"after_acceptance":wraith["after_acceptance"],"controls":[]}
    continuations=report["after_acceptance"]["continuations"]
    assert len(continuations)==53 and all(r["defender"]["status"]=="holds" for r in continuations)
    losing_promotion=next(r for r in w if r["line"]==sac["line"])
    defenses=losing_promotion["defenses_before_promotion"]
    assert defenses["total"]==61 and len(defenses["avoids_next_kill"])==10 and defenses["allows_next_kill"]==51
    assert [e["data"]["current_hp"] for e in losing_promotion["winning_reply_events"] if e["kind"]=="piece_damaged"]==[1,0]
    save(out/"scorecard.json",report)
    for r in w:
        print(r["mode"],[notation(a) for a in r["line"]],[(s["material"],s["hp"],s["exposure"]) for s in r["steps"]],flush=True)
    # White queen on d3 can hit a two-HP h7 king; the f4 knight can
    # take the queen on d3 because king hits bounce. White's rook and
    # king cover the exit squares. Repeat on the SAME board with +1 HP.
    base=read("tests/fixtures/dupre_replay/planning_pawn_race.json")
    for hp in (2,3):
        name=f"queen_hit_hp{hp}"
        doc=fixture(base,[("white","classic_king","f7",0),("black","classic_king","h7",0),
                          ("white","queen","d3",0),("white","rook","h1",0),("black","knight","f4",0)])
        doc["position"]["pieces"][1].update(max_hp=3,current_hp=hp)
        hit=dict(kind=0,piece_id="unit2",**{"from":[5,3]},target=[1,7],path=[[1,7]])
        control=audit(name,dict(position=doc["position"],hit=hit))
        rows=control["responses"]
        assert rows and any(r["accepted"] for r in rows)
        assert len(rows)==13 and sum(bool(r["witness"]) for r in rows)==(13 if hp==2 else 0)
        save(out/(name+".json"),dict(position=doc["position"]))
        all_roots=run(out,args.godot,name,"exact-roots","cheap","tactical",3,-1,-1,"--distance")
        val=next(r for r in all_roots["root_rows"] if r["action"]==hit)
        assert val["bound"]=="exact"
        assert (val["value"],all_roots["value"])==((999997,999997) if hp==2 else (30,60))
        control.update(hp=hp,position=doc["position"],hit=hit,exact_hit=val["value"],best=all_roots["value"],
                       equally_best=sum(r["value"]==all_roots["value"] for r in all_roots["root_rows"]))
        report["controls"].append(control)
        print(name,"replies",len(rows),"forced win next",sum(bool(r["witness"]) for r in rows),"exact",val,flush=True)
    save(out/"scorecard.json",report)


if __name__=="__main__": main()

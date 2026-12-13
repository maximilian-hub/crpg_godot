"""Offline only. Run serially; see DUPRE_QUIET_CHECKS.md for the frozen panel."""
import argparse
import hashlib
import json
from pathlib import Path

from review_dupre_quality import engine
from review_dupre_fallback import identity, selected
from summarize_dupre_quality import notation

TARGET = "laptop_player_arakne_v_dupre_necro.68"
CONTROLS = ["android_player_necro_v_dupre_cannon_longgame.156", "laptop_player_rhetorician_v_dupre_arakne_fullgame.130",
            "android_brent_first_win_against_slime.158", "android_player_QI_v_dupre_wraith.54"]
# Not used to design or tune the reserve; selected before its transfer runs.
TRANSFER = ["laptop_player_necro_v_dupre_cannon.158","laptop_player_cannon_v_dupre_QI_endgame.108"]


def run():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--godot", required=True)
    ap.add_argument("--fixtures", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--stage", choices=["target","controls","audit","blind","counterattack","counter-work","reserve","reserve-transfer","reserve-audit"], required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    panel = [TARGET] if args.stage == "target" else CONTROLS if args.stage == "controls" else [TARGET]+CONTROLS
    if args.stage == "reserve-transfer": panel = TRANSFER
    elif args.stage == "reserve-audit": panel += TRANSFER
    for name in panel:
        if args.stage in ("counterattack","counter-work"):
            # Positive behavior control from the existing Minotaur characterization.
            fx = json.loads(Path("tests/fixtures/dupre_replay/minotaur_checking_queen.json").read_bytes())
            fx["review_context"]["settings"].update(unlimited_time=True, unlimited_replies=True)
            fp = out / "counterattack.fixture.json"
            fp.write_text(json.dumps(fx))
            reference = None
            timed = args.stage == "counterattack"
            for arm in ("off", "check"):
                flag = "--budget-ms=5000" if timed else "--resolution-cap=595"
                r = engine(args.godot,out,fp,"recorded","--quiet-order="+arm,flag,"--blind=on")
                assert r["restored_rng"] and not r["performance"]["invalid_root_candidates"]
                assert r["limits"][:2] == ([5000,-1] if timed else [-1,-1])
                assert r["king_net"]["nominations"] == [] and not r["king_net"]["steps"]
                if not timed:
                    actual = (selected(r), r["performance"]["selected_status"], r["king_net"]["visits"])
                    assert r["performance"]["core_resolution_count"] == 595 and (reference is None or actual == reference)
                    reference = actual
                (out / (args.stage+"."+arm+".json")).write_text(json.dumps(r))
                print(args.stage,arm,notation(selected(r)),len(r["king_net"]["nominations"]),flush=True)
            return
        if args.stage == "blind":
            expected = json.loads((out / (TARGET+".work.check.trial.json")).read_bytes())
            fx = json.loads((args.fixtures / (TARGET+".fixture.json")).read_bytes())
            for field in ("study", "expected_selected"):
                del fx[field]
            fx["source"] = {"record":"blind","frame":0}
            fp = out / "blind.fixture.json"
            fp.write_text(json.dumps(fx))
            r = engine(args.godot,out,fp,"recorded","--quiet-order=check","--resolution-cap=595","--blind=on")
            assert r["king_net"]["watched"] == {} and not r["king_net"]["advanced_recorded_setup"]
            assert r["selected"] == expected["selected"] and r["performance"]["selected_status"] == expected["performance"]["selected_status"]
            for k in ("nominations","losses","visits","steps"):
                assert r["king_net"][k] == expected["king_net"][k]
            (out/"blind.result.json").write_text(json.dumps(r))
            print("No recorded setup, move, or source label:",notation(selected(r)),"identical at fixed work")
            return
        fp = args.fixtures.resolve() / (name+".fixture.json")
        digest = hashlib.sha256(fp.read_bytes()).hexdigest()
        known = json.loads(fp.with_name(name+".classify.json").read_bytes())
        assert known["fixture_sha256"] == digest
        board = json.loads(fp.with_name(name+".setup.json").read_bytes())
        roots = {identity(x["action"]):x for x in board["roots"]}
        if args.stage in ("audit","reserve-audit"):
            if args.stage == "reserve-audit" and name == TARGET:
                limits_check = engine(args.godot, out, fp, "net-control")
                assert limits_check["positions"][0]["bounded"]["status"] == "loss"
            trials = [json.loads(f.read_bytes()) for f in sorted(out.glob(name+".*.trial.json"))]
            assert trials and all(t["digest"] == digest for t in trials)
            nominations, losses = {}, {}
            for r in trials:
                for n in r["king_net"]["nominations"]:
                    nominations[identity(n["root"]),identity(n["setup"])] = n
                for loss in r["king_net"]["losses"]:
                    losses[identity(loss["root"]),identity(loss["setup"])] = loss
            data = out / (name+".requests.json")
            data.write_text(json.dumps({"nominations":list(nominations.values()),"losses":list(losses.values())}))
            audit = engine(args.godot, out, fp, "quiet-check-audit", "--requests="+str(data))
            assert audit["source"] == known["source"] and sum(x["promoted"] for x in audit["rows"]) == len(nominations)
            assert len(audit["rows"]) == sum(n["options"] for n in nominations.values())
            assert audit["checked_losses"] == len(losses)
            audit["changed_choices"] = []
            off = next(t for t in trials if not t["king_net"]["order"] and t["limits"][0] == 5000)
            changed = {identity(selected(t)):selected(t) for t in trials if t["limits"][0] == 5000
                       and t["king_net"]["selective_check"] and identity(selected(t)) != identity(selected(off))}
            for choice in changed.values():
                v = engine(args.godot,out,fp,"previous-defense","--challenge="+json.dumps(choice,separators=(",",":")))
                assert v["source"] == known["source"] and identity(v["roots"][0]["action"]) == identity(choice)
                audit["changed_choices"].append(v)
            if args.stage == "reserve-audit":
                fixed = {t["king_net"]["reserve"]: t for t in trials if t["limits"][0] == -1}
                assert fixed.keys() == {False, True}
                base, exp = fixed[False], fixed[True]
                if name in (TARGET, CONTROLS[0]):
                    # The work-capped move must itself survive every setup;
                    # refuting the old move is not proof about its replacement.
                    assert base["after_setup"] == "loses" and exp["after_setup"] == "holds"
                    assert any(v["status"] == "holds all setups" and identity(v["roots"][0]["action"]) == identity(selected(exp))
                               for v in audit["changed_choices"])
                if name == CONTROLS[-1]:
                    assert not exp["king_net"]["steps"] and exp["king_net"]["visits"] == base["king_net"]["visits"]
                    assert identity(selected(base)) == identity(selected(exp))
            (out / (name+".audit.json")).write_text(json.dumps(audit))
            print(name,"audit",len(nominations),"nominations;",len(losses),"certificates",flush=True)
            continue
        conditions = [("clock1","--budget-ms=5000"),("clock2","--budget-ms=5000"),
                      ("work","--resolution-cap=595"),("full",None)] if args.stage == "target" else [("clock1","--budget-ms=5000")]
        reserved_trial = args.stage in ("reserve","reserve-transfer")
        if reserved_trial:
            conditions = [("clock1","--budget-ms=5000"),("clock2","--budget-ms=5000"),("work","--resolution-cap=595")]
            if args.stage == "reserve-transfer": conditions.pop(1)
        for j,(label,flag) in enumerate(conditions):
            arms = ["off","order","check"]
            if reserved_trial: arms = ["off","reserve"]
            rotation = ((j + panel.index(name)) if reserved_trial else
                        (j if args.stage == "target" else CONTROLS.index(name))) % len(arms)
            for arm in arms[rotation:]+arms[:rotation]:
                path = out / (name+"."+label+"."+arm+".trial.json")
                if path.exists(): raise ValueError("Use fresh trial paths")
                opts = ["--quiet-order="+arm]
                if reserved_trial: opts.append("--blind=on")
                if flag: opts.append(flag)
                r = engine(args.godot,out,fp,"recorded",*opts)
                k, p = r["king_net"], r["performance"]
                assert r["restored_rng"] and not p["book_hit"] and not p["invalid_root_candidates"] and p["backend"] == "classic_core"
                assert r["source"] == known["source"] and not k["advanced_recorded_setup"]
                assert r["limits"][:2] == ([5000,-1] if label.startswith("clock") else [-1,-1])
                assert {identity(a) for a in r["legal"]} == roots.keys()
                assert p["core_resolution_count"] >= k["steps"] and k["visits"]["nominated"] <= len(k["nominations"])
                assert k["probes"] <= k["visits"]["nominated"] and k["probes"] == k["escapes"]+k["unknowns"]+len(k["losses"])
                if arm == "reserve":
                    assert k["early_slots"] == 0 and k["probes"] <= 1 and k["steps"] <= k["decision_proof_cap"]
                    assert not k["reserve_started"] or (k["forcing_screen_complete"] and k["forcing_before_proof"] == k["visits"]["forcing"])
                    assert not k["watched"]
                if arm not in ("check","reserve"): assert not k["steps"]
                if label == "work":
                    assert p["core_resolution_count"] <= 595
                    assert p["core_resolution_count"] == 595 or not p["incomplete_root_candidates"]
                if label == "full": assert not p["incomplete_root_candidates"]
                chosen = selected(r)
                r.update(digest=digest, immediate=roots[identity(chosen)]["immediate"]["status"], after_setup=roots[identity(chosen)]["setup"]["status"])
                path.write_text(json.dumps(r))
                print(name,label,arm,notation(chosen),r["immediate"],r["after_setup"],p["selected_status"],k["watched"],flush=True)


if __name__ == "__main__":
    run()

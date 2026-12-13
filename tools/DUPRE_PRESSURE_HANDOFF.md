# Bounded pressure handoff (replay experiment only)

**Gate.** Compare ordinary breadth, the previous sticky-focus probe, and a handoff
arm on the same frozen boards. At 700 total core resolutions and three rotated
five-second trials per arm on each target, look for **verified** Rc4 on Slime
166 and preserve verified summon e5 on Necromancer 129 when the work permits.
Record what Dupre plays when the focus *doesn't* finish: obtaining more replies
at the cost of a worse fallback is not a success. Both target searches must
also resolve when uncapped. Preserve the Wraith, Rhetorician, Cannon and
Quarterly controls. If the target/work or short-budget safety gate fails, stop
this scheduling experiment, leave gameplay unchanged and don't consume the
two holdouts. Otherwise run the frozen proposal against both reserved games.

**Change being tested.** Same shortlist, three candidate nominations, three
additional probe opportunities total, same bonus slot allowance (at most one
per normal reply to another root), no added depth. In the handoff arm only:

- Let each nominee sample at most once, during its ordinary legal reply
  evaluation, even if another nominee currently owns the bonus slots.
- Preserve a favorable witness on its own root, with the native reply, legal
  response and net gain. Preserve unfavorable evidence separately: a completed
  individual reply scoring below the existing fallback reference, a witnessed
  defeat, or the prior probe's veto. An evaluator warning is a reason **not to
  spend more work**, not proof that this line loses. Incomplete replies can't
  supply positive or negative scores here.
- Before spending an earned slot, keep its owner if still eligible. Otherwise
  release it and check the existing nominees in order. A replacement must
  independently have a witness, no veto or known loss, and still need replies.
  No transfer of score, verification, safety, or unused credit across rounds.
  The live fallback and the existing caution for partial focuses are untouched.

**Reproduce from the game root** with the locally saved original recordings:

```sh
python3 -B tools/compare_dupre_pressure.py --handoff --stage targets --godot /path/to/Godot --out /tmp/handoff-targets
python3 -B tools/compare_dupre_pressure.py --handoff --stage controls --godot /path/to/Godot --out /tmp/handoff-controls
python3 -B tools/check_dupre_pressure_edges.py --arm handoff --godot /path/to/Godot --out /tmp/handoff-edges
godot --headless --path . --script res://tools/test_dupre_pressure_handoff.gd -- /tmp/handoff-targets/slime166.fixture.json
```

Use fresh output directories. Arms are `off` (no pressure scheduling), `on`
(last experiment) and `handoff`. The fixture runner uses fresh processes,
restored RNG, partial reconstructed history, book off and production search
settings except the specified budgets. It audits chosen paths against all
immediate legal replies with normal secondary-choice policies. Fixed work
counts actual core resolutions, not CPU time; headless slice timings are not FPS.

## The cutoff matters

On Slime, a positive exchange is not enough. Ra3 and Rc4 both have a line in
which a queen takes the rook and Black recaptures the queen. But after Ra3
White can take with the **b2 pawn** instead. The handoff arm samples both ideas,
retains separate evidence and spends its bonus slots on Rc4. Its first warning
on Ra3 was actually the completed evaluation of Qc3xa3, below the fallback
reference *despite* the favorable immediate recapture. The independently
checked b2xa3 is another, worse reply. Don't report that the handoff was
triggered specifically by the pawn capture, or that a negative score proves
a forced loss.

At 700 resolutions Rc4 had 78/81 replies covered. It was **not verified**.
Spending the budget there left Kb6 with 15/17 forcing replies, while Ra3 had
completed its 15/15 forcing screen. Under the existing risk categories Ra3 was
clear, Kb6 was uncertain, and the incomplete bonus root could not borrow a
better safety label. Dupre selected Ra3, even though it had incurred a 25.59
evaluation-point warning and ordinarily Dupre chose Kb6. That warning is
real but below the severe-loss threshold; it is not 25.59 pieces lost.
The move picked when the experiment just misses is a cost of the scheduler.

| Slime resolution cap | 650 | 700 | 725 | 750 |
|---|---:|---:|---:|---:|
| Replies covered for Rc4 (of 81) | 71 | 78 | 80 | 81 |
| Selected | Rc4, fallback | Ra3, fallback | Ra3, fallback | Rc4, verified |

### Target results

| Case | Normal breadth | Previous probe | Handoff |
|---|---|---|---|
| Slime: five-second verified Rc4 | 0/3 (Kb6 each) | 0/3 (Kb6 each) | **3/3** |
| Necromancer: five-second verified summon e5 | 0/3 | **2/3** | **2/3** |
| Slime: fully resolved shortlist (resolutions / seconds) | 2,087 / 13.50 | 2,089 / 13.32 | **837 / 5.43** |
| Necromancer: fully resolved shortlist | 3,386 / 22.50 | 1,746 / 16.41 | 1,747 / 12.28 |

All three uncapped searches chose the same move on each board, with no
invalid or unfinished roots. Slime needed fewer resolutions because an exact
candidate became available for existing pruning, not because each simulation
got cheaper. At 700 resolutions Necromancer summoned e5 in both probes;
ordinary Dupre retreated the bishop. No new strength claim for Necromancer.
On Slime, the scheduler rejected the adverse Ra3 line *before* granting it
any bonus: same-round screening passed directly to independently witnessed
Rc4. On Necromancer it did release a completed e5 focus and grant slots to
a separately witnessed c5. Neither transfers score or verification.

All 36 control decisions preserved Wraith Qxc7, Rhetorician Qxh2, Cannon
Ke7 and Quarterly Kf1. Across the [66-decision results](dupre_pressure_handoff_results.csv),
no selected move allowed immediate defeat in the independent reply audit.
That does not rule out material blunders. Headless median longest slice per
timed decision was 29.0 / 23.5 / 17.3 ms (normal / previous / handoff); worst
272.4 / 165.1 / 93.6 ms. Fourteen observations per arm, no rendered or mobile
measurement: no frame-time or hardware-independent strength claim.

The state-contract test, one-resolution interruption and poisoned-rook edge
checks passed. In the poisoned position Rc4 was not shortlisted; the audit,
not the scheduler, established that the rook could be taken. The separate
rules-core replay checked b2xa3 after Ra3 and Qc3xc4 Qa2xc4 after Rc4.

**Decision: close targeted pressure scheduling; neither prototype ships.**
The fixed-work fallback regression fails the gate despite the three good timed
choices. Both held-back games remain unused. Next, look for the same type of
fallback failure on decisions made by *ordinary* Dupre before designing
another change. Don't promote a partial root, raise the default clock or
adjust king heuristics to cover this specific experiment.

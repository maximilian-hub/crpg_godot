# Major-piece pressure: an offline scheduling experiment

**Question.** Can five seconds buy enough evidence to choose a purposeful major-piece threat,
without treating an unfinished branch as safe? The prior [decision scorecard](DUPRE_DECISION_QUALITY.md)
identified White's e5 Bone Pawn and Black's Rc4 as opportunities. The experiment is a
fixture-harness subclass; it is not a sandbox setting or part of the live brain.

**Decision rule fixed before testing the holdouts.** At matched work (700 authoritative
resolutions, including probe continuations) and in serial five-second A/B trials, look for a
useful verified move on the two target positions. An unverified change isn't a success just
because it matches the full search. Keep the Wraith checker capture, Rhetorician queen
rescue, Quarterly survival and either credible Cannon plan. Check that both unlimited
target searches resolve normally. If these gates pass, run the two previously reserved
games once as a panel with the same settings and unchanged proposal; otherwise stop and
keep them in reserve. Two time trials per arm, alternating order. Do not tune on holdouts.

**What changes.** The shortlist, evaluation, depth and normal fallback logic stay the
same. Skip emergencies with shortlisted king defenses/king hits or major-exchange
monitoring. In settled roots, look only for a newly moved or created cheaper piece that
now attacks an enemy rook or queen. The first version nominated only the first root
with the largest material gap. In Slime it tested Ra5, rejected it, and never tried
Rc4. Before opening holdouts we revised nomination once: share the same three probes
across up to three equally high-gap roots, in shortlist order. Still focus at most
one, and only after seeing a favorable exchange. Geometry is only a nomination. Keep lethal and king-hit
replies first, then bring forward existing forcing captures of the attacker and
countercaptures. Keep each path, classification and reply slot intact after reordering.

Test at most three sampled replies. Require an actual legal capture of the same major
from the resulting state (or recapture by another piece if the attacker disappeared),
positive net material against the pre-move board, and an intact king not under direct
attack after the answer. No priority for an untested geometric threat; no proof the enemy
must accept it. A failed capture probe after the attacker is removed can veto focus.
A completed, unfavorable escape taking a different major or hitting the king also
stops extra work. Partial scores are never used to *promote* a move.

A witness earns up to one extra reply on the focus root per normal reply just given
to another root. The ordinary round happens first. Use the normal evaluator and
stop extra slots on known loss. Favoritism cannot improve the incomplete root's
risk category: reuse the search's existing extra-screen flag. To call the candidate
verified, Dupre must still cover all required replies by the existing rules.
This can change *which* root finishes first; it does not establish that root beats
all the roots still unfinished. A second audit checks the actual selected moves against
all immediate legal replies with the normal reaction policy.

From the game root:

```sh
python3 -B tools/compare_dupre_pressure.py --godot /path/to/Godot --stage targets --out /tmp/pressure-targets
python3 -B tools/compare_dupre_pressure.py --godot /path/to/Godot --stage controls --out /tmp/pressure-controls
python3 -B tools/check_dupre_pressure_edges.py --godot /path/to/Godot --out /tmp/pressure-edges
```

Use fresh directories. Use `--timed-only` for repeat clock comparisons; reserve
`--stage holdout` until the frozen proposal passes the initial gate.
Outputs include native moves, focus witness, probe count and veto, number of
extra replies, exact/partial status, elapsed time, legal actions, counts and one-reply
audits. Same number of resolutions does not imply equal cost: reply generation,
static evaluation and yielding also take time. Desktop headless timings are not FPS.

## What happened on the two targets

The [48-row results table](dupre_pressure_baseline.csv) includes all final
target and control decisions, plus the two additional deadline pairs per target.
These are repeated decisions on six boards, not 48 independent games.

| Decision | Equal work: normal → probe (700 resolutions) | Five seconds | Natural completion |
|---|---|---|---|
| Necromancer 129 | Bf1, 160 covered replies → **summon e5, verified**, 181 covered | Final version verified e5 in 2/4; baseline 0/4. Other two probe runs chose Bf1. | Same e5 move. 3,386 → 1,746 resolutions; 812 → 460 covered replies. |
| Slime 166 | Kb6 → Kb6, both 151 covered; no extra slots earned | Kb6 in both arms, both versions | Both choose Rc4. |

* **Necromancer:** The probe saw Qd6xe5 followed by f4xe5: the enemy queen
  can take the newly summoned pawn, but cannot get away with it. That is a
  witness, not the predicted reply. The focused search still had to finish
  **all 81** opponent replies, conditional on the usual reaction policy. At
  700 resolutions it did so; the ordinary scheduler was at 16/81. The two
  timed misses stopped at 68/81 and 76/81 (535 and 597 total resolutions).
  The 700-work success and the timed misses are compatible. When the exact
  root was established earlier, existing pruning also removed work from
  the *completed* search, which on this run took 21.5 → 13.6 s. That is
  less work on this tree, not evidence that individual simulations got faster.
* **Slime:** Version one spent the nomination on Ra5. The final version
  admitted Ra5, Ra3 and Rc4, but Ra3 supplied the first positive witness:
  Qc3xa3 Qa2xa3. That really is a queen for a rook—*if White takes that way*.
  White need not use that queen: **the b2 pawn can take the a3 rook instead**.
  In isolated completed evaluations b2xa3 was Ra3's worst reply (−65.59);
  Qc3xc4 was Rc4's worst (−6.17), where Qa2xc4 is available. Negative evidence
  had already lowered Ra3's search evaluation enough
  to stop extra work. The guard did its job. The scheduler, however, had
  committed its single focus and never gave Rc4 the same opportunity. At
  fixed work it spent zero bonus replies. Rewarding a threat based on its
  best-looking exchange would have been the wrong fix.

**Controls and boundaries.** Across 12 matched A/B pairs (fixed work and two
deadlines on each of four controls), the chosen actions were unchanged:
Wraith Qxc7, Rhetorician Qxh2, Cannon Ke7 and Quarterly Kf1. No selected
move in the primary six-position panel admitted an immediate terminal loss
in the independent audit. A one-resolution interruption produced no witness,
no bonus and no verified move. Removing the a2 queen made Rc4 vulnerable to
Qc3xc4; the independent audit confirmed the rook loss. On that altered board
the normal shortlist omitted Rc4 entirely, so non-selection is **not** evidence
that the probe screened that particular move. The nominated Ra5 likewise
earned no bonus. These are narrow controls, not a general safety proof.

Responsiveness was not cleared for rollout either. Across the 16 final timed
trials per arm, the median of each turn's longest reported uninterrupted slice
was 17.3 ms off vs 41.2 ms on (worst 138.0 vs 201.0 ms). These noisy headless
runs do not identify the cause of the spikes or measure rendered FPS.

**Decision: do not enable it in the game.** The proposal demonstrates useful
work allocation in Necromancer but failed the two-target gameplay gate. Do not
open either holdout or claim a playing-strength or rendering improvement.
The next question is narrower: can evidence from an *unfavorable* reply
disqualify the current focus early enough to test a second credible alternative,
without increasing the total probe allowance? An alternative still has to earn
its own witness and finish to count as verified. Test it against the same two
moves before collecting more games or changing the default five-second budget.

Follow-up completed: the [handoff replay experiment](DUPRE_PRESSURE_HANDOFF.md)
found the better rook move sooner, but exposed a worse fallback just before
verification finished. Keep both schedulers offline.

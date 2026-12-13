# Dupre decision-quality scorecard

Question: when more time changes a move, what does it buy on the board?
This is a baseline of the production brain, not a new playing policy, a
strength rating, or a tournament. No deadline or reply cap was added to the
completion run.

## Method

The [frozen panel](dupre_quality_cases.json) names the recorded move, hashes
the settled position **before** it together with the historical action, and
states acceptable gameplay outcomes rather than prescribing a move. Six
different games are diagnostic. Two other games are reserved: no current
decisions or audits on either holdout; use them after selecting a patch.
“Held back” is relative to this milestone, not a claim nobody ever looked at
those games. Wraith is deliberately a known good control.

From the game root, with the original exports in `saved_matches/`, run these
serially into fresh directories:

```sh
python3 -B tools/review_dupre_quality.py --godot /path/to/Godot --out /tmp/quality-trials --budgets 500 2000 5000 20000 full original
python3 -B tools/review_dupre_quality.py --godot /path/to/Godot --out /tmp/quality-audits --audit-from /tmp/quality-trials
python3 -B tools/summarize_dupre_quality.py /tmp/quality-trials /tmp/quality-audits
```

Each decision starts a fresh Godot process with the same settled position,
captured RNG, and reconstructed history. The book is off: none of the six
recorded decisions was a book hit. Private session history is not completely
recoverable. Only the time limit changes across the five main columns (work
cap off). `original` restores the recorded time **and** work settings, but
still uses today's brain. Native action paths, pruning, secondary-choice
policies and the normal shortlist are retained. Timings are desktop headless,
not mobile or rendered frame times.

The untimed audit is separate from search: all legal first moves, including
ones outside the shortlist, and all legal immediate opponent replies are
resolved by the authoritative core. It checks defeat, HP, friendly queens and
rooks, and net material. The minima may arise on **different** replies.
For a move's worst immediate material reply we also check possible immediate
answers; this is one exchange example, not a full extra ply for every reply.
Neither avoiding loss for one reply nor agreeing with the completed search
certifies long-term quality.

## Results: does the move get better?

Intel Mac, Godot 4.5.2, live-default breadth scheduler and evaluator. F means
timeout fallback; V means the *chosen move* was verified at the existing depth,
conditional on the usual reaction policies. At full completion all six had zero
invalid or incomplete candidates. Coordinates name targets, not guaranteed
damage. The [36-row scorecard](dupre_quality_baseline.csv) gives actual elapsed
time, covered replies, stop reason, candidate counts and board outcomes per run.

| Dupre / frame | 0.5 s | 2 s | 5 s | 20 s | No limits (elapsed) |
|---|---|---|---|---|---|
| Cannon 34, Black | Ke7 F | Ke7 F | Ke7 F | Mortar f5 V | Mortar f5, 12.11 s |
| Wraith 14, Black | Kd7 F | Qxc7 F | Qxc7 F | Qxc7 F | Qxc7, 22.94 s |
| Slime 166, Black | Kb6 F | Kb6 F | Kb6 F | Rc4 V | Rc4, 13.07 s |
| Rhetorician 20, Black | Q hits Kf1 F | Qd4 F | Qxh2 F | Qh1 V | Qh1, 15.30 s |
| Quarterly 100, Black | Kf1 V | Kf1 V | Kf1 V | Kf1 V | Kf1, 0.51 s |
| Necromancer 129, White | Bf1 F | Bf1 F | Bf1 F | Bf1 F | Summon e5, 23.93 s |

Five seconds and completion chose different moves in four of six positions.
That does **not** mean four improvements. Across 264 legal roots and 17,047
settled replies, no selected move allowed immediate terminal defeat; two
half-second decisions nevertheless lost valuable material. Independent repeats
of the 0.5 s and 5 s cells in the five nontrivial positions reproduced all ten
choices, with different reply counts. Restoring the original settings changed
no five-second choice except Cannon (no clock, work cap on: mortar f5).
This is a deliberately selected, mostly Black sample, not a win-rate estimate.

* **Cannon — two credible plans.** Ke7 brings a 2×2 shot covering the enemy
  queen on d1 and king on e1 into range if they remain there. Shooting f5
  immediately threatens the Bone Pawn on f5 and bishop on g5, but lands three
  rounds later. Neither plan loses a king HP, queen or rook on the next reply;
  their worst net material balance is the same (−10). The step was shortlisted
  and actually scored higher when finished (72.7 vs 68.7); within its five-point
  tactical margin Dupre favored the shot's policy score. This is not a failure
  to see Ke7 or proof that the shot wins material. Do not buff Cannon on this evidence.
* **Wraith — deadline matters below the usual playing budget.** At 0.5 s not
  one reply completed. Kd7 lets the checking knight take the a8 rook; Qxa8 can
  recapture the knight but cannot recover the rook. Qxc7 removes it immediately,
  keeping both rooks against all 52 legal replies. By five seconds the decision
  log actually contains the knight-takes-rook witness. More time then buys
  verification, not a better defense.
* **Slime — the more active move is real, the win is not proven.** Kb6 keeps
  the rook but puts no immediate pressure on the queen on c3. Rc4 attacks her.
  If White grabs the rook with Qxc4, Black has Qa2xc4: a queen for a rook. A
  one-reply material floor alone misleadingly favors Kb6 (−24 vs −29); after
  the recapture the balance is −20. White needn't accept. Both moves were
  admitted and had finished their forcing screens at five seconds (17/17 and
  18/18); neither had an exact score. The king step's policy score was +0.07
  vs −2.10 for the rook. A promising root lost a fallback tie, not a legal move.
* **Rhetorician — the five-second move already does the job.** The cheap king
  hit at 0.5 s costs White one of four HP; Black's queen returns to g1, where
  Kxg1 removes her. The six-reply run already logged that nine-point exchange
  but lacked a sufficiently screened rescue. At five seconds Qxh2 keeps the
  queen against all 35 replies and wins a pawn; Qh1 also protects her, but has
  a one-reply material floor of +3 vs +4. We have no gameplay reason to replace
  Qxh2 with Qh1. A completed search is not the answer key.
* **Quarterly — preserve this control.** The one-HP king stays alive on f1
  against all 37 replies. From d1 or d2 the queen on d7 can kill it immediately.
  Both other safe escapes count; the mortar is part of the authoritative state.
  All budgets resolved the same three candidates and refuted the other two.
* **Necromancer — clearest five-second opportunity.** Bf1 saves the bishop
  attacked by its counterpart on e6. Summoning on e5 both adds a pawn and
  attacks the queen on d6. If Black takes the bishop on h3 instead of answering
  the threat, the new pawn can take the queen. Neither choice exposes White's
  one-HP king to a winning reply. Both were shortlisted, both had 17/23
  forcing replies covered at five seconds, and both had finished that screen
  at twenty. At twenty the summon had 78/81 total replies; its score was not
  exact. The fallback favored a material rescue over an ordinary-policy
  summon despite their policy scores (3.75 vs 9.09). Completed scores were
  118.91 vs 161.47. This is a specific *tempo* opportunity, not a reason to
  summon whenever ready.

  The independent audit found a third sensible choice: Bxe6 simplifies and
  had the best one-reply balance floor (+16 vs +13). It ranked 39th of 79,
  missing the ten retained moves. An offline, single-root run through all 73
  replies scored it 152.19: better than retreat, but below the summon even if
  admitted. This distinguishes a shortlist omission from the cause of the
  actual five-second choice. Reproduce with the same uncapped fixture and
  `--mode=isolated-root '--choice={"kind":0,"from":[5,7],"target":[2,4],"path":[[2,4]]}'`;
  this measures one branch, not what the production brain selected.

## Decision

**Next experiment: can Dupre spend an early reply on testing a concrete major-
piece threat, and use that evidence when choosing between unfinished moves?**
Start with Necromancer e5 and Slime Rc4: a pawn and a rook reach the same
strategic idea. Both moves already pass candidate selection. First trace the
cheapest discriminating reply (take the attacker, ignore the threat for a
counterattack, or escape with tempo). Compare against the existing fallback
at equal work, then at five seconds. Do not give points merely for attacking a
queen, treat forced responses as certain, discard immediate king safety, or
compare optimistic partial minimax scores. If a small verification change
doesn't produce useful moves without sacrificing the five-second protections
above, stop. Only then run the two reserved games on baseline and proposal.
No playing code, new depth, longer default clock or native port in this review.

Follow-up: the [major-pressure experiment](DUPRE_MAJOR_PRESSURE.md) tested this
proposal at matched work, at five seconds and to completion. Its results and
rollout decision supersede the proposed next step above.

# Dupre: representative decision review, December 2026

**Current policy.** [Earlier Android notes are archived in place](../AI_ROADMAP.md#which-evidence-counts). The inventory accepts new Android and laptop annotations for review. It filters old Android single notes and multi-frame reports by original game creation time. Earlier inventories and comments below describe historical reviews. Keep replay paths intact. Use independent rules checks and fresh reviews for quality decisions.

## Follow-up: Quarterly's Philidor recovery (display frame 15)

In `dupre_QI_frame15.crpggame`, zero-based action 14, Black developed the f8 bishop to e7 in reach of White's f6 pawn. This was **not** a search timeout: the record shows a book hit, four previously played book moves and zero replies. The saved position, recorded RNG, Philidor family and fifth-move recovery recommendations reproduce …Be7 on the pre-fix brain. It was the only usable recommendation, scored −1.5 against a −2.0 book cutoff. A defender on e7 was enough to pass the undefended-piece check.

The rules confirm …Be7 fxe7 Qxe7 trades a bishop for a pawn. This is a **local** loss, not proof that all Black replies lose material: Black can instead play …Qxd5 and take White's knight. The book hadn't verified either continuation. The fix consults the existing destination exchange estimate only for quiet non-pawn, non-king recovery moves; a loss of two pawn units or more removes that recommendation from the fast path. Other recommendations stay eligible. If none remain, normal search can still consider the legal move and its compensation. Recognized lines, captures, king rules and the search evaluator are unchanged.

On the seven-second replay the replacement was a7×a2, using the pawn's recorded rook grant. Normal breadth search with both limits removed and the reconstructable history chose the same action: six exact roots, 269 covered replies, no invalid candidates. Separate rules audits settled all 44 replies to a7×a2 and all 46 to …Be7. Neither allows immediate defeat. The former preserves all four Black king HP against those replies; the latter allows one HP of damage. This isn't a forced win or proof the granted pawn survives. The regression requires handoff to search, **not** a prescribed substitute. Moving the white f6 pawn to g5 makes the defended exchange on e7 affordable and …Be7 remains an instantaneous book option with zero simulations.

Pinned input: [position before …Be7](../tests/fixtures/dupre_replay/quarterly_philidor_before_be7.json). Reproduce the book decision and counterfactual with `godot --headless --path . tests/headless/dupre_opening_book_characterization.tscn`.

## What the recordings can tell us

**Opening recovery — disastrous dupre opening, replay frames 9 and 13.**
After the off-book 1.f3 against Minotaur, the recorded Nimzo-style recovery
ignored c3 attacking Bb4, then b5 attacking Nc6. Recovery now hands the turn
to normal search if an enemy pawn can take a friendly bishop or knight, even
if that pawn could be recaptured. This isn't a veto on a deliberate trade.
On separate seven-second headless replays of the two pre-move boards, Dupre
chose ...Bc5 and ...Nd4 respectively (timeout choices, not forced moves).
The [regression fixture](../tests/fixtures/dupre_replay/nimzo_recovery_before_nc6.json)
pins the first board; four recorded legal moves reconstruct the second. The
opening-book suite also checks safe off-script development and the recognized
Nimzo ...Bxc3 exchange, both without simulating replies.

The Godot record codec read all 21 schema-v2 exports: 14 Android and seven macOS,
1,478 frames, 888 AI decisions, 806 search turns and 532 fallbacks **before**
deduplication. After matching board-and-committed-action histories there were
844 distinct recorded Dupre decisions. Four exports are entire prefixes of
longer recordings. Other distinct games share a record ID; annotations on
excerpts are still valuable. The inventory retains each export's notes,
settings, platform, telemetry and overlap lengths. This is a selected corpus,
not a win-rate sample. In particular, the Android “first win against Slime”
record includes moves by both CPUs, with different time settings; the
selected frame is White's Quarterly king, not Slime.

The benchmark manifest fixes four issue decisions, three limited-coverage
decisions and three controls, recording the gameplay expectation before the
reruns. Frame numbers below are **zero-based action-frame indices** (add one
for the displayed frame). Each input is the board at the preceding frame.
All ten original decisions used search. Current trials run headless on the
same Intel Mac using Godot 4.5.2; “Android” describes the source, not the
benchmark hardware. Histories are partially reconstructed; see the
[reproduction guide](REPLAY_PERFORMANCE_TELEMETRY.md#ten-decision-gameplay-review).

## How to read the evidence

Three timed runs measure move variation and actual replies completed. The
Cannon mortar recording had unlimited time: its recorded-settings trials
measure completion, not deadline performance. Fixed-work trials run twice
with a 48-leaf cap shared with tactical extensions. Diagnostic trials are
separate: they expose policy rank, shortlist, reply identity and completion.
The one-reply audit measures consequences for **all legal roots**, even
actions Dupre did not admit. It is not an independent deep chess engine;
secondary choices use Dupre's existing resolver. A safe queen retreat means
no audited immediate reply takes the queen, not that she is safe forever.

The historical and original review runs' aggregate evaluation timer is
not reliable: the core path then passed a zero start time when detailed
profiling was off. Some totals exceed the duration of the decision. Use
actual work counts and end-to-end time for those files. The subsequent
reply-cost milestone fixed this for new decisions, not old recordings.

## What the four issue reports show

* **Wraith defense, index 14 — reasonable current choice.** In the recording
  the rook moved a8–b8. White could immediately reduce Wraith from four HP to
  three. Current Dupre moved the king e8–d7 in all three trials. Every audited
  immediate reply left the king on four HP. This is a genuine defensive
  difference, not proof that the new move is best over the whole game.
* **Minotaur, index 24 — coverage-limited, not a missing Charge.** Charge
  e8–e2 ranked fifth and entered the shortlist. It takes the queen and can
  leave Minotaur on two of three HP; the two timed retreats preserve all
  three but leave a much worse one-reply material balance (+4 versus −5
  for Black, comparing the worst material replies). In the diagnostic trial
  Charge had screened three of nine forcing replies. Neither an illegal
  ability nor a universally safe invasion explains this decision.
* **Rhetorician queen, index 20 — a reproduced bad exchange.** The flag is at
  22, *after* the queen disappeared. At 20, the queen hit Cannon from g1,
  reducing it from four HP to three without displacing it. At 21 Cannon took
  the queen. All three current timed trials chose the hit. It ranked **30th
  of 34** by ordinary policy but was retained as a direct king attack. The
  queen-saving moves Qh1 and Qxh2 ranked first and second; both were searched
  and both kept the queen against all immediate replies. In the separate
  diagnostic run Dupre evaluated Cannon's actual capture. The hit and those
  escapes all had complete forcing coverage in the same fallback risk band.
  Within that band the selector puts the reason “king attack” ahead of
  “material obligation,” before comparing policy scores. The bad choice
  does **not** require blindness to the recapture or an undersized shortlist.
* **Cannon, index 34 — a shortlist omission, strategic verdict unresolved.**
  Cannon fired at g5 in all three runs, after verifying the retained options
  under its reaction policy. Three forward king steps were legal, ranked
  36th, 37th and 73rd; none entered the six candidates. Two of those steps
  match the shot's one-reply king-HP and material floors. That's evidence
  that Dupre did not compare relocation to firing here, not that relocating
  would have won or that mortar was wasted. Cannon's delayed impact makes
  one-reply material an especially poor proxy for its long-term value.

## Ten-case baseline

[Machine-readable trial results](dupre_review_baseline.jsonl) retain the move
paths, limits, counts and elapsed times for comparison with the next patch.

“Replies” is the median across the three recorded-settings runs. “Fixed”
is actual reply count / median decision milliseconds across the two 48-leaf
runs; quiescence also spends leaves. Candidate count is not capped at six
when mandatory moves apply. All three trials agreed on move and verification
status except the noted Minotaur move variation.

| Case (index) | Current move; recorded-settings status | Replies | Fixed | Interpretation |
|---|---|---:|---:|---|
| Wraith defense (14) | Kd7, fallback | 103 | 22 / 1611 | Reasonable defense; historical rook move allowed immediate damage. |
| Minotaur Charge (24) | Kd7 twice, Kf8 once, fallback | 99 | 23 / 1328 | Charge admitted; king safety versus a queen, not a missing ability. |
| Rhetorician queen (20) | Queen hits f1, fallback | 268 | 30 / 1174 | Misjudged exchange in fallback despite seeing the recapture. |
| Cannon mobility (34) | Mortar g5, verified with reaction policy | 363 | 15 / 715 | Advances not shortlisted; no demonstrated superiority over the shot. |
| Slime defense (44) | Ke7, fallback | 361 | 28 / 709 | Reasonable: preserved all six HP against immediate replies. **Zero** legal Engulfs. |
| Necromancer invasion (13) | Qh4, fallback | 251 | 27 / 1803 | Coverage-limited, not summon blindness: 16 legal summons, six retained. Every summon and Qh4 could lose one HP; no move guarantees keeping both. |
| Quarterly vs Slime, Android (49) | Ke4, fallback | 36 | 16 / 2694 | Reasonable immediate result: worst reply leaves two HP, the queen and +8 material. Does not establish long-term optimality. |
| Quiet development (5) | Bc5, verified | 137 | 40 / 1113 | Reasonable: develops a minor piece; matched the game. |
| Minotaur army vs Cannon (44) | Rook hits e1, verified | 0 | 0 / 149 | Correct immediate win. Zero replies here is success, not a throughput failure. |
| Quarterly endgame (100) | Kf1, verified | 184 | 48 / 233 | Reasonable immediate escape from two queens; does not promise a drawn endgame. |

Fixed-work repeats agreed in **all ten** on full selected action/path, reply
and resolution counts, evaluation/copy counts and root-status counts. All ten
historical choices were still legal. Eighteen of 30 recorded-settings trials
ended unverified. This is a deliberately issue-heavy benchmark, not an estimate
of Dupre's overall fallback rate. Times come from cold-process headless runs on
one Mac; system load and thermal state were not controlled. No Android speed
or rendering claim follows from them.

## Does more search change the answer?

Yes, in both disputed cases tested. Removing the wall-clock limit while
retaining the same 4,096-leaf cap and candidate settings gave:

| Case | Normal budget | Extended decision | Coverage |
|---|---|---|---|
| Minotaur | 5 s: retreat, no exact roots | **Charge e8–e2** | 551 replies; 1 exact root, 12 pruned |
| Rhetorician | 10.8 s: hit the king, no exact roots | **Qh1, saving the queen** | 443 replies; 5 exact roots, 9 pruned |

Neither extended run left incomplete roots. The completed search is evidence
about Dupre's preferences under his current evaluator, not proof of best play.
Minotaur's board is a good future **search coverage** fixture. The queen board
is a better immediate **decision quality** fixture: the ordinary search
already encountered the loss and had queen-saving alternatives.

## Recommend one next patch: price a demonstrated major-piece loss in fallback

When comparing unverified moves within the same risk band, don't award a
nonlethal king hit automatic precedence over saving a major piece if a
completed forcing reply already shows the attacker being lost for inadequate
compensation. Use concrete material/king consequences of the observed exchange,
not an incomplete minimax score or a blanket reduction to king-attack priority.
Preserve immediate wins, necessary defenses, and cheap king hits; don't
pretend that not having observed a bad reply proves a move safe.

**Acceptance:** on the queen fixture with the recorded 10.8 s budget, all
three trials should keep the queen (any safe square is acceptable) or
demonstrate a compensating win. The fixed-work regression should exercise
the actual capturing reply, and the immediate-lethal rook control must still
win. Include a separate low-cost nonlethal king-hit control to guard against
overcorrection. Rerun the ten-case baseline and report any lost tactical
coverage or new terminal loss. Don't require the Minotaur case to choose
Charge to pass this patch; that is a different diagnosis.

## Patch verification: witnessed major-piece sacrifices

The check now runs only inside unverified fallback. It uses completed,
settled replies to the admitted rook/queen hit and alternative moves of
that same piece. A one-HP attack leaving the opponent on at least two HP
doesn't get automatic precedence when a reply removes the attacker for a
net loss of at least three pawn-equivalents and a same-risk rescue has
finished forcing coverage without a comparable loss. The diagnostic names
the captured piece, reply and net loss. The selected rescue is still marked
unverified. No further moves are simulated to make the comparison.

The checked-in position fixture is the Rhetorician board before action 20;
the regression does not require the full saved match. To test both simulation
backends, run the scene once normally and once with the final arguments:

```sh
godot --headless --path . tests/headless/dupre_major_exchange_characterization.tscn
godot --headless --path . tests/headless/dupre_major_exchange_characterization.tscn -- --model
```

The deterministic gate stops between replies. After 30 replies it has seen
the capture but lacks a screened rescue; after 200 it selects an audited
queen escape without claiming an exact result. These reply counts differ
from the 48-leaf performance cap, which also counts quiescence extensions.

In three 10.8-second trials, the original g1–f1 hit became Qxh2 three times;
Cannon's g1 recapture cost nine material points in the rejected line. Qxh2
keeps the queen against every immediate audited reply. Removing the deadline
still produced verified Qh1 (443 replies), as before. The cheap bishop-hit
regression and the immediate-lethal rook control both still pass.

All ten 48-leaf fixtures matched the pre-patch reply, core-resolution and
legal-generation counts. Median recorded-settings replies before → after:
Wraith 103→126, Charge 99→103, queen 268→275, mortar 363→363, Slime 361→261,
Necromancer 251→164, mobile Quarterly 36→39, quiet 137→137, immediate win
0→0, endgame 184→184. These timings were not isolated: other tests ran
during parts of the suite. Do not interpret the deltas as a speedup or a
measured regression. One Necromancer timeout selected Nh6 instead of Qh4
without activating the new rule: it still survived the immediate reply but
could lose its queen (audited material floor −9 instead of −3). The other
two trials selected Qh4. That is a remaining coverage-sensitive fallback,
not a reason to weaken the forcing-coverage requirement on rescues.

## One-reply defense scheduling experiment

**Decision: keep the scheduling change offline.** We reproduced the queen
loss, but moving one reply earlier only helped at specific cutoffs. The
stronger finding is a reproducible search-completion bug shared by both arms.

Both arms restore the same fixture and RNG and run the existing search with
no wall-clock deadline. The experimental arm can use one extra forcing slot
per decision, only after a whole breadth round, only on the highest-policy
viable king defense, and only when one forcing reply remains. It changes no
evaluation, status or selection rule. An interrupted reply is not evidence.

| Necromancer cap | Normal breadth | Finish defense first |
|---|---|---|
| 156 completed replies | Nh6 | Nh6 |
| 157 completed replies | Nh6 | Qh4 |
| 158 or 164 completed replies | Qh4 | Qh4 |
| 1,137 core resolutions | Nh6 | Nh6 (Qh4's last reply interrupted) |
| 1,139 core resolutions | Nh6 | Qh4 |

The first 156 replies match in identity, score and completion. The next two
swap order: a reply to Qf6, and White's Ng1–f3 threatening the queen on h4.
Nf3 is the **14th forcing reply** to Qh4; its score (−49.84) did not lower
the previously observed worst (−569.04). Completing the forcing screen, not
a change to the worst score, let the queen defense beat Nh6 in fallback.
Neither move was verified. All 43 immediate replies to Qh4 leave the queen
alive; at least one of the 44 after Nh6 takes her. Both can cost one king HP;
the one-reply material floors are −3 and −9 respectively. The earlier timed
run at 158 *attempts* with 13/14 covered is not contradicted by the 158
*completed*-reply result: a deadline can interrupt tactical extensions.

Across the other nine fixtures, at the comparison driver's default budgets,
action, status, authoritative-resolution and quiescence counts matched for
each pair. That includes the queen rescue and the immediate rook win. Two
additional stop points deliberately cut immediately after a promoted reply:

* **Wraith, 61 replies:** Rb8 → Kd7; worst immediate king HP improved 3→4,
  material floor worsened −5→−7. Same choices at exactly 259 resolutions.
* **Slime, 37 replies:** cxd4 → Ke7; HP improved 5→6, material floor worsened
  −25→−28. At exactly 123 resolutions the extra reply did **not** finish;
  both played cxd4.

These are real tradeoffs, not independent evidence of broadly better moves or
increased throughput. No gameplay schedule was changed. Do not infer device
timing, frequency of these cutoffs in live play, or a win-rate effect.

### More important: an already-examined escape discarded at the cutoff

Before the completion fix, Quarterly endgame, index 100: at a cap of 184,
both schedules played Kd2, a known immediate loss. Two losing roots were
marked exact. The three moves that survived every immediate reply each
showed **37/37**, but their phase was still “screening.” At a cap of 185,
both instead played Kf1: **still 184 replies,
199 core resolutions**, now five exact roots. This also reproduced without
any reconstructed move history using the small portable
[fixture](../tests/fixtures/dupre_replay/quarterly_completion_boundary.json).
Run the fixture harness with `--mode=schedule --schedule=breadth` and
`--reply-budget=184` or `185`. The original recorded-settings replay picked
Kf1; this is a demonstrated budget boundary, not an allegation about that
played game.

**Fixed in normal Dupre.** Both simulation backends now record a reply in the
root's coverage cache only after execution and evaluation have succeeded.
The last such reply sets the exact minimum before yielding; the budget
doesn't need to allow another visit. Checking all forcing replies still
doesn't finish a root with quiet replies outstanding. A cutoff that skips
replies remains a bound, and a partially evaluated last reply is not cached.

After the completion fix and before the terminal-refutation cutoff, caps 184 and 185 both produced **Kf1, five
exact roots, 184 replies and 199 authoritative resolutions**. At cap 183,
the four finished roots are exact; Kf1 still has only 36/37 and is not
selectable as exact. The portable fixture and the negative cases run in
`tests/headless/dupre_characterization.tscn`.

Across the ten reviewed positions (ordinary breadth, previous fixed reply
caps, Necromancer at 157), reply counts, core resolutions and legal-generation
counts all matched the pre-fix runs. Eight selected actions matched. Besides
Quarterly, quiet development changed from Bb4 to Bc5 (all six roots now
exact, previously one). Cannon still fired at g5, now correctly reported as
verified under its reaction policy instead of fallback. The Necromancer
interruption control at 1,137 resolutions still returned unverified; its
unfinished forcing reply was not counted toward coverage. The defense
scheduling experiment remains offline. Next: profile settled replies and
their extensions.

## Settled-reply cost: avoid building a move list just to test for a pass

At the end of a simulated action, the rules core checks if the incoming side
must pass. The old check generated every legal action and discarded the list
after testing whether it was empty. Dupre then legitimately needed analysis
actions for scoring. We shortened the existence check rather than caching
mutable action lists or removing any of Dupre’s tactical extensions. An
empty result still exhausts **all** eligible moves, grants and abilities.
The generator for command legality, paths and full search lists is shared.

Detailed fixed-work trials, Intel Mac / Godot 4.5.2. Milliseconds rounded;
these are diagnostic runs, not the throughput samples. Resolution includes
the pass check; static scoring includes most analysis-action generation.

| Fixture (replies / extensions) | Before: resolve / static / classify, ms | Pass check, ms before → after | Action objects built for pass checks |
|---|---:|---:|---:|
| Necromancer invasion (157 / 964) | 4,319 / 3,758 / 2,017 | 1,215 → 245 | 43,497 → 1,056 |
| Minotaur Charge (103 / 496) | 1,880 / 2,615 / 65 | 898 → 192 | 34,188 → 612 |
| Quarterly endgame (184 / 10) | 112 / 191 / 14 | 32 → 27 | 1,671 → 197 |

The analysis-action generator itself took 2,190 / 1,558 / 132 ms respectively
in those baseline trials. The existence check is a real cost across kings,
not the only cost. In particular, Necromancer follow-up classification is
still expensive. Similar-looking summon placements repeatedly score and test
the same board geometry; this is a good *next* experiment, not part of this fix.

Three ordinary trials per arm, alternating execution order. At fixed work,
every traced reply, path, score and completion flag matched, as did all
candidate diagnostics and resolution counts. No search or quiescence cap was
tightened. Medians (seconds); fixed-time counts include a final attempted
reply if its extension was interrupted.

| Fixture | Fixed-work active time | Fixed-work wall time | Reply attempts in 5 s | Exact roots in 5 s |
|---|---:|---:|---:|---:|
| Necromancer | 10.471 → 9.337 | 11.331 → 10.444 | 71 → 86 | 0 → 0 |
| Minotaur | 4.535 → 3.662 | 5.427 → 5.181 | 101 → 99 | 0 → 0 |
| Quarterly | 0.407 → 0.436 | 0.805 → 0.828 | 184 → 184 | 5 → 5 |

The expensive fixed workloads got cheaper; **not every deadline bought more
coverage**. On Charge, both arms screened 7–8 of its nine forcing replies
(40 total replies), then retreated. Quarterly still finishes before the
deadline and chooses Kf1. None of these runs proves increased playing
strength. Timing varies on this machine: the worst headless five-second
Minotaur compute interval rose from 71 to 161 ms, while the corresponding
Necromancer maximum fell from 164 to 55 ms. No frame ceiling is guaranteed.
See the [comparison procedure](REPLAY_PERFORMANCE_TELEMETRY.md#cost-of-one-settled-reply).

**Rendered check:** same Intel Iris 6100, Vulkan Mobile, 2560×1600 sandbox,
three consecutive five-second thoughts per build on the standard Necromancer
frame-trace position (index 10, *not* the invasion benchmark at 13). Median
longest process-frame gap per decision: **52.3 → 42.0 ms**; worst observed:
**60.9 → 52.7 ms**. Across all three, gaps over 33.3 ms fell from 11 to 6;
gaps over 50 ms from 2 to 1. One patched cold decision had a longer worst
gap than its baseline counterpart. This is a small Mac smoke check, not an
Android measurement or a guarantee about individual animations.

## Necromancer: score and classify a projected Bone Pawn once

The old pure-core extension classifier scored the summon, then called a
forcing predicate which scored the same square again and projected another
pawn to check for a king block or threat. The new assessor builds one
temporary occupancy projection per candidate, sharing the change in king
attackers and the pawn's attacks between the two answers. Reply ordering
asks only the forcing question; Raise Dead still ignores immediate pawn
pressure and keeps its first-option tie-break. No projected data survives
the call. Rules, weights, candidate order, search limits and cooperative
checkpoints are unchanged.

Godot 4.5.2 on the same Intel Mac; saved invasion at action index 13.
Baseline includes the preceding forced-pass optimization. Reproduce with
the [paired harness](REPLAY_PERFORMANCE_TELEMETRY.md#cost-of-one-settled-reply)
using the working tree immediately before this change, and `--cases summon`.
One detailed fixed-work pair preserved all 157 reply paths, scores and
completion flags, all candidate diagnostics, 964 tactical extensions, 976
resolved policy reactions, and 1,139 core resolutions. Time in follow-up
classification fell from **1.580 s to 0.600 s** (~62%). Both arms still
chose Nh6 at that exact 157-reply boundary: this is a throughput change,
not the separate defense scheduling experiment.

In three ordinary fixed-work pairs, median active time fell **9.145 → 7.931 s**
and wall time **10.214 → 9.132 s**. One patched run was slower; these
measurements are not a thermal- or load-controlled device benchmark.

In five seconds the median went from **83 to 96 fully completed replies**
over three uncontended pairs (84/99, 81/89, 83/96, baseline/patched).
An additional pair returned 79/71; it overlapped rendered benchmark startup
on the patched side and was replaced for this comparison. Every timed trial
selected Qh4 as an explicitly unverified fallback; no additional root was
fully verified. The earlier 157-reply result is at a different stopping point.

On the separate rendered sandbox position (index 10), the two warm trials'
longest process-frame gaps were **52.5 and 41.5 ms before**, **31.2 and
59.4 ms after**. Cold starts were 71.5 and 75.3 ms, with contention on the
baseline run. These traces do not establish a smoothness improvement or a
frame-time ceiling. Android was not benchmarked.

## Stop after a witnessed immediate defeat

Only a completed authoritative opponent action which settles the battle in
that opponent's favor retires a reply branch. Draws, projections, tactical
extension scores, and unfinished simulations are not witnesses. Search
keeps its breadth ordering among remaining moves. Both simulation backends
retain the exact reply path. A reaction uses the modeled choice and RNG,
not a claim about every possible human secondary choice.

Compared against a snapshot immediately before the cutoff, with the same
recorded position, seed, settings and Godot 4.5.2. Deterministic reply caps
are ceilings, not a guarantee of equal CPU work:

| Saved decision | Reply cap | Result |
|---|---:|---|
| Quarterly, index 100 | 184 | Same verified Kf1. 184 → 113 examined replies (−39%); 199 → 121 core resolutions. Two losing moves retire after one reply each; the three surviving candidates are still exhaustive. |
| Necromancer, index 13 | 157 | Nh6 → Qh4. Sixteen slots moved from four losing roots to other candidates. Qh4 now finishes its 14 forcing replies by slot 142, not 158. All 43 legal immediate replies leave its queen alive; Nh6 allowed her capture. Both remain unverified fallbacks and both can cost one king HP. Core resolutions at this cap rose 1,139 → 1,158: the new replies were not cheaper. |
| Minotaur Charge, index 24 | 103 | No terminal refutation. Same Kf8 fallback, 103 replies and 612 resolutions. The reply paths, order, scores and completion flags matched. |

The remaining seven manifest cases also kept their selected move and reply
count. Across all ten, none of the selected moves permitted an immediate
opponent win in the separate full one-reply audit; all selected reply sets
settled. This does not establish a win-rate gain or solve Charge strategy.

One paired five-second headless trial per case: Quarterly finished in
0.81 → 0.47 s, while Necromancer and Minotaur still reached the deadline
and played the same moves as their pre-patch timed counterparts. Reply
attempts were 94 → 88 and 103 → 107 respectively. The benefit demonstrated
here is eliminating or redirecting work, not accelerating each simulation.
No new rendered or mobile frame-time claim.

Reproduce the capped comparisons with the fixture runner, `--mode=schedule
--schedule=breadth --reply-budget=N --trace=1`. The Queen-defense scheduling
experiment above is historical: the optional finish-first arm now differs
from breadth at slot **141** instead of 157. Production still uses breadth.

Regression checks: the main Dupre suite passed 177 checks, including
replaying both backends' witnesses, interruption, live-state preservation,
and the all-refuted fallback. Major-exchange, quiescence, analysis-cache
and recording-telemetry suites passed. Two suites were not green before
this patch and produced the same failures on both builds: model/core
comparison (20 assertions) and opening book (one RPG-continuation assertion).

## Minotaur: verify a defensive capture by ability

On the flagged Quarterly–Minotaur turn (action frame index 24), White's
queen on e2 attacks the three-HP Minotaur on e8. Charge captures her and
lands beside the white king. None of 40 immediate replies kills Minotaur.
The three replies that take an HP also trigger Rage, damaging White's king
and removing the f3 knight, f2 pawn and f1 bishop. Kf8 preserves all three
HP but leaves the queen on the board. At **one** Minotaur HP those same
three hits instead end the game before Rage. These are immediate outcomes,
not a claim of a forced win.

The old search shortlisted Charge but gave retreats the king-safety label
and treated Charge as an ordinary ability. Even after nine forcing replies,
the timeout selector favored retreat. Now a certain, immediate ability kill
of a direct checker can be nominated as a counterattack. An authoritative
child must confirm the checker's removal and the caster's projected landing
and HP before it earns extra work. At most one major-checker capture earns
extra slots, matched by replies spent on other candidates. A projected kill
or a partially completed forcing screen isn't new evidence of safety.

| Test | Before | After |
|---|---|---|
| Original, three five-second headless runs | Kf8, fallback (3/3); Charge covered 8/9 forcing replies | Charge e8–e2, verified (3/3); 40/40 replies; all 13 candidates prepared |
| Same frame, only Black king HP changed to one; three five-second runs | — | Kd7 (3/3), fallback; Charge refuted by its first examined reply |
| Original, clock removed, same 4,096-leaf cap | Charge, 539 replies / 2,977 core resolutions | Charge, 167 replies / 1,063 resolutions; one exact root and twelve pruned |

Five-second wall time stayed five seconds. Timed healthy searches attempted
93–97 replies instead of 105–108 in these runs: the point is **which move
was verified**, not faster simulations. At the fixed 103-reply boundary
core resolutions rose from 612 to 690. The other nine saved decisions at
their established caps retained the same selected move, status and core
resolution count. This narrow set isn't a win-rate or frame-pacing benchmark.

The paired automated regression uses the [portable position](../tests/fixtures/dupre_replay/minotaur_checking_queen.json)
without historical move memory, plus short-stop and stationary Spike Burst
controls. For the original recorded context, run
`python3 tools/review_dupre_matches.py --godot /path/to/Godot --out /tmp/new-charge-review --cases charge --modes recorded extended`.

## Cannon: compare a setup step with shooting now

In the flagged Necromancer–Cannon recording (zero-based action frame 34),
five of Black's six candidates were mortar shots; the sixth was Nh5.
Two anchors, g5 and g6, covered exactly the same bishop when launched.
The longer export has the same position/action prefix through frame 34:
White immediately played Bxf6 and the g5 blast eventually landed on empty squares.
This does not prove shooting at g5 had no positional value.

An independent one-reply audit uses authoritative actions and Dupre's existing
secondary-choice policy. Ke7 and Kf7 kept all five Cannon HP against all 60
replies each, with the same worst material balance as shooting (−10).
After **each** reply, a legal next-turn shot could reach the opposing king,
and one could reach its queen. Before White responds, the d2 blast area
contains both plus a pawn. Kd7 offers the same range but allows an immediate
king hit (4 HP floor across 61 replies). Range is an opportunity, **not**
a prediction of damage three rounds later.

Dupre now swaps at most one ordinary, repeated-target shot for a quiet,
adjacent king step that newly covers the enemy king plus a queen or rook.
It skips turns with mandatory candidates, tactical obligations or autonomous
entities, rejects visible direct and ability dangers, and leaves the policy
score, safety margin, timeout priority, work limits and verifier unchanged.
The candidate reason in the recording is `cannon_setup`.

| Replay | Before | After |
|---|---|---|
| Flagged turn, recorded unlimited clock / 4,096-leaf cap | g5; 6 roots, 363 replies, 1,569 core resolutions | f5; 6 roots, 363 replies, 1,571 resolutions. Ke7 scored 72.7, f5 68.7, g5 66.6. |
| Same turn, one five-second trial per version | g5, unverified fallback | Ke7, unverified fallback |
| Independent laptop Necromancer–Cannon game, frame 16, five seconds | e3 shot | e3 shot. Its original blast covered queen, knight and pawn; the queen escaped but the knight and pawn were still there at impact. |

The completed flag-frame search is conditional on policy-resolved reactions.
Its five-point tactical margin lets the higher-policy f5 beat Ke7; g5 no
longer clears the margin. Both runs finished all six roots. This is shortlist
diversity, not faster simulation, proof of optimal play, or a reason to
increase the value of every advance.

To reproduce the tactical facts, run `godot --headless --path . --script
res://tools/audit_cannon_positioning.gd -- res://saved_matches/MATCH.crpggame FRAME`.
Use `tests/headless/dupre_cannon_positioning.tscn` for the portable regression.

Validation: 20 Cannon positioning checks, 30 Cannon rules checks and 197
main Dupre checks passed. The older model/core Cannon comparison still fails
its numeric score equality assertion: 174.65 vs 171.45, same best move and
140 replies. This also reproduced with setup nomination disabled and with
the clock removed; that evaluator discrepancy remains open.

### Necromancer: proactive Bone Pawn summons

Retested all ten Black ready-ability decisions in the two Android Minotaur vs
Necromancer quick losses. Compared the pre-patch and patched brains on the
position preceding each decision, with the recorded RNG and king-safety
counter, a fresh brain without book/history, no wall-clock limit, and a cap
on **opponent replies** equal to the recording's evaluated reply count.
Quiescence was on and did not consume that test cap. This isolates the
policy; it is not a timing benchmark or a reconstruction of the book move
on the one turn recorded with zero evaluated replies.

| Across ten ready decisions | Before | After |
| --- | ---: | ---: |
| Shortlisted actions, summed | 146 | 108 |
| Authoritative core resolutions, including extensions | 8,877 | 7,911 |
| Decisions with a completed selected candidate | 4 | 5 |
| Proactive summons selected | 0 | 1 |
| Unsearched emergency summons selected | 1 | 0 |

The original recordings contained no active summons. In the first game's
decision 9 Black now summons on e3, supporting its bishop on f2 and
threatening the d2 pawn, instead of developing Ng8-f6. The summon finished
35/35 replies; its worst score was -73.26 versus the knight's -77.26.
Previously the five-point safety margin could discard this verified
advantage in favor of a higher quiet-move policy score. In the second game,
decisions 11 and 13 still prefer development: the best examined ordinary
alternative beats the proposed summon by more than that margin. One cast
per ten ready positions is not a target; these are two short games sharing
a matchup, not a win-rate estimate. The portable decision-9 position lives
in `tests/fixtures/dupre_replay/necro_active_foothold.json`.

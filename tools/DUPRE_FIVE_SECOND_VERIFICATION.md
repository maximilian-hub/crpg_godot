# Does Dupre verify a useful move within five seconds?

Godot 4.5.2, Intel MacBook Pro, production baseline `612d182`. Four targets
from two player games against Arakne; these are deliberately difficult cases,
not a random sample of games. All four *recordings* used seven seconds and
reported unverified fallbacks. A recording is a source of positions, not a
timing baseline: its build, CPU load, rendered frames and timing can differ.

### Compare schedules before changing the engine

Each cell below represents three five-second headless decisions. The numerator
is verified **selected moves**, not the number of plausible or forcing-screened
moves. Replies are median fully evaluated immediate replies, excluding
unfinished attempts and deeper tactical extensions. Both arms used the same
restored position, RNG, reconstructed Dupre history, shortlist limits, book-off
setting and cooperative yields. Only the completion schedule differed.

| Recorded frame | Breadth: verified / 3 | Incumbent: verified / 3 | Median replies, breadth → incumbent | Selected move |
|---|---:|---:|---:|---|
| Necromancer 20 | 3 | 3 | 297 → 297 | Bishop g7–h6 |
| Necromancer 42 | 0 | 0 | 67 → 71 | King g8–g7 |
| Slime 43 | 0 | 0 | 68 → 66 | Bishop b6–f2 |
| Slime 166 | 0 | 0 | 164 → 164 | King a6–b6 |
| Quarterly 100, control | 3 | 3 | 113 → 79 | King e1–f1 |
| Minotaur 24, control | 2 | 2 | 93 → 90 | Verified Charge e8–e2 twice; unverified Kd7 once in each arm |

On Necromancer 20, median time to first exact candidate fell **4.36 → 1.04 s**
without changing the final decision. Quarterly also finished earlier. On all
three unresolved targets, the schedule *did* reach its incumbent phase. In
the middle repeat, Necromancer 42 first covered 48 forcing replies over 10
roots, then reached 26/53 on the focus move. Slime 43 covered 43 forcing
replies over 7 roots and reached 31/52; Slime 166 covered 115 over 6 and
reached 66/85. These are genuinely missing quiet replies, not a missed
bookkeeping visit. Counting a partially analyzed action as exact would give
the wrong answer to this experiment.

Current breadth at the original seven-second setting finished 297, 102, 98
and 243 replies respectively; still only Necromancer 20 verified. At a fixed
32 replies Necromancer 20's schedules already visit different branches (119
vs 87 core resolutions). On the other three fixtures they had not switched
yet: 330, 337 and 160 resolutions respectively in both arms. Equal reply caps
are **not** equal computational work when schedules visit different branches.

### What counts as useful?

The action, including its path, matched between schedules in all 18 timed
pairs. The independent one-reply audit does not certify quiet strategic play:
it checks actual terminal outcomes, king HP, queens, rooks and material
under Dupre's deterministic secondary-choice policy and captured simulation RNG.
Minima can come from different replies. It does not explore all possible
human choices at a reaction prompt.

Slime 43 is especially instructive. The *recorded* queen move e5–h2 wasn't
refuted: it retained its queen and had a worst material balance of +2.
Today's bishop move also retained the queen and all seven king HP, but its
material floor was +1. Neither experimental schedule caused the change; don't
credit the bishop move as an improvement over the recording. At Necromancer
42 the fallback kept both king HP and the queen, but its balance floor of +1
was not the best available (+5). Slime 166 started far behind; –24 is the
best one-reply balance floor among the non-losing moves, not 24 points lost
by this move.

### One cost experiment, not a second rules engine

Detailed fixed-work profiles attributed 44–50% of static evaluation time on
the four breadth fixtures to analysis-action generation. The isolated
GDScript probe visits ordinary destinations without first wrapping each
one in a temporary path list and filtering a second list. It still produces
the same native action with its path, applies the Rhetorician guard and
preserves movement grants and Arakne's distinct multi-square paths. The
probe and reproduction instructions are in the
[benchmark guide](REPLAY_PERFORMANCE_TELEMETRY.md#can-dupre-verify-a-useful-move-in-five-seconds).

Both cost arms used incumbent scheduling. Each fixture had one detailed
32-reply pair, three ordinary 32-reply pairs, and three alternating five-second
pairs. All 16 fixed-work pairs matched on the selected action, candidate
diagnostics, legal actions, quiescence and resolution counts; all 128 traced
replies also matched in order, path, score and completion. Timing below is
the median of the three **untraced** trials. Active time is wall time minus
cooperative waits, not an OS CPU counter.

| Frame | Active ms for identical work, current → prototype | Median completed replies in 5 s | Verified / 3, current → prototype |
|---|---:|---:|---:|
| Necromancer 20 | 565 → 551 | 297 → 297 | 3 → 3 |
| Necromancer 42 | 2,237 → 2,091 | 67 → 70 | 0 → 0 |
| Slime 43 | 1,830 → 1,828 | 66 → 64 | 0 → 0 |
| Slime 166 | 702 → 643 | 155 → 165 | 0 → 0 |

Time variation is material: Slime 166 ranged from 79 to 179 completed replies
with the patch. Don't infer an across-the-board speedup or a latency bound.
One slower before-trial on Necromancer 20 finished one exact pawn push g6–g5,
not the bishop move; both have 49 legal immediate replies and the same king HP,
queen and net-material floors. No other target selection changed in the cost
pairs. No trial returned an invalid candidate.

### Safety, rendering, and decision

All roots and their legal immediate replies settled in the separate audit
of all six fixtures. No selected action gave the opponent a terminal win.
Neither of the two different Necromancer 20 choices exposed a queen or
rook. The Minotaur control illustrates a real trade: the verified Charge
has a material floor of +4 and an HP floor of 2; the unverified retreat has
a material floor of –5 but keeps all 3 HP. At 1 HP the same Charge is lethal
to Minotaur; that variant is a deterministic characterization test, not part
of the timing medians.

Rendered sandbox, separate Necromancer position, Intel Iris 6100/Vulkan,
regular 3 ms slice setting. Three consecutive thoughts, first run cold:

| Schedule | Worst frame gap in each run (ms) | Longest compute interval in each run (ms) |
|---|---|---|
| Breadth | 47.0, 34.9, 35.7 | 33.7, 30.7, 33.1 |
| Incumbent | 58.2, 35.9, 41.8 | 39.6, 32.6, 26.3 |

No smoothness gain or guaranteed frame ceiling; these are not Android numbers.
The rendered comparison tests the schedules, **not** the isolated core patch.
Both trace processes produced all three measurements and reported resource
cleanup warnings on exit.

Validation: Dupre characterization passed 264 checks, including Quarterly's
exact completion boundary and both HP versions of the Minotaur countercharge.
Core analysis cache characterization passed 36 checks. The Python replay
tests passed (5 run, 2 unrelated historical data-run checks skipped). The
six packed fixtures decoded identically to the measured inputs. The probe
patch applies cleanly to the baseline; no production script uses it.

**Decision: ship the benchmark, not a new search default or the core patch.**
The release threshold was at least two previously unresolved target positions
with verified selections in at least two of three five-second trials, without
a tactical regression. Both experiments converted **zero**. A few more replies
on a noisy timer or an earlier exact move on an already solved board does not
meet that threshold. Search depth, tactical safeguards and the sandbox budget
remain unchanged.

**Next:** use Necromancer 42 and Slime 43 to time one incumbent's *remaining*
quiet replies and count the tactical extensions each triggers. Compare those
costs with the breadth of mandatory forcing coverage. This distinguishes an
expensive verification tail from an expensive initial screen before choosing
another optimization. Retain Slime 166 as a high-branching control; don't
change scoring or increase depth based on these two games.

### Where the five seconds go

Follow-up on the same Intel Mac, Godot 4.5.2. Three independent pairs per
position: an ordinary five-second incumbent run and a separately instrumented
run allowed to finish the first exact move. No change to runtime behavior.
Times are medians. The screen-finished clock includes preparation; the active
columns count time inside reply evaluations, excluding cooperative waits.

| Frame; first exact move | Screen finished → first exact (wall s) | Initial screen: replies / extensions / active s | Remaining quiet replies: replies / extensions / active s | Quiet-reply active time in extensions |
|---|---:|---:|---:|---:|
| Necromancer 42; Bc8–e6 | 3.83 → 6.91 | 48 / 450 / 3.00 | 49 / 364 / 2.35 | 77% |
| Slime 43; Bb6–f2 | 3.45 → 6.49 | 43 / 403 / 2.36 | 44 / 396 / 2.24 | 93% |
| Slime 166; Ka6–b6 | 3.88 → 5.54 | 115 / 440 / 2.15 | 68 / 211 / 1.00 | 80% |

The forcing screen covered *all* candidates; its totals include the focus
move's 4, 8 and 17 forcing replies respectively. The quiet column is the
additional work for that move alone. None of the nine separate five-second
runs reached a verified answer. Matching the completed reply prefix to the
full trace, the median uncompleted quiet suffix was **29 replies / 236
extensions** on Necromancer 42, **23 / 201** on Slime 43 and **35 / 106** on
Slime 166. Their median full-reply costs were 1.54, 1.13 and 0.54 active
seconds respectively. This charges the whole interrupted reply. In one Slime
43 run and one Slime 166 run, even the forcing screen had not quite finished.

Slime 43's 396 follow-ups were **390 ordinary captures and six king hits**.
For example, after the bishop move, Arakne's quiet c4–b5 let Dupre examine
nine captures and a king hit. Every quiet reply triggered eight to ten
follow-ups: this isn't one outlier. Necromancer's 364 split into 242 captures,
72 consequential summons and 50 king hits; all 211 on Slime 166 were ordinary
captures. Quiet replies lowered the focus move's running worst score one,
zero and three times respectively. Those counts are hindsight, not a safe
rule for ignoring replies. The audit on the newly verified Necromancer bishop
move found no immediate defeat: all 53 replies retained both king HP, queen
and both rooks, with a net material floor of +2 versus +1 on the timed king
move. This is not evidence of greater match strength.

**Recommendation:** prototype a bound inside the tactical follow-up, offline.
Once an *exact* enemy reply has limited a root to (say) 40, another enemy
reply cannot lower that root's score if Dupre has already found a legal
follow-up worth at least 40. Today he keeps trying the remaining captures to
find that reply's exact maximum. Count how many follow-ups this could skip
at the existing action order; don't discard a whole reply because it looks
quiet. Keep bounds distinct from exact **reply** scores, preserve immediate
terminal and exchange witnesses, and don't allow a partial branch to become
a verified move without proof. Compare exact **root** scores, selected actions,
safety evidence and timeout behavior against the unpruned reference before
considering a live change. The measured costs justify that experiment; they
do not predict how many useful cutoffs it will find.

**Checks:** 367 reference reply paths, scores, completion flags and associated
candidate diagnostics matched at the same stopping point (97 + 87 + 183).
All nine paired trials passed coverage checks. Repeatable inputs, raw per-reply
timing and the comparison procedure are described in the
[benchmark guide](REPLAY_PERFORMANCE_TELEMETRY.md#profile-unfinished-verification).

### Can an exact sibling rule out unnecessary follow-ups?

Yes, for the current evaluator. From the mover's point of view, a root's score
is the **minimum** over opponent replies, and each settled reply's quiescence
score is the **maximum** of the static position ("stand pat") and its tactical
continuations. If an earlier, exact reply has capped *this same root* at 40,
finding a value of 40 or higher in a new reply suffices: that reply cannot
lower the minimum. Its own maximum is unknown. A threshold from a different
root, an unfinished evaluation, or an unexecuted reply isn't proof.

The isolated GDScript patch checks that inequality in existing move order.
It keeps exact scores and lower bounds distinct in the slot cache. The first
reply has no threshold; min updates come **only** from exact replies. Stand
pat qualifies because it is already part of this evaluator, not because the
game permits passing. A terminal enemy win and threatened-major exchange
witness still depend on the immediate authoritative result. The budget check
comes before accepting a new cutoff. There is no added depth, changed move
ordering, or shortcut in the model backend.

Reference checks use identical replay inputs and action order. At the first
exact boundary and one reply before it, the two builds must agree on selected
move, candidate statuses and worst scores. A second check disables root
alpha-beta for both arms and compares every retained root. Every bounded reply
is checked against the reference: previous exact root minimum ≤ lower bound
≤ exhaustive reply score. Skipped extensions are also reconciled per reply.
An interrupted first reply on Necromancer 42 credited zero covered replies.
At one HP Minotaur still rejected Charge with the original lethal White
knight reply c3–e2; at three HP both builds verified Charge at 100 replies.

| At first exact incumbent | Opponent replies covered | Bound-only replies | Tactical extensions before → after | Saved |
|---|---:|---:|---:|---:|
| Necromancer 42 | 97 | 77 | 814 → 315 | 61% |
| Slime 43 | 87 | 67 | 799 → 293 | 63% |
| Slime 166 | 183 | 146 | 651 → 333 | 49% |

Coverage is unchanged here. These are actual authoritative simulations
omitted, not positions declared quiet by a heuristic. Only 3, 0 and 16
cutoffs respectively happened at stand pat: most needed an actual subsequent
tactical action to reach the bound. A tactical score is still not proof
against a deeper response, a different RNG state, or a different human choice
at an interactive reaction.

The experimental build passed the separate major-exchange characterization
(23 checks). The main Dupre characterization on the prototype had **two
failures**, both in the same budget-boundary assertion expecting 121
resolutions. Replaying the original Quarterly checkout fixture at caps 113
and 114 showed 113 covered replies at both caps and no extra work: 121/121
resolutions in the reference versus 118/118 in the prototype. Kf1, three
exact roots and two witnessed defeats were unchanged. Do not suppress the
test: in a production integration keep the invariant about *no extra work*
and explicitly account for the three proven omissions.

Across the **full** retained shortlists (10, 7 and 6 roots), 1,392 opponent
replies were resolved in the same order and the 23 exact root scores and
selected moves matched. The extension counts were 4,257 → 1,561, 2,933 →
1,201 and 1,686 → 678: **5,436 of 8,876 omitted**. There were 1,248 bounded
replies. Every bound passed the independent exhaustive-score and path checks;
there were no invalid roots. This is fewer simulations, not a claim that
each simulation runs faster. On Slime 166 both full searches chose Ra4–c4,
*not* the first verified incumbent Ka6–b6. Verifying a move is not the same
as proving it is the best move in the shortlist.

Five-second headless trials on the same Intel Mac and Godot 4.5.2. Each cell
is **verified selections out of three**, with median covered replies in
parentheses. Counts include proven bound-only slots in the experimental arm.
These untraced trials are independent of the fixed-coverage comparisons.

| Frame | Current breadth | With cutoff | Current incumbent | Incumbent with cutoff |
|---|---:|---:|---:|---:|
| Necromancer 42 | 0/3 (30) | 0/3 (39) | 0/3 (30) | 1/3 (58) |
| Slime 43 | 0/3 (67) | 0/3 (159) | 0/3 (64) | 2/3 (184) |
| Slime 166 | 0/3 (65) | 0/3 (156) | 0/3 (89) | 1/3 (168) |

All 36 timed selections passed the independent immediate-reply audit: no
unsettled reply or terminal enemy win. More coverage did not invariably
improve a fallback. On Necromancer 42, the reference sometimes chose Bh6–g7
(net material floor +2); the cutoff often reached Kg8–g7 (+1) before it
could verify Bc8–e6 (+2). All three retained both king HP, the queen and
both rooks. On Slime 166 one reference fallback allowed a rook loss; the
prototype's timed choices kept the rook. These are one-reply floors, not
win-rate measurements. Timings varied substantially on the laptop, so
compare paired builds from this run, not absolute throughput across sessions.

**Decision at the end of the isolated experiment:** keep the patch offline. The arithmetic and fixed-work savings
justify a production-quality implementation behind a disabled development
flag, **not** a new default. The release threshold (two target positions
verified in at least two of three runs) was reached on only one position
even with incumbent scheduling. Next, separate covered slots from exact
reply values in production diagnostics; retain the terminal, exchange and
interrupted-reply tests, update the measured-work assertion, and replay a
wider mix of kings and deadlines including a rendered/mobile check. Test the
cutoff independently from choosing when to focus on one move. There is no
claim of smoother rendering, better win rate or a safe depth increase.
The [reproduction guide](REPLAY_PERFORMANCE_TELEMETRY.md#test-a-quiescence-cutoff-without-changing-the-game)
now describes the same-build comparison that supersedes the two-project prototype.

### Default-off integration and desktop validation

`DupreAiBrain.quiescence_bounds_enabled` now gates the pure-core cutoff.
Normal sandbox brains still use breadth-first completion and do not enable it.
The model backend is unchanged. Neither an exact score from a different root,
an unfinished reply, nor a terminal loss can supply a shortcut. Immediate
reaction and exchange evidence is retained before a proof is recorded.
Game recordings and candidate diagnostics distinguish **covered replies**
from **exact reply scores**; an unfinished reply is neither. Root verification
still requires all required replies or a valid terminal result.

The three full-shortlist comparisons reproduced the prototype's result in
the integrated build: 1,392 covered replies, 23 unchanged root values and
the same three final moves, skipping 5,436 of 8,876 extensions. The flag-off
arm also matched the archived pre-integration legal lists, ordered traces,
candidate diagnostics (apart from the new counters) and selected actions.
The Quarterly regression now explicitly checks 112, 113 and 114 reply caps
with the switch off and on: the last reply still counts, and the 114th is
never needed (121 resolutions off, 118 on). The one-HP Minotaur Charge still
has the same exact losing reply; an interrupted Necromancer reply earns no
coverage in either arm.

Four additional recorded positions, 60 settled replies per arm, same seed,
reply order and completion setting. Numbers below count actual tactical
follow-ups resolved. Every skipped reply suffix passed an independent bound
check against the same-build full reply evaluator. Actions (including paths),
root status, safety evidence and selected move matched at fixed coverage.

| Dupre / recorded frame | Follow-ups: off → on | Wall seconds: off → on | Five-second live breadth: covered off → on |
|---|---:|---:|---:|
| Wraith 14 | 181 → 97 | 2.72 → 2.01 | 118 → 363 |
| Rhetorician 20 | 233 → 43 | 2.37 → 1.34 | 133 → 434 |
| Cannon 34 | 216 → 31 | 2.15 → 1.11 | 153 → 363 |
| Leviathan 25 | 99 → 22 | 1.52 → 1.11 | 290 → 432 |

Fixed-work total: **536 of 729** follow-ups omitted across the same 240 replies.
The wall times are single headless traces, not medians. In one timed trial
per arm per position, five-second verified selections went from **0/4 to
3/4** (Wraith still fell back). At 0.5 seconds both arms went **0/4**.
All 16 timed choices passed independent one-reply audits for legality,
settlement and immediate loss. This isn't a strength rating: for example,
the verified Rhetorician choice had a worst immediate material balance of
+3 versus +4 for the reference fallback; each retained its king HP and queen.

On the original three hard positions the integrated five-second breadth
repeat still verified **0/3 in both arms**, despite covering more replies in
each with the flag on. With the separate incumbent schedule only Slime 166
verified in this repeat. All 12 timed choices passed the same immediate
audit. These single repeats illustrate variability, not a rollout threshold.

**Rendered desktop:** three five-second turns per arm, same Mac sandbox
window, breadth schedule and 3 ms policy slice. In Cannon the median reply
attempts went **42 → 121**. The individual flag-on runs used 114, 125 and 112
bounded replies. All six turns still selected an unverified fallback. The
median of the three worst frame intervals went **26.06 → 39.50 ms**; the
single longest compute slice was **24.02 → 30.42 ms**. In the original
Necromancer frame-trace position none of the six runs used a bound (median
attempts 20 → 19), so its frame differences cannot demonstrate a cutoff
benefit. Rendering was tested on macOS only; Android was deliberately deferred.

**Recommendation:** keep the switch default-off. The fixed-work proof and
saved simulations are repeatable, but neither a better move nor a smoother
frame follows automatically. Next, profile the rendered Cannon intervals and
the hard positions that still never finish a root. Compare changes to reply
work and scheduling separately; don't increase depth on this evidence.

### Why frames run long and breadth doesn't finish

Same Intel Mac, Godot 4.5.2. Investigation only: default breadth schedule,
five-second clock, live cutoff still **off**. No Android run. The two
questions need different measurements: frame intervals in a rendered
window, and fixed-order coverage on three recorded hard turns.

**Verification:** Three untraced five-second trials per flag setting and
position (18 total), alternating arm order. All selected unverified
fallbacks. A separate instrumented traversal, without clock or leaf cap,
stopped immediately on the first exact root. Both arms visited identical
reply paths and found the same first exact score and move on every position.
Timed coverage reconciled to that traversal per root and evidence type.

| Recorded position | Roots | Median replies covered in 5 s, off → on | First exact at reply #, both | Additional replies at median, flag on: all / on that move |
|---|---:|---:|---:|---:|
| Necromancer 42 | 10 | 57 → 161 | 481 | 320 / 32 |
| Slime 43 | 7 | 67 → 150 | 337 | 187 / 27 |
| Slime 166 | 6 | 153 → 220 | 454 | 234 / 39 |

All nine flag-on trials completed the forcing screen (48, 43, 115 replies
respectively); eight of nine flag-off trials did. With the flag on, median
screen/preparation time was 2.14, 1.88 and 2.43 seconds. Median completion
time was 2.61, 2.84 and 2.49 seconds. These are wall times including
cooperative waits. Most of the remaining replies in each traversal went to
*other* candidates. This is the cost of rotation, not evidence that those
replies were useless. Profiling the remaining flag-on reply work attributed
46%, 70% and 67% of active wall time respectively to static evaluation,
including the evaluations of simulated tactical continuations. Timings
charge an interrupted reply in full; they are not an exact ETA.

No five-second trial consumed even 850 of its 4,096 leaf units (attempted
replies plus tactical nodes). **The clock was the immediate constraint.**
One secondary limit matters for future experiments: with the cutoff off,
the uncapped Necromancer traversal used 4,339 units to reach its first exact
move. Raising only the time budget wouldn't reproduce that traversal.

Finishing first isn't a quality metric. All three first exact moves differed
from the last milestone's completed-shortlist choices. For instance, Slime
43 first completed a pawn push (c7–c5). Its worst immediate material balance
was even, versus +1 for the bishop move the full shortlist preferred. Neither
allowed immediate king loss. Don't change policy to prefer the nearly
finished root just because it is nearly finished.

**Frame pacing:** Two separate nine-trial rendered cycles on the same Cannon
vs Necromancer board. Each cycle rotated three idle, three flag-off and three
flag-on turns in one macOS window with the existing 3 ms policy slice.
The second cycle split opponent reply ordering into generation,
classification (including priority/descriptor construction), and sorting.

| Second cycle: median of 3 trials | Idle | Cutoff off | Cutoff on |
|---|---:|---:|---:|
| 95th percentile in-turn frame interval | 17.24 ms | 19.19 ms | 21.08 ms |
| 99th percentile in-turn frame interval | 18.10 ms | 22.40 ms | 32.91 ms |
| Opponent reply attempts | — | 39 | 98 |

In all six active second-cycle trials, the longest uninterrupted
classification segment was **14.38–41.52 ms**, compared with **4.56–10.81 ms**
for generation and **0.50–1.03 ms** for sorting (ranges of per-trial maxima).
In the first cycle, even without those subphase markers, reply ordering
spanned 18.09–24.60 ms in every active trial. It's not the only offender:
final candidate selection alone overlapped 33.60 ms of one 39.71 ms frame.
Conversely, only 5.09 ms of a 50.41 ms frame overlapped traced AI, and
an idle control had a 42.49 ms frame. Unattributed time could include the
renderer, other main-thread activity, OS scheduling or display waits. These
small noisy samples don't isolate a GPU cause or prove the cutoff hurts
rendering. They do identify work we can address in either arm.

**Next experiment:** first split reply classification into bounded batches
between complete descriptors in the Dupre search path. Keep the synchronous
backend for other callers; share the descriptor construction and stable final
sort. Never publish a partly prepared root as ready. Require identical
ordered descriptors, scores, witnesses and fixed-work decisions; compare
both frame tails and five-second coverage, since yielding buys smoother
frames at the cost of some search time. Both kings have ready actives in
the fixture; separately measure the cost of classifying Necromancer summons
before attempting any caching. No special-case scoring change is justified.

Then, independently, test spending a measured share of the post-screen
budget finishing one promising move, using the existing incumbent arm as a
control. Compare the selected moves against the full shortlist and
one-reply tactical audits, not just how many are verified. Keep the default
cutoff, depth, mandatory replies and fallback safety unchanged until then.

### Batching opponent replies and testing a partial focus window

The pure-core Dupre search now checks its existing cooperative clock after
generation and between batches of four complete descriptors, including
before final sorting. Batches are main-thread work, not four moves per frame.
Only a complete, sorted list is published. If preparation times out, it
earns no forcing coverage, verification or no-reply score. Synchronous
callers and the batched search share the descriptor builder and tie-breaking
sort. Game rules, king policy, depth and ordinary breadth scheduling are
unchanged. A zero batch size selects the synchronous benchmark arm.

**Rendering:** same Mac window and Cannon position; three idle, three
synchronous and three batched trials, rotated, five seconds each, quiescence
cutoff off throughout. Values below are medians of the three trials.

| Metric | Synchronous | Batched |
|---|---:|---:|
| Longest classification segment | 15.98 ms | 5.18 ms |
| Longest uninterrupted AI slice, any phase | 22.00 ms | 19.91 ms |
| 95th / 99th percentile in-turn frame | 19.16 / 23.09 ms | 18.49 / 20.57 ms |
| Opponent reply attempts | 40 | 32 |

This reduces a measured hitch; it does **not** make individual descriptors
faster or guarantee a 3 ms frame. Generation, sorting, single descriptors
and other phases are still atomic. The 20% loss of reply attempts on this
position is a real cost of yielding to rendering, not a search speedup.

**Classification cost:** a separate headless pass over all 73 nonterminal
Cannon roots yielded 4,412 opponent replies. Bone Pawn summons were
2,120 descriptors (48% of the list) and took 578 ms (79% of the 730 ms
descriptor-build time); other replies took 152 ms. This includes class,
priority and descriptor construction, not the execution of 2,120 summons.
Every sorted list matched the synchronous reference. No caching or changes
to the definition of a forcing ability were made.

Fixed-work validation matched all 826 ordered reply attempts in 12 paired
comparisons (six positions, cutoff off/on), including candidate diagnostics,
scores, witnesses, selected moves and simulation counts. The three exhaustive
shortlists also matched the pre-batching reference's 23 root scores and final
moves. Headless checks: Dupre 298, core-cache/ordering 42, major exchange 23.

**Post-screen scheduling is a separate experiment.** All three timed arms
used four-descriptor batches **and the experimental quiescence cutoff** to
give each schedule the same evaluator. The new development arm gives the
same incumbent up to half the remaining wall time, checked between replies,
then resumes breadth. If it finishes early, breadth resumes immediately.
Default gameplay uses neither a focus window nor the cutoff.

| Five-second arm, 3 trials on each of 3 hard positions | Verified | Chose the exhaustive shortlist's move |
|---|---:|---:|
| Breadth | 0/9 | 3/9 |
| Half remaining time on incumbent | 7/9 | 4/9 |
| Full incumbent until verified or timeout | 9/9 | 6/9 |

All 27 choices passed the independent immediate-response audit. On Necromancer
42 full focus chose Bc8–e6 three times (material floor +2); breadth chose
Kg8–g7 (+1). On Slime 43 all nine decisions chose Bb6–f2 regardless of
verification. On Slime 166 all nine played Ka6–b6, not the reference Ra4–c4.
The king move actually retained a rook in its immediate audit, unlike the
full-shortlist choice: exhaustive agreement is a comparison, not a strength
rating. These three recorded turns are not nine independent positions.
Timings are soft; a characterization run overlapped part of the Necromancer
series, so the verification rates should not be read as precise thresholds.

**Decision:** use batched preparation for its measured frame benefit; leave
scheduling, depth and the quiescence cutoff at their existing live defaults.
The next target was the cost of classifying Necromancer summons: check which
pre-placement facts (e.g. the defending king and its original attackers)
can safely be computed once for that immutable child. Recheck every forcing
flag and path before judging speed. If testing a different schedule for
release, compare full focus on more independent positions and with the live
cutoff setting; this run doesn't justify shipping the half window.

### Bone Pawn opponent replies

During reply preparation, Dupre now computes the summoning king, its original
direct-attacker count and the opposing kings/major pieces once per read-only
child. When that count is zero no placement can reduce it. Otherwise Dupre
still evaluates **all** enemy attack geometry against the proposed blocker;
he does not assume projected geometry is the same as the original legal
attacks (notably for Archer). The pawn's threat is tested on its own square.
Scored active extensions and Raise Dead placement use their existing path.
Facts are discarded at the end of the list or on cancellation.

Cannon vs Necromancer, frame 34, desktop Godot 4.5.2. The isolated pass
compared every legal child (73) and every sorted descriptor (4,412), including
its path, priority, index and forcing class. Median of three serial headless
trials per arm; these are descriptor-build times, **not** simulated moves:

| Fixed work | Original | Reuse |
|---|---:|---:|
| 2,120 Bone Pawn descriptors | 639 ms | 127 ms |
| All 4,412 descriptors | 796 ms | 285 ms |
| Search to 60 reply attempts, wall time | 2.43 s | 2.28 s |
| Same search, active time (wall minus cooperative waits) | 1.79 s | 1.71 s |

The all-child pass deliberately does more work than a normal shortlisted
decision. Equal-work search matched ordered attempts, scores, status,
witnesses, selected move and simulation counts. This is cheaper preparation,
not a change to tactical policy or an increase in depth.

At the normal five-second deadline, headless coverage was **159/162/163**
replies without reuse and **167/158/160** with reuse. All six choices were
legal, passed the immediate-response audit, and were explicitly unverified.
The targeted speedup did not reliably buy extra replies before timeout.
The non-summoning Minotaur/Quarterly control matched on all 1,967 descriptors
and the 60-attempt search. Both five-second control runs chose a verified
move (89 vs 88 covered replies); no speedup is expected in this matchup.

In the rendered Mac sandbox (Intel Iris 6100, same position, fixed seed,
three trials per arm rotated with idle), median measured active classification
time fell **196 → 111 ms**, and median reply attempts rose **25 → 29**.
Frame p95 was **24.12 → 23.36 ms**, p99 **32.51 → 33.87 ms**; the median
longest AI slice was **27.38 → 30.96 ms**. Several longest slices were in
final selection or tactical evaluation, not summon classification. No
general frame-smoothing or playing-strength gain is established. No mobile
measurements. Keep this local work reduction; before tuning depth or enabling
a new schedule, measure verification and decision quality on more positions.

### Does finishing one move improve play with the live evaluator?

Desktop-only paired experiment: breadth-first vs the existing full incumbent
schedule, at five seconds on seven positions from **seven distinct recordings**.
Five issue/benchmark positions plus two midpoint decisions from other games
(Arakne 68 and Quarterly 50), chosen before running either schedule. Alternate
which arm goes first across positions and repeats. Book off, same captured RNG,
same reconstructed history, same reply limits within each pair. Summon reuse
and four-descriptor batches on; experimental quiescence cutoff **off**.
No change to production policy, depth, scheduler or game rules.

Focus starts **after** the round-robin forcing screen. It tries the ready
candidate with the highest original policy score (ties: fewer outstanding
replies), then returns to breadth. A fallback where this never ran says
nothing about the quality of that priority.

Two separate checks, neither a playing-strength oracle:

* An untimed reference finishes the retained shortlist with root pruning off.
  Use all reference roots, not the capped player-facing diagnostics: the
  Rhetorician case alone has 14. “Agreement” includes the actual path and
  Dupre's usual policy tie-break within his tactical margin; it isn't the
  same as maximizing a raw score.
* Replay all legal roots against immediate responses and replay selected
  moves separately. Compare actual terminal losses and both kings' HP, own
  queen/rook counts and net material; retain a concrete worst-material reply
  when one reduces the balance. These are per-component worst cases under
  captured RNG and the existing reaction policy, not necessarily one board.
  Delayed mortar damage, positional play and longer-term strength cannot
  be adjudicated from these facts alone.

| Position | Verified / 3, breadth → focus | Match full choice / 3 | Median covered replies | Focus started / 3 |
|---|---:|---:|---:|---:|
| Wraith 14 | 0 → 0 | 3 → 2 | 43 → 31 | 0 |
| Rhetorician 20 | 0 → 0 | 0 → 0 | 63 → 75 | 2 |
| Cannon 34 | 0 → 1 | 0 → 0 | 67 → 67 | 3 |
| Necromancer 42 | 0 → 0 | 0 → 0 | 21 → 23 | 0 |
| Minotaur 24 | 0 → 0 | 0 → 0 | 31 → 29 | 0 |
| Arakne 68 | 0 → 0 | 0 → 0 | 21 → 25 | 0 |
| Quarterly 50 | 0 → 0 | 3 → 2 | 13 → 10 | 0 |

**Interpretation:** same move in 17/21 pairs. Of the four disagreements,
three happened without focus running. Wraith's anomalously slow run used
the whole budget ranking/selecting, prepared zero roots and retreated the
king; the opponent could then take a rook on a8. Most Wraith runs instead
chose Qd8–c7, also the full shortlist's choice. On Quarterly the weaker
fallback left one rook instead of two; on Arakne the better bishop fallback
had an immediate material floor of +5 rather than +3. None of these three
differences is evidence for changing the completion schedule.

The only additional verification was Cannon's Arc Mortar on g5, conditional
on the existing reaction policy. Breadth played Ke8–e7 instead. Both kept
five king HP, a queen and two rooks, at worst net material −10. Even after
both roots were fully evaluated, the step scored 72.7 and that mortar 66.6.
Dupre's full choice was a *different* mortar on f5 (68.7, within the five-
point tactical margin of the step). Finishing the g5 move didn't establish
that it was better. In Minotaur all six retreats preserved an extra king HP
but had a −5 material floor; the full reference's Charge had a +4 floor.
Neither timed arm got as far as post-screen focus in that position.

The Cannon disagreement is reproducible, but only with enough replies:
at 46 attempts both schedules advance; at 81 breadth still advances and
focus verifies g5. These are the two timed runs' attempt counts (45/80
completed before the deadline), not equal CPU costs. Across the panel the
uncapped references settled 81 shortlisted moves with 4,073 covered replies;
the independent immediate audit examined 324 legal roots and 16,969 replies,
all settled. None of the 42 timed choices allowed an immediate terminal loss.
These are three repeats of seven non-random positions, not 42 independent
games. Actual headless throughput varied substantially even on the same Mac;
do not project these verification rates onto rendered or mobile games.

**Decision:** keep live breadth. Focus ran in only 5 of its 21 trials and
produced one extra verified move but no demonstrated better move. Profile
the time **before** the two schedules diverge. On these runs median ranking
plus candidate-selection wall time (including cooperative waits) was 2.59 s
on Wraith and 3.28 s on Quarterly; on Necromancer it was only 0.56 s.
Separate setup costs from costly forcing replies before choosing the next
optimization. Recheck the Wraith rook and Minotaur Charge as tactical
outcomes, not just benchmark counters. [Run the experiment](REPLAY_PERFORMANCE_TELEMETRY.md#does-finishing-one-candidate-produce-a-better-move).

### Where the first forcing reply spends its time

Four saved turns, Intel Mac, Godot 4.5.2 headless, live breadth/normal
quiescence, five seconds, book off. Measure from `ChessCpuPlayer.think()`,
including legal generation, not from the first simulation. A forcing
classification alone doesn't count: the reply and its required extensions
must finish. Active elapsed = wall minus actual cooperative suspend/resume
intervals; OS contention within an active interval is not subtracted.
This is not rendered FPS or Android data.

**What the same 24 opponent replies cost.** One detailed pass per position
without a clock deadline, separately checked against the ordinary reply-cap
probe: all 96 reply identities (including paths), scores, selected moves,
legal lists and candidate diagnostics matched. These fixed-work costs are
not estimates of how many seconds an optimization would save in the game.

| Turn | Ranking / selection / preparation, active ms | King-threat scans in selection | Tactical follow-ups | Active ms evaluating follow-up boards |
|---|---:|---:|---:|---:|
| Quarterly 50 | 1,373 / 3,668 / 361 | 36 calls, 2,998 ms | 147 | 1,534 |
| Necromancer 42 | 334 / 32 / 172 | none | 205 | 2,030 |
| Wraith 14 | 1,485 / 1,171 / 344 | 35 calls, 1,120 ms | 81 | 1,120 |
| Minotaur 24 | 479 / 1,337 / 221 | 38 calls, 1,277 ms | 131 | 928 |

Quarterly is a projected king-safety problem. For each candidate under
attack, `comprehensive_king_threat_count_after` calls the CPU player's
`_king_threat_count`. The loop passes the same projected occupancy to
`_piece_attacks_square` for each eligible enemy. Each call duplicates the
occupancy into a fresh `ChessAttackPosition` and lazily converts the army to
core pieces; the next enemy gets none of that reuse. The existing tactical
map's direct-attacker count is **not** a drop-in substitute: the comprehensive
scan also accounts for ready abilities and king-specific exceptions.

Necromancer is a follow-up evaluation problem on this turn: 205 extensions
over 24 replies; about 2.03 s in extension static evaluation vs 0.87 s
resolving extensions. The core's timed analysis-action generation took 1.04 s
across the whole 24-reply run (nested cost, not extra wall time). This
doesn't justify skipping captures, changing summon policy or adding depth.

**Five-second decisions.** Three serial traced runs and three plain runs per
position, ordered in pairs. First-reply wall, active and wait columns are
separate medians among hits; they need not add exactly. Coverage is completed
opponent replies, not attempts or deeper continuations.

| Turn | First forcing reply reached | Wall / active / wait (ms) | Median replies traced / plain |
|---|---:|---:|---:|
| Quarterly 50 | 2/3 | 3,115 / 2,917 / 197 | 18 / 12 |
| Necromancer 42 | 3/3 | 792 / 637 / 164 | 26 / 33 |
| Wraith 14 | 3/3 | 2,186 / 2,008 / 177 | 58 / 48 |
| Minotaur 24 | 3/3 | 1,811 / 1,637 / 164 | 43 / 43 |

Quarterly's miss really had **zero prepared roots**, not a zero-ms reply.
Ranking and selection together used 6.88 s of active elapsed time before
the soft deadline was honored, including 5.12 s in selection. All three
plain runs did reach replies. This outlier and the variation between paired
trials are reasons not to infer a frame rate or a precise live speedup.

**Gameplay checks.** In all three traced Wraith turns, the fourth reply
evaluated was the opponent taking the a8 rook after Ke8–d7 (2.30–2.45 s).
All six traced/plain choices were Qd8–c7 and retained both rooks in the
one-reply audit. In all three Minotaur traces the *first* reply belonged to
Charge; its audited worst-material witness was also seen (2.18–3.11 s).
Nevertheless all six decisions retreated. Charge permits one less king HP
but guarantees at least +4 immediate net material vs −5 after retreat, under
the recorded state and reaction policy. Seeing that reply is not the same as
proving a root safe. The timing does **not** establish that Charge should
always win the HP/material trade.

**Isolated cause check, not a live optimization.** Prebuild the legal
action projections; call the existing king-threat loop over each one in
original / reuse / reuse / original order. The offline CPU subclass changes
only how long the `ChessAttackPosition` lives: it shares it between enemies
in one synchronous scan, then drops it. All **161** per-action threat counts
agree, with unchanged piece checks (including those on multi-square board
occupants). This is parity on these inputs, not proof for every king.

| All legal projections | Wrappers original → reuse | Time original → reuse (ms; median of 2) |
|---|---:|---:|
| Quarterly | 858 → 36 | 683 → 38 |
| Wraith | 796 → 50 | 694 → 49 |
| Minotaur | 596 → 40 | 481 → 35 |
| Necromancer | 519 → 35 | 367 → 31 |

Necromancer did **not** perform this per-candidate threat scan in the
observed selection: the last row is a microbenchmark control, not a reason
to expect faster Necromancer decisions. Timings in isolation are not
directly comparable to the detailed 24-reply pass.

**Next patch:** use one attack view per synchronous Dupre king-threat scan;
don't share across projections or turns or change Ryck. Test footprint
origins (the converted piece's coordinate is mutable), synthetic blockers,
stuns, granted movement, Rhetorician adjacency, Minotaur and Arakne abilities
before rollout. Repeat the fixed-work evidence and five-second **whole-turn**
comparison; keep only if more timely tactical evidence reaches the game.
Profile Necromancer follow-up static evaluation separately afterward.
[Reproduction](REPLAY_PERFORMANCE_TELEMETRY.md#time-to-the-first-useful-opponent-reply).

### Shipping a scan-local attack view

Dupre now constructs an attack view lazily, on the first eligible enemy in
each synchronous king-danger query. The original loop still determines
which occupied squares, direct attacks, king immunities and abilities to
check. A converted piece can appear in several footprint squares: after
each direct-attack call the previous core coordinate is restored. The
view stays local to the stack (no yield, cross-projection cache or invalidation
scheme). Ryck and LeMay still take the reference path. A development-only
`reuse_king_threat_view` switch permits same-build A/B and rollback.

The dedicated 50-check scene covers special attacks, suppression/ammo,
grants, stuns, synthetic blockers, both footprint orders, lazy allocation,
brain isolation, live board and RNG. One 24-attempt pair per saved position
also matched every candidate, ordered reply, score, immediate witness,
quiescence count, selection and legal path, plus core resolutions and
generation counts. For these runs the same-work whole-turn wall times
were Quarterly **9.04 → 5.79 s**, Wraith **6.34 → 2.38 s**, Minotaur
**3.77 → 3.11 s** and Necromancer **5.15 → 5.39 s**. These are single
pairs with the deadline disabled, not live latency guarantees. The mixed-
king correctness scene ran briefly during fixed-work testing; no other
Godot test ran during the timed search pairs.

Across all 161 legal projections of the four recorded positions, the
production path constructed **161** attack views instead of **2,769**.
It performed the same 2,769 enemy-piece checks and returned the same threat
count for every projection. These are temporary attack views, not full
authoritative model constructions.

The previous milestone's archived 24-reply references also matched all four
new fixed-work pairs. The threat view was the only change between timed
arms: five-second budget, four-descriptor batches, breadth scheduler, same
seed and history, opening book and experimental quiescence bound off.

| Position | First completed forcing reply, seconds | Active candidate selection, ms | Completed replies in five seconds |
|---|---:|---:|---:|
| Quarterly 50 | 3.84 → 2.05 | 2,145 → 400 | 9 → 17 |
| Wraith 14 | 4.09 → 1.25 | 1,649 → 113 | 17 → 50 |
| Minotaur 24 | 2.51 → 0.97 | 1,471 → 103 | 28 → 38 |
| Necromancer 42 (control) | 1.24 → 1.02 | 29 → 12 | 22 → 24 |

Medians of three alternating traced trials per arm. Every trial reached
a first forcing reply. The optimized Wraith saw the *specific* a8 rook capture
in a median **1.58 vs 4.30 s**, yet in one trial it still retreated at timeout.
At 70 covered replies both the queen defense and the retreat had finished
their forcing screens; neither was a verified root. The retreat had nonzero
recorded loss but the same fallback risk bucket as the queen defense.
Replaying this fallback at fixed coverage is a useful **separate** policy
test. In Minotaur the audited material-floor reply after Charge arrived at
**2.54 vs 3.51 s**. This experiment didn't change how Dupre values that trade.

One additional five-second pair per position, **without** timing callbacks:
completed replies were Quarterly 18 → 24, Wraith 54 → 44, Minotaur 21 → 29,
Necromancer 22 → 21. Both arms chose the same (unverified) move in each
pair. Headless throughput fluctuates; the earlier evidence and the
equal-work parity are stronger reasons to keep this than any single
deadline count. Necromancer remains primarily a leaf-evaluation problem.

All 32 five-second selections were explicitly unverified. An independent
one-reply audit of the ten distinct moves chosen found no immediate game
loss or unsettled response. It did find real differences in pieces lost,
notably Wraith's rook; absence of immediate defeat is not proof of a good move.

**Rendered desktop check.** Nine alternating five-second runs of the
Quarterly 50 board (three idle, three reference, three reuse; fresh brain,
not a history replay). Median per-run 95th-percentile frame interval was
**17.34 ms idle, 30.81 ms reference, 22.47 ms reuse**. Reference → reuse
also changed median p99 **38.83 → 33.23 ms**, the median longest uninterrupted
AI slice **43.14 → 23.69 ms**, and completed replies **10 → 14**. The worst
individual reuse slice was **28.79 ms**. This is an improvement on the tested
Mac, not a guarantee of a 16.7 ms frame or a measurement on mobile.

### Using a witnessed rook loss when the clock runs out

Wraith frame 14 reproduces at **70 completed replies** with time and leaf
caps disabled. The original fallback picked **Kd7** (policy 126.8) over
**Qxc7** (3.6). Both were classified as clear king defenses with full
forcing coverage. The knight on c7 actually took the a8 rook after Kd7.
The resulting evaluated loss of 8.04 score units wasn't enough to cross
the general “severe” threshold of 30. These are blended scores, not pawns:
we didn't lower that threshold or rank partial minimax scores against one another.

The new fallback prefers Qxc7 on the **same 70 replies**, with identical
reply paths, scores and per-root search status. The independent one-reply
audit settled all **59** replies to Kd7 and **52** to Qxc7. Both alternatives
held four king HP; Qxc7 kept the queen and both rooks, with worst material
balance 0 instead of −7. The fallback is still unverified in gameplay.
Three untraced five-second desktop trials also chose Qxc7. This is one
position, not a claim about win rate or throughput.

Guardrails: ordinary retreat versus ordinary checker capture, same single
checker, admitted king defenses, a settled unfavorable capture of an actual
rook or queen costing at least three net material, and no worse direct king
exposure. The alternative must have a complete forcing screen with actual
reply scores, no bounded replies or observed evaluation loss, and must keep
the original king HP and majors in every examined outcome. Terminal wins,
reactions, incomplete or invalid branches aren't interpreted as proof of a
free rook. No extra simulations, generation, or search slots.

At **24** replies the specific rook capture is already visible but the
alternative's screen is unfinished: no new preference. The four 24-reply
controls (Wraith, Minotaur, Quarterly and Necromancer) retained all 96
traced reply paths, scores, exact statuses and original selections.
The forced model backend also witnessed the capture at 70 but had only
screened 6/17 forcing replies to Qxc7; by 250 replies it had screened
17/17 and chose Qxc7. Equal reply caps need not give the two backends
equal forcing coverage. Neither selection was promoted to exact.
Reproduce from the game root with
`GODOT=/path/to/Godot python3 -m unittest discover -s tools -p test_dupre_checker_fallback.py`.

### Necromancer 42: what does scoring a follow-up actually cost?

Profiled 24 fixed reply attempts at the existing depth. There were 205 final
follow-up boards (six terminal). The initial full-list profile built **21,380
action objects** just to compute mobility and the existing lethal-action
bonus. Exclusive times: mobility 1,005 ms, direct threats/hanging pieces
768 ms, lethal scan 107 ms, material 72 ms, king features 20 ms and endgame
7 ms. These are **extension evaluation only**, not all core operations or
time spent choosing a move. All costs are elapsed time on this Mac.

Tested one change: let the authoritative action enumerator pass its accepted
movement paths and ability targets to a score-only visitor. Count every
path (including distinct Skitters and grants); test the same lethal predicate
on the legal target. Do not approximate mobility with geometric attacks.
Nothing is cached across positions. The compact option is considered only
at final quiescence leaves; playable actions and everything the search
actually follows still have their full identity. Reduced evaluation and
terminal handling retain their original behavior.

Same-build, profile-on Necromancer pair: 21,380 counted in both arms, but
**zero** executable action objects for that leaf mobility query in the compact
arm. Mobility + lethal fell **865 → 560 ms**, summed leaf stages **1,577 →
1,275 ms**. The changing component split matters: compact lethality is tested
inside mobility enumeration. Three alternating **untraced** fixed-work pairs:
whole-turn wall median **4.83 → 3.86 s**, active elapsed **4.59 → 3.56 s**;
the compact arm was slower in one pair. The compact and full paths agreed
on all 96 ordered replies, full root statuses, scores, decisions and
simulation counts in Necromancer, Wraith, Minotaur and Slime.

| Five-second headless trial | Replies, full → compact | Immediate audit of selections |
|---|---|---|
| Necromancer 42, three pairs | 28/31/30 → 27/29/30 | Same HP/majors; one full-list choice had a lower material floor |
| Wraith 14 | 80 → 75 | Both protected a8 with Qxc7 |
| Minotaur 24 | 48 → 61 | Same HP/material floor; this didn't settle the Charge trade |
| Slime 43 | 41 → 46 | Same HP/majors but compact's worst material balance was one pawn lower |

No selected move had an unsettled or immediately losing reply in the
offline audits. More coverage does not imply a better move; these trials
did not establish more verified choices in the five-second target turn.

**Rendered check, after the headless trials:** same saved Necromancer board,
fresh brain and fixed seed (not the private move history). Nine rotated
five-second runs on the Mac, three each idle/full/compact. Median p95 frame
interval was **18.39 / 24.14 / 23.47 ms** and p99 **20.48 / 27.94 / 26.86
ms**. Full → compact completed replies **17 → 18**, but median longest
uninterrupted AI slice **29.11 → 35.75 ms**; the worst individual slice
was **36.39 → 67.09 ms**. Of that 67.09 ms, 66.3 ms overlapped initial
move ranking, before any score-only leaf work. This does not establish
worse average frame pacing or implicate the visitor in that spike. It does not clear
the no-regression gate for tail latency. No mobile measurement.

**Decision: development-only; leave gameplay on the full evaluator.**
Keep the switch, leaf profiler and repeatable replay/edge-case tests.
No increase in depth or change to king strategy. **Parked follow-up:** the
decision-quality baseline in the [roadmap](../PURE_DATA_AUTHORITATIVE_CORE_INTENT.txt)
comes first. If it implicates the cost of direct threats to kings and hanging majors, measure
boolean (“any attacker/defender?”) versus full attacker-list queries;
preserve the authoritative attack predicate including special-king rules.
Keep the same fixed-work, deadline, one-reply audit and rendered tests
before recommending a live change.

Validation: 106 core-analysis checks (including per-color mobility/lethality,
terminal/pending states, grants, Skitter, Archer and footprint contact), 51
Classic core, 50 quiescence and 298 Dupre checks passed. Python: 20 passed,
two historical-data checks skipped. Wraith's rook defense and Minotaur's
Charge/retreat independent one-reply audit floors remained unchanged.

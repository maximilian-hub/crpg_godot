# Dupré and the seven-second turn

**Engineering and playing-strength audit · 20 December 2026 · game revision `88458b9`**

For subsequent work see [the living roadmap](AI_ROADMAP.md) and [results](docs/ai/decisions.md). Later fixes cover the offline grader, live retained-turn search, Archer Draw policy, combined work budget, five-point cutoff, [Fool's King](docs/ai/decisions.md#compulsory-replies-in-fools-king) and [secondary choices and public randomness](docs/ai/decisions.md#choice-ownership-and-fairness). The frozen measurements and original labels are preserved below.

## Recommendation

**Keep the rules engine, opening book, tactical knowledge and replay lab. Replace the way Dupré spends search time.** Develop the existing offline depth ladder into the strength engine behind a configurable opponent. Keep current Dupré playable as the control until a challenger beats it at the same time limit. I would leave Ryck and LeMay alone.

The most telling example is a move that finishes early. With over two seconds left, Dupré plays **Bxe4**. It has examined all 367 replies across its six candidates. The quiet bishop retreat **Ba6** is legal, but never made the list. Even when the offline search admits everything, three ordinary plies still favor Bxe4. At four, the loss becomes visible. That one board exposes two independent limits on strength. Making the live loop infinitely fast fixes neither.

The next large investment I would authorize is a **measured prototype of a compact, compiled search and rules loop**, alongside a much cheaper, turn-aware search in the existing core as its specification. I would fund a small feasibility test before committing to a port. I would spend no money on mass self-play yet. A solo RPG can get meaningful strength, recognizable opponents and a good range of difficulties from a shared classical engine.

**Two new findings change the priority.** A four-piece Archer position exposed a missed forced win even after every shortlisted move finished. Separately, changing the order of the existing work made one difficult comparison 4.80× faster. Both results point toward the actor-aware depth ladder as the next foundation.

[Measurements](#what-i-measured-on-this-build) · [Order experiment](#new-experiment--when-earlier-pruning-really-matters) · [Bugs](#correctness-findings-to-address-first) · [Roadmap](#where-i-agree-with-the-roadmap-and-what-i-would-change) · [Performance options](#where-the-big-multipliers-could-come-from) · [Campaign](#one-engine-many-opponents) · [Next steps](#the-next-three-decisions)

### What seven seconds buys today

In conventional games Dupré is a policy player with selective two-ply verification and a possible extra tactical action of its own. “Two-ply” roughly describes the horizon. It overstates the breadth and understates the cost.

1. The CPU gets authoritative legal actions. A compatible family from the 48-family book can answer without search. Otherwise Dupré ranks acceptable moves, including Ryck's score, projected danger, exchanges, ability strategy, endgame and repetition information. Some legal abilities already drop out here.
2. Six ordinary places plus tactical obligations and capped categories form the shortlist. Dupré settles roots and classifies replies, then cycles across candidates. Forcing replies go first. The normal forcing pass has no incumbent bound. The later pass computes a cutoff threshold from already completed candidates once per round.
3. Each settled reply can trigger full static analysis for both armies and **another** round of that analysis for every qualifying tactical follow-up. The extension takes a maximum over the static position and one set of tactical follow-ups. It stops before the opponent can recapture again. The live score values a pawn at 10, a queen at 90 and one royal HP at 50, alongside many other terms. Policy points are a different scale.
4. With at least one exact candidate, policy can select within five evaluation points of the best completed score. With none, categorical risk, evidence, purpose and policy drive the fallback. A verified choice establishes something about that candidate under the configured horizon, response policy and random stream. It need not have beaten every other candidate. Removing both caps never starts depth three.

This design has a defensible origin. A one-reply screen across several defenses can prevent a costly gift on timeout. The price is that the first score useful for pruning often arrives when the work is almost done. The game needs a good answer ready at several different deadlines. Ryck remains useful as a fast, no-reply policy baseline. LeMay demonstrates conventional two-ply minimax through the heavier board facade, with limited king support. Neither addresses this bottleneck.

[Turn orchestration](scripts/ai/chess_cpu_player.gd) · [Live search, especially lines 100–308, 610–676 and 1315–1403](scripts/ai/dupre_ai_brain.gd) · [Static score and choice resolution](scripts/ai/dupre_classic_core_backend.gd) · [Offline search](tools/dupre_depth_ladder.gd)

## What I measured on this build

Godot 4.5.2 headless on the Intel Mac, book off. I reran the six [frozen diagnostics](tools/dupre_planning_exam.json) with two fixed-limit runs, three seven-second runs and one uncapped run each. The move in each timed row was identical on all three attempts. Time below is the brain timer including cooperative waits. Counts are medians across timed runs. Replies are summed over prepared roots. A terminal win can stop preparation.

| Position | Prepared / legal | Timed choice | Covered / available | Extra tactical actions | Median seconds | Uncapped choice and seconds |
|---|---:|---|---:|---:|---:|---|
| Cannon 158 | 6 / 14 | Bxe4, verified | 367 / 367 | 509 | 4.66 | Bxe4, 4.42 |
| Cannon 34 | 6 / 73 | Ke7, fallback | 239 / 363 | 818 | 7.00 | Mortar f5, 10.06 |
| Wraith 42 | 12 / 69 | Qxg4, fallback | 130 / 689 | 783 | 7.01 | Qe5, 31.00 |
| Quarterly 100 | 5 / 5 | Kf1, verified | 113 / 184 | 3 | 0.55 | Kf1, 0.47 |
| Cannon 44 | 1 / 37 | Rxe1, wins | 0 / 0 | 0 | 0.18 | Rxe1, 0.14 |
| Original pawn race | 1 / 11 | cxb7, wins | 0 / 0 | 0 | 0.02 | cxb7, 0.02 |

**The clock is real, and the nominal reply count hides most of the work.** In the middle Wraith run, 12 roots, 131 reply attempts and 783 extensions account for 926 primary resolutions. About 85% were extensions. Removing the clock and work cap yielded 4,394 resolutions. The first completed root arrived at 30.24 of 31.00 seconds. On Cannon 34 it arrived at 9.85 of 10.06 seconds. On Cannon 158 it arrived at 4.36 of 4.42. The three boards together recorded **zero root alpha-beta prunes in nine timed trials**. An immediate terminal refutation is a separate mechanism.

On uncapped Wraith, 10.78 seconds were cooperative waits. Even erasing every wait leaves roughly 20.22 seconds at unchanged compute cost. Moving to a worker has real value for responsiveness and available compute. It cannot by itself make this traversal fit. Conversely, waiting is more important under rendering. The [original window runs](tools/DUPRE_PLANNING_EXAM.md) covered 40–42 replies versus 122–131 headless in that study. Those were different harnesses and session histories. Dividing those counts is not a worker benchmark. The [later pacing check](tools/DUPRE_SHARED_DEFAULTS.md) also crossed the project's investigation threshold.

### Which moves deserved more thought?

* **Cannon 158** gives the best demonstration of a horizon. After Bxe4, Qb8 leaves every one of 58 replies vulnerable to a kill. After Ba6, Qb8, **Bc8** is the sole immediate hold among 55. The deeper grader still finds a loss. The accomplishment is resistance and forcing one more accurate decision. The selective challenger expected Qxa6 and adapted to Qb8 later. It did not forecast that whole defense. [Original proof](tools/DUPRE_FORESIGHT_EXAM.md) · [Follow-up scoring](tools/DUPRE_TERMINAL_DISTANCE.md)
* **Cannon 34** illustrates why intent needs a counterfactual. Ke7 opens a mortar lane. After Ke7, Bxf6, mortar d2, the queen can leave the blast with Qd3. The relevant question is what the evacuation costs or enables. A diagram showing the queen in range gives no answer. [Planning exam](tools/DUPRE_PLANNING_EXAM.md)
* **Wraith 42** is poor ground truth for a blunder label. In the studied line a bishop can hit twice while staying on its square. A Wraith can combine with the next hit to kill. Of 61 generated opposing actions at one critical point, ten avert the near-term kill. These counts are not probabilities. Promotion and an available recapture also distort the depth-four endpoint. Keep both the attack and the rescue as diagnostics. The player considered the attack reasonable. Training a queen-preservation rule here would teach the wrong lesson. [Trade analysis](tools/DUPRE_QUEEN_TRADE.md) · [Failed compensation experiment](tools/DUPRE_COMPENSATION_ONLINE.md)

### Eight other mixed-king positions

I used eight existing [replay fixtures](tests/fixtures/dupre_replay), each with its board RNG, a fresh brain, seed 90210, no prior move history, book off and Black to play. One run per arm per board, alternating order. The offline arm is the existing full-width iterative alpha-beta search with the cheap score, tactical ordering, distance scoring, sibling hints, no extra leaf search and a ceiling of four plies. It runs synchronously. Live Dupré yields to the engine. These are useful operating points with different scheduling and evaluation costs. The comparison cannot establish relative speed or strength.

| Fixture | Live move and status | Live replies | Completed depth | Offline line, in decision order |
|---|---|---:|---:|---|
| Leviathan bishop defense | h6–g5 fallback | 207 / 712 | 4 | h6–g5, h3–g5, h7–h8, c4–a6 |
| Leviathan first wave | wave d–e verified | 304 / 304 | 3 | wave a–b, summon a5, a8–a7 |
| Minotaur checking queen | Charge e2 verified | 130 / 636 | 3 | Charge e2, d4–c5, e2–e1 |
| Minotaur last defense | Charge b8 verified | 77 / 790 | 3 | Charge b8, f7–g8, b8–b7 |
| Necromancer foothold | summon e3 fallback | 141 / 204 | 2 | f2–g1, h1–g1 |
| Nimzo recovery | b4–c5 fallback | 128 / 291 | 3 | b4–c5, Volley, c5–g1 |
| Quarterly Philidor | a7–a2 fallback | 141 / 269 | 3 | a7–a2, a1–a2, a8–a2 |
| Rhetorician queen hit | g1–h2 fallback | 194 / 478 | 3 | g1–h1, h3–c8, h1–f1 |

The two searches agreed on five first moves. The offline search completed at least three plies on seven boards. It gives a particularly readable line on Quarterly. A pawn with rook movement captures on a2, the white rook takes it and Black's rook takes back. That merits a test against declining the exchange. Both programs already picked the same first action. The live search recorded zero root prunes here too. In the checking-queen example only the Charge was exact. This is why “verified” and “finished comparing alternatives” need different counters.

I replayed the 11 distinct chosen roots through 471 immediate responses under the supplied streams and choice policy. No response won immediately for White, and all settled. Both programs chose b4–c5 in the Nimzo position where a particular Volley could drop Black's material balance from level to −4 before an answer. That result is conditional on one stream. These are diagnostics, all with Black to play, selected for interesting decisions. Five live fallbacks in eight trials is not an estimate for the campaign.

### New experiment — when earlier pruning really matters

I tested one change to the live style of search, entirely outside the game. **Keep the shortlist, preparation, native replies, cooperative yields, evaluator, extensions and final policy preference. Visit roots in descending raw policy order.** Finish the first candidate, then challenge each subsequent candidate with its strongest-looking replies first. If a reply already scores strictly below the best finished minimum minus five, stop that candidate. Further replies can only lower its minimum. Strict inequality preserves eligibility at the exact edge of the style band. The live completion pass currently cuts on equality while the final selector includes equality. Add a boundary test.

First I captured every reply with root pruning off and replayed its score and extension cost in different orders. Then I actually timed the [isolated order probe](tools/dupre_audit_order.gd) against normal breadth with both caps removed, alternating which ran first. These three boards have conventional minimizing reply nodes. The proof does **not** transfer to retained turns. The driver checks completed scores against the full trace, that every pruned root is outside the final band, counts against the trace predictions, and identical uncapped decisions including paths.

| Board | Replies + extensions, breadth → policy first | First exact, seconds | Finish, seconds | Ratio | Same choice |
|---|---:|---:|---:|---:|---|
| Cannon 158 | 367 + 509 → 242 + 353 | 5.08 → 1.30 | 5.15 → 3.21 | 1.60× | Bxe4 |
| Cannon 34 | 363 + 1,202 → 301 + 997 | 10.62 → 2.04 | 10.83 → 8.78 | 1.23× | Mortar f5 |
| Wraith 42 | 665 + 3,717 → 124 + 682 | 33.72 → 3.82 | 34.75 → 7.23 | **4.80×** | Qe5 |

These are separate runs from the baseline above. Both finished 3/3 uncapped. The geometric mean time ratio is **2.12× for finishing this specific comparison**. One pair per board, no confidence interval, no claim about speed to a good plan. On Wraith, Qe5 established a strong minimum early. Qxg4 was also within five, so both needed all their replies. Eight of the other ten moves fell to one reply each, the other two to three apiece. Even granting perfect hindsight ordering of roots and replies in the trace would still cost 120 replies and 663 extensions. On Cannon 34 four of six moves were inside the band. Reducing the number of expensive comparisons matters more than perfect ordering there.

**The deadline test is the reason to keep this experimental.** In three extra seven-second Wraith runs, policy-first finished the whole comparison in 6.11–6.12 seconds and chose Qe5 each time. Ordinary seven-second play had picked Qxg4 by fallback. Both protect the queen. The 7.23-second uncapped measurement shows how close this is to the edge. On Cannon 34 the one timed probe played a third move, Mortar g5. It completed four roots, pruned one and barely started Ke7. Ke7 would raise the best score from 70.8 to 72.7 and exclude g5 at 66.6. None of the three choices allowed a kill in the 60 immediate responses tested per move. On Cannon 158 all the speed in this experiment just obtains the losing Bxe4 earlier.

This differs from [finishing one candidate after screening](tools/DUPRE_FIVE_SECOND_VERIFICATION.md). It permits early cutoffs across the entire search, including forcing moves. It can also leave alternatives effectively untouched at a deadline. **Take the bound propagation into iterative deepening. Do not ship this scheduler.** The first completed shallow comparison should provide the fallback while the next depth tries to refute alternatives. Keep the [previous timeout trap](tools/DUPRE_PRESSURE_HANDOFF.md) as a required safety check for any rollout.

## Correctness findings to address first

### 1. A real two-decision win disappears when the same player acts again

This is a synthetic, legal rules fixture, deliberately small. White to play with Ka1, Rb2 and Pe6. Black has only a one-HP Archer on e4, two arrows, cooldown four, Draw already locked on e6. The arrows below denote decisions by **White**.

```text
Rb4  →  Black automatically shoots e6  →  Rxe4 wins
Re2  →  Black automatically shoots e6  →  Rxe4 wins
Rb8  →  Black automatically shoots e6  →  no immediate kill
```

Live Dupré chose **Rb8**, marked verified, in **1.59 seconds**. Both winning roots were shortlisted. All eight candidates finished, 126 follow-up actions covered, no quiescence extensions. Rb4 scored 45.13 and Re2 scored 45.23. The offline open-window two-ply test using the detailed static evaluator found exactly those two winning roots at +1,000,000 and replayed Rb4, Rxe4. The terminal result makes this independent of subtle differences between the two static scoring contexts.

The [core](scripts/core/pure/classic_chess_core.gd) can switch turns twice at lines 1494–1499 when an Archer fires. It can also pass a stuck side or automate a Socratic turn. [Production](scripts/ai/dupre_ai_brain.gd) enumerates the actual next actor's actions at lines 474–554, then minimizes their values at lines 610–676 regardless of who acts. It effectively expects White to sabotage its own setup. The [ladder](tools/dupre_depth_ladder.gd) correctly tests the actor at each node. A second control with a stunned lone Classic king got the right move by policy while scoring a forced win as 51.2.

**Fix and test first.** Use the settled actor to choose max or min. A retained-turn node also needs the correct bounds, cutoff direction, evidence, fallback and telemetry. Replacing one `min` is insufficient. Test the same board with Draw absent, target moved out of range and shot suppressed. Check the entire optimal set, both colors, interrupted work, and the actual follow-up. The [review helper](tools/dupre_replay_probe.gd) at line 85 also labeled both winning roots as losses. Its own reply facts list White as the winner after Rxe4. Grade against the original opponent's identity.

### 2. Archer Draw receives incompatible policy signals

In a separate two-king control, White Archer e4 versus one-HP Classic e6, targeting e6 earned **10,000 policy points**. The outer brain correctly labeled it a king attack instead of an immediate win and eventually chose Kd3. [Move policy](scripts/ai/dupre_move_policy.gd) lines 71–75 call the [shared CPU shortcut](scripts/ai/chess_cpu_player.gd) at line 286, bypassing Dupré's Archer exception at line 1204. The tactical extension classifier understands the delay. Share the same distinction between a threatened hit, damage now and a settled win at every call site. Test under a short clock. The final choice in this control avoided the scoring error.

### 3. The combined work cap leaks

The 48-unit runs recorded **56** attempts plus extensions on Cannon 158 (27 + 29), **54** on Cannon 34 (15 + 39), and **60** on Wraith (22 + 38). Both runs reproduced on each. [LeMay's inherited check](scripts/ai/lemay_ai_brain.gd) at 465 only counts replies. Dupré's outer loops use that check. The combined check at 1537–1547 is used inside extensions, and the reply gets charged after evaluation. Further roots can still start. This explains the accounting discrepancy. It does not explain the normal seven-second misses, which are far below 4,096.

Use one budget object. Reserve a unit before the operation, distinguish attempted from completed, count expensive choice and hazard work separately, and report clock, cap and cancellation independently. Never compare different schedulers as equal work on the configured cap alone. Preserve the historical results under their original semantics.

### 4. Fool's King bypasses the normal evidence contract

The [Fool route](scripts/ai/dupre_ai_brain.gd) at 1979–2040 correctly recognizes a different objective. [Fool rules](scripts/core/pure/fool_core_rules.gd) require jumps when available and count a whole route as one decision. Three captures can win in mixed play. Mirror games have different termination.

But the branch evaluates all roots before testing the budget, seeds the reply minimum with the pre-reply score, skips unsuccessful replies, and can promote a partly examined move after timeout. Even with ample time it can undervalue a move where every compulsory response improves the mover's position. A small checker control logged four reply attempts, zero covered replies, status `none` and `unverified=false`. That is a reporting gap. The timeout risk follows from code inspection. Use a common actor-aware search and deadline contract with objective-specific terminal and positional features. Until then, report Fool results separately. The ladder's cheap chess score cannot properly value checker progress, crowns or the capture goal.

### Other risks worth a regression fixture

* **The cheap ladder can miss the defining property of a king.** Its score at lines 49–65 of [the ladder](tools/dupre_depth_ladder.gd) tests attack at the anchor coordinate only, so three of Leviathan's occupied cells get no direct exposure test. It walks on-board pieces and omits Slime cargo. Test a hit on a non-anchor cell and an allied queen safely carried off-board. The detailed backend already has useful machinery for both.
* **The leaf score can cancel simultaneous kill threats.** The pure evaluator at lines 247–257 adds and subtracts 500 based on actions for both colors. The actor who can actually finish first matters. A geometric threat is also weaker evidence than a settled combination of damage and a scheduled effect.
* **Actions can be counted twice.** Ordinary and granted destinations are appended in [core enumeration](scripts/core/pure/classic_chess_core.gd) at 243–276. The [trade study](tools/DUPRE_QUEEN_TRADE.md) recorded ten escapes with nine distinct descriptors. Measure duplicate work, including mobility bias. Deduplicate privately only after proving equal outcomes, including state and RNG. Never merge different Skitter or checker paths. Do not alter the live random selection distribution.
* **Exchange analysis is an approximation.** [The analyzer](scripts/ai/dupre_exchange_analyzer.gd) walks a fixed attacker pool. It misses newly opened rays and can continue through an exchange a player should decline. Test an X-ray recapture and a poisoned recapture. Use dynamic occupancy and backward best-stop scoring for ordinary exchanges. Fall back to the core on bounce, retaliation, cargo, grants and delayed effects.
* **Evidence labels need a scope.** [The backend](scripts/ai/dupre_classic_core_backend.gd) chooses queen promotion and policy responses for grants, raising and Slime decisions. Only some choices populate reaction colors. A reported verification is conditional even when that counter is zero. Track choices, random draws and side changes on the selected line.

## Where I agree with the roadmap, and what I would change

[The roadmap and decision register at audit time](docs/ai/2026-12-14-roadmap.txt) are unusually useful. The live reference's “planned” challenger already exists as an offline experiment. The roster description in the roadmap predates Fool. The [North Star](AI_DESIGN_NORTH_STAR.txt) remains the right product brief.

| Milestone | Assessment | Decision |
|---|---|---|
| M1 and M2 | Strong diagnostics and one shared policy across layouts. Fixed-limit runs reproduce. Work accounting and sustained frame tails remain open. | Keep the baseline. Add actor, deadline, conditional-choice and equal-score tests. |
| M3 | A viable engine skeleton. Depth-first, iterative, full legal primary actions, correct actor, explicit bounds, replayable lines, cancellation and a small exhaustive oracle. | Build here. Do not start a fourth unrelated AI stack. |
| M4 | The original exam did not demonstrate the required two plans. A correct promotion and an immediate win do not establish foresight. | Keep the blind gate. Add more problems with declining defenses, and separate finding a plan from naming the exact reply. |
| M5 | Strong negative results on shallow score reuse, root predictions and isolated micro-optimizations. The two recurring boards are a narrow basis for architecture. | Broaden the workload. Measure costs across the whole transition and the number of transitions needed. |
| M6 | Distance scoring fixes the forced-loss tie. Reviewing material compensation before tuning is sound. | Do that review for sacrifices. Independently fix the actor error and tackle search economics now. |
| M7 | No evidence yet of a general strength gain or a mobile pacing pass. | Preserve the two prospective games. Add paired matches and human difficulty testing. |

**The main change I would make is to the unit of progress.** Keep recording a principal variation before the challenge. Also ask for a small tree of answers to materially different defenses. When several replies score almost equally, the one printed first may be arbitrary. Count a sound defense, an anticipated reply, adaptation to a surprise and proof of a win as separate achievements. A lost position where every line loses is useful for testing resistance, a poor single benchmark for learning to win.

### How much faster does it actually need to be?

The GBA comparison is a useful ambition. I would draw no conclusion about Chessmaster's internals or ratings from it. Even a Classic army here plays under different rules. A king can survive an attack, the attacker can stay put, and some attacks are worth accepting. The current simulator also pays for far more than orthodox piece movement.

For scale, the [ideal alpha-beta leaf count](https://chessprogramming.org/Alpha-Beta) in a uniform tree with perfect ordering is `b^ceil(d/2) + b^floor(d/2) − 1`. These are illustrative leaf counts for a single iteration, excluding internal transitions, tactical extensions, and earlier iterations. Real trees vary in width and can terminate early.

| Actions per decision | Depth 2 | Depth 3 | Depth 4 | Depth 5 | Ideal depth-5 leaves per second at 7 s |
|---:|---:|---:|---:|---:|---:|
| 40 | 79 | 1,639 | 3,199 | 65,599 | 9,371 |
| 60 | 119 | 3,659 | 7,199 | 219,599 | 31,371 |

The project's [matched-depth profile](tools/DUPRE_TRANSITION_COST.md) measured 1.14–1.64 ms per primary transition including search, roughly 610–880 transitions/s. Even one transition per leaf would leave a substantial gap. **Reliable three-ply planning and selective fourth actions are plausible now. Routine broad five-ply middlegames need a different cost structure and selectivity.** This also explains why ten times more work need not buy two more completed plies.

### My proposed engine

1. **Get a safe answer early.** Retain the book, with one family per match, deviation guards and tactical overrides. On leaving theory, enumerate every distinct legal primary action, settle it, catch wins, and order the rest. Use the current policy as a preference and ordering aid. Defer expensive projections until they can influence a choice. An unusual quiet block should be late, never invisible. Preserve a cheap emergency fallback and witnessed losses. If the first iteration is incomplete, say so.
2. **Finish shallow comparisons before deeper ones.** Start from M3 with terminal distance. Search the most promising line first, then try to refute alternatives cheaply. Keep the last complete iteration and a separate set of concrete tactical vetoes. On a worse-than-expected move, re-search if necessary. Never return an optimistic bound as a style alternative. Keep root perspective and use the actual next actor for every comparison, including consecutive decisions. At a choice prompt, ownership belongs to the choosing player. Branch tactically distinct promotions, forced placements, grants and releases where they can swing a line. Label any policy approximation.
3. **Make evaluation cheap enough to call thousands of times.** Start with signed material, HP, phase-blended square tables, pawn progress, actual turn, royal escape space and credible damage before the next decision. Add a small number of features for imminent effects, usable grants, ammo, cooldown tempo, cargo and objective progress. Prefer available attacks and blocked rays over generating two armies' full legal action lists at every leaf. A hundred summon destinations are not a hundred independent threats. Use phase interpolation as in [PeSTO](https://chessprogramming.org/PeSTO%27s_Evaluation_Function), with variant-specific values. Keep the rich evaluator for comparison and slow review. Test features in pairs where the benefit disappears. Do not retune every HP from one queen offer.
4. **Spend extra depth on instability for either actor.** The [selective terminal leaf](tools/DUPRE_TERMINAL_LEAF.md) already found Ba6 in 3/3 with 2,310 transitions versus 9,948 for ordinary four. It also changed the Wraith decision. Try a bounded sequence of actual lethal actions, forced defenses including quiet blocks, recaptures, promotions and effects due before another free decision. For delayed damage, ask who can escape, block or counterkill before impact. Permit stand pat only when a harmless alternative is credible. Mandatory jumps, compulsory release, forced losses and imminent unavoidable effects break that assumption. Bound extensions by both steps and work. Count them separately. [Quiescence](https://chessprogramming.org/Quiescence_Search) · [Exchange evaluation](https://chessprogramming.org/Static_Exchange_Evaluation)
5. **Order inside the tree.** Try a legal prior line, a proved sibling refutation, plausible kills, sound exchanges and forcing abilities, then promising quiet moves, with poor exchanges late. Track which moves actually caused cutoffs by actor, piece or ability, destination and context. Decay this history. Generate or classify later stages only if needed. Preserve path identity and stable ties. [Stockfish's staged move picker](https://github.com/official-stockfish/Stockfish/blob/master/src/movepick.cpp) and the [history heuristic](https://chessprogramming.org/History_Heuristic) are useful references. The [sibling experiment](tools/DUPRE_SIBLING_ORDER.md) halved Cannon transitions but raised Wraith's by 13.6%. Instrument first-move cutoffs by depth and action class.
6. **Then test narrower windows and selective reductions.** [Principal variation search](https://chessprogramming.org/Principal_Variation_Search) cheaply challenges later moves and widens on a promising result. Try aspiration windows around a stable prior score, widening on failure. Count re-searches. Try [distance bounds](https://chessprogramming.org/Mate_Distance_Pruning) on proven terminals. Only later try reducing late quiet moves with full-depth re-search on improvement. Exempt threatened royals, quiet defenses, promotions, new hazards, ability timing, extra turns and low-confidence moves. Reductions can miss tactics even with re-search. Put Ba6 and Bc8 among the veto tests. Avoid orthodox null-move, automatic check-evasion filters and aggressive futility pruning here. See [Stockfish search](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp) for how these mechanisms interact. Tune thresholds on this game.


## Where the big multipliers could come from

### A coarse native loop has the highest long-term ceiling

I would change the representation and the language boundary together. The [transition profile](tools/DUPRE_TRANSITION_COST.md) attributes just 17–19% to copies. Even eliminating that entirely gives about 1.21–1.24× at fixed work. The other costs span list generation, classification, evaluation, validation, turn entry and settlement. Porting a tiny helper or calling GDScript from C++ at every node leaves most of those expenses intact.

My feasibility test would use a [Godot GDExtension](https://docs.godotengine.org/en/4.5/tutorials/scripting/gdextension/what_is_gdextension.html) with **one request per position**, integer piece IDs mapped back to native identities, a 64-cell occupancy array, side/type masks, packed moves with optional paths, per-ply scratch buffers and compact effect records. Start with position copies into preallocated slots. Implement undo logs only if the compact copies still dominate. Incrementally update material, HP and square contributions. Use one rules path for generating and validating actions. A generated action can carry a state-local validity token so search need not reconstruct its path just to revalidate it. Keep validation on external submissions.

Benchmark a complete ordinary turn, then one complete mixed-king case with a delayed effect and a reaction. Include import, conversion, choice resolution, output, memory and release exports. Use the existing core as a differential oracle for legal paths, every settled child, automatic effects, winner, events, IDs and random streams. Use perft-style counts by primary decision plus per-root counts, state comparisons and [mixed-king soak tests](tests/headless/cross_king_core_soak.gd). Equal totals can hide different illegal moves.

**Decision rule I propose.** Require a several-fold gain on the mixed slice, for example 5× matched-depth end to end, or a demonstrated step up in seven-second plan solves worth the migration cost. Stop if only the Classic microbenchmark wins. A successful migration would move the shared authority for the supported mechanics into the compiled core for both live play and simulation. Until parity, keep it offline. Never maintain two independent shipping rosters. A failed prototype still gives a concrete target for a compact GDScript representation. C# or Rust are possible implementation choices if the team's export pipeline favors them. The key property is keeping the recursive loop and hot data together.

### Other routes, in priority order

| Route | Where it helps | Limit or decision |
|---|---|---|
| One private search worker | Reclaim time lost waiting for frames and keep dialogue, board and animation responsive | Worker owns the snapshot, RNG, scratch and caches. Main thread keeps book/session, Nodes, legal recheck and presentation. Cancel on reset, undo, revision or side change. Measure sustained p95/p99, heat and memory. [Godot thread safety](https://docs.godotengine.org/en/4.5/tutorials/performance/thread_safe_apis.html) |
| Flexible time and pondering | Deliver book, single legal move and witnessed wins promptly. Start with a soft target and spend up to seven seconds on unstable comparisons. While the human thinks, precompute likely replies to the predicted move. | Reuse only on a validated matching state and compatible history. Charge speculative work to fair difficulty budgets. Cancel misses. Test on mains power first and gate on battery, pacing and hit rate. |
| Campaign preparation | Analyze recurring authored starts and common branches offline. Cache a few approved continuations, defenses and style alternatives. This can feel like very deep play at almost no turn cost. | Key by rules version, visible context, position and knowledge. Exit on deviations. Avoid scripts that know the player's future or hidden RNG. Small objective-specific solved endings are feasible candidates. Orthodox tablebases use different victories. |
| Transposition table | At greater depth, store a move for ordering and exact/lower/upper scores where justified | [Strict census](tools/DUPRE_REPEAT_CENSUS.md) found 0, 4 and 289 avoidable descendants on Cannon, Wraith and the Qb8 follow-up. Defer score reuse. Remeasure after deeper search. Include actual turn, rights, clocks, effects, cargo, choices, RNG, history and search context. Normalize terminal distance. Never use the repetition signature as a proof key. |
| Specialized tactical solver | A bounded AND/OR search can ask whether a hit, promotion or hazard outcome is forced against every defense. Useful as grader, puzzle author and occasional tactical extension. | Require all relevant branches for a proof. A single line refutes a universal claim only with the right quantifiers. Timeouts are unknown. Don't turn one-HP emergencies into a permanent second search budget. |
| Multiple workers, batching or GPU | Later, if profiling supports parallel evaluation or independent offline games | Root splitting before a strong incumbent can duplicate effort and weaken pruning. First parallelize offline games. Small irregular rules calls are a poor initial GPU workload. |

### Engines, neural nets and other alternatives

**Stockfish or Fairy-Stockfish as a plug-in opponent.** I would use them for study, ordering priors or controls on genuinely compatible subproblems. [Fairy-Stockfish](https://github.com/fairy-stockfish/Fairy-Stockfish) supports many variants. This game would still need exact semantics for surviving contact, self-cost, delayed processes, random events, forced choices and alternate objectives. Filtering an orthodox engine's top moves through the legal list cannot repair the future positions it imagined. Classic-only testing here should still use this game's rules.

**Monte Carlo tree search.** Worth a comparison for genuinely stochastic, high-branching decisions once there is a good policy and value estimate. Vanilla random playouts are expensive and can overlook a single quiet refutation. [Research on shallow traps](https://cdn.aaai.org/ojs/13437/13437-40-16955-1-2-20201228.pdf) explains the concern in chess. [Leela's approach](https://lczero.org/dev/lc0/search/alphazero/) uses learned priors and values. If tried, progressively widen similar summons and verify forcing replies adversarially. A beam search or hand-authored planner can propose strategies but should never exclude an opponent's inconvenient answer from a safety claim.

**Learning without millions of games.** A neural net and mass reinforcement learning are separate decisions. At 100 kings, an ordered color pairing grid already has 10,000 cells. Train across shared consequences and test on held-out kings. Start with targeted examples.

1. Mine distinct non-book positions where the shallow and deeper searches disagree, the score swings after a quiet reply, or a human flagged a bad trade. Save the alternatives and the refuting line. Label uncertainty. Split by whole game and held-out king family before training.
2. Fit a small regularized move ranker to predict useful cutoffs or deeper preferences. Include exchange risk, turns to impact, ability access, piece activity, forced landing, royal HP and retaliation. Test ordering only. A poor prediction should cost time, never remove a legal defense. Measure nodes to the same value and top-k recall of quiet saves.
3. Fit a linear or small nonlinear value model when there is enough reliable data. [Texel-style tuning](https://chessprogramming.org/Texel%27s_Tuning_Method) fits evaluations to game outcomes. Distillation instead uses stronger search as a teacher. Separate those targets and avoid treating old Dupré's own moves as the truth. Prioritize reviewed examples and data from both colors. Even 1,000 positions at 30 seconds each cost about 8.3 single-worker hours for one label per position, before repeats or grading. Whether those examples suffice is an empirical question.
4. Consider a compact [incrementally updated network](https://official-stockfish.github.io/docs/nnue-pytorch-wiki/docs/nnue.html) only after measuring value errors and inference cost. Encode HP, grants, hazards, cargo and king capabilities explicitly. [Variant-specific networks](https://fairy-stockfish.github.io/about-nnue/) illustrate why orthodox weights are insufficient. Self-play can then target uncertain positions and poorly covered mechanics. Full AlphaZero-style training is the last option I would fund.


## One engine, many opponents

The [North Star](AI_DESIGN_NORTH_STAR.txt) separates knowledge, playing strength, style and presentation. I would give each NPC a small profile and a persistent match session. Keep their settings independent.

| Dimension | Implementation | Example |
|---|---|---|
| Strength | Deterministic work allowance capped by the common clock, depth and extension limits, how many alternatives receive comparable scores, and tolerance for small errors | An apprentice spots a hanging queen but often misses quiet two-turn setups. A master looks for the opponent's best refusal. |
| Style | Opening family weights, favored pieces and structures, initiative, willingness to trade, ability use, repetition and risk | A queen raider favors early threats and follows up a retreat by developing with tempo. A besieger restricts exits and times area effects. A collector converts durable material advantages. |
| Knowledge | Own king understood. Opposing king familiarity stored by NPC and king type. Configurable Unknown, Observed and Familiar progression | A farmer learns the visible consequences of Charge. A rematch specialist anticipates the lane before it opens. |
| Presentation | Animation and dialogue timing after or alongside thinking | Fast confident book play and a deliberate pause after a surprise, with no artificial delay in the search itself |

**How I would make a queen raider.** Give the NPC a compatible attacking repertoire and a persistent preference for safe queen activity, multiple threats and initiative. During deeper search, save two to four plausible alternatives when affordable. Re-search contenders whose bounds overlap the style range before choosing among them. A queen sortie that loses the queen to a pawn must earn compensation against a credible response. A safe sortie that forces a concession can beat a slightly tidier developing move. If the player chases the queen, reward converting the tempo into something, and penalize aimless queen shuffles. No bonus can override an immediate win or a demonstrated avoidable catastrophe.

**How I would make that same character weaker.** First reduce foresight and narrow which opponent ideas it investigates. Then, among comparably assessed options, allow a wider quality range and sample with a fixed match seed. A practical starting rule is a softmax over negative estimated loss plus style utility, with the temperature controlling variation. Keep style outside the underlying tactical score. Never sample an upper bound as if it were a known equal. Avoid a uniform chance to play garbage. [Stockfish's skill selector](https://github.com/official-stockfish/Stockfish/blob/master/src/search.cpp) is a useful precedent for choosing among lines. [Maia](https://arxiv.org/abs/2006.01855) illustrates the separate task of predicting human moves by skill. Neither provides an RPG rating scale.

**Knowledge must affect what the NPC can infer.** Merely hiding ability names while searching every real consequence still gives away the secret. Keep the core authoritative for actual legality and execution. Use a separate observation and prediction layer. For an unknown ability, suppress unseen counterplay and hidden consequences in *ranking and selection*, including safety vetoes derived only from privileged information. Start with a limited visible-state heuristic where full simulation would leak the answer. Always honor observed damage, public hazards, HP and universally obvious threats. Permit observation and persistence independently from the player's KingDex. Check paired positions identical to the NPC but with different hidden facts. Its action distribution should agree until something becomes observable.

**Randomness needs its own decision.** An isolated copy of the true random stream protects replay but can still let a search predict a particular Volley, Cursed Mark or automatic action. For a fair campaign, use public deterministic consequences plus a few reproducible alternative draws for consequential uncertain finalists. Use the same sampled scenarios across candidate moves where appropriate. Compare expected value and downside. Only execution consumes the actual live outcome. Keep exact-seed replay for debugging. Test by varying only the hidden stream. Treat a human's chosen reply as adversarial, an uncontrollable draw as chance, and an automatic effect as part of settlement.

### Scaling to a hundred kings

The existing [ability effect vocabulary](scripts/ai/dupre_ability_effect.gd) is a promising starting point. Extend it with timing, resource cost, objective progress, control of the next decision, target footprint and how an effect can be prevented. Derive actual changes from settled state deltas or a compact optional core result. Keep strategic hints separate from actual damage. Expose the same facts to policy, ordering, evaluation and diagnostics.

Today adding a king can require changes to the CPU, the roughly 2,700-line Dupré class, the core backend's classifier and evaluator, model policy and a king layer. This is how Draw acquired several meanings. Reserve custom logic for strategy such as aiming, lane control or willingness to spend HP. Give each mechanic a small conformance suite, a positive setup, a plausible defense and a negative control. Generate cross-mechanic tests by interaction, such as displacement × pending blast, multi-square contact × projectile, or grant × promotion. Keep broad randomized cross-king soaks for surprises. Avoid writing strategy for every pairing.

## The next three decisions

1. **Fix semantics and freeze a wider exam.** Add the Archer example and actor-correct grader, cap accounting, Draw consistency, Fool deadlines, strict tie edge and unsupported-choice tests. Retain all prior safeguards. Add a set of quiet middlegames, both colors, varied piece counts, true and false sacrifices from different reviewed games, and a few counterfactual pairs where one fact flips the best plan. Existing diagnostics are available now. Leave the two M7 games untouched.
2. **Run one challenger against current Dupré.** Begin with the distance-scored ladder and cheap score as reference. Test early full-window comparison and ordered refutations, then bounded tactical stabilization, one change per scorecard. Measure time to first safe comparison, work per depth, first-move cutoffs, coverage, re-searches and time to a correct plan. If judgment fails after completion, investigate missing features and choice modeling. If it succeeds too slowly, use the native feasibility test. If it succeeds headless but misses while rendering, test the single worker. Keep the same rules and opponent on all devices.
3. **Promote on play.** Require the roadmap's two distinct motifs including one mixed king, at least two of three timed successes each, a declared follow-up, a credible spoiler, one-ply-shallower comparison, and no new immediate safety failure. Then play paired matches from varied starts with colors and king assignments balanced. Swap the brains on the same side of a position as well, so a weak king cannot masquerade as weak AI. Report wins, draws, losses, adjudications, comparable decision times and uncertainty by independent starting game. Use blind human review for gifts, coherent plans and style recognition. Calibrate easy, normal and hard on campaign players. Measure long-session frame tails, battery and memory on real phones before sign-off.

I would keep seven seconds as a ceiling and optimize the ordinary wait downward. A campaign with 30 full-budget CPU turns spends 3½ minutes on calculation alone. Book moves, forced decisions and well-prepared encounters are opportunities to give that time back. A player rated 1200–1400 in standard chess is a useful playtester. That rating cannot be converted directly into a target for this variant. The strongest test here is whether the hard opponent wins consistently against that player across unfamiliar, balanced encounters and can be weakened without losing its identity.

## Reproduction and limits

[Machine-readable results](tools/dupre_audit_results.json) · [Audit driver](tools/run_dupre_audit.py) · [Isolated policy-order probe](tools/dupre_audit_order.gd)

From the project root, use a fresh output directory for each command. The first command runs the frozen decisions, supplementary panel, synthetic controls, reply traces, comparison and grading. The second runs the existing independent small-board oracle and boundary suite. Set `GODOT` to the executable path.

```sh
python3 -B tools/run_dupre_audit.py --godot "$GODOT" --out /tmp/dupre-audit-new
python3 -B tools/run_dupre_depth_exam.py --godot "$GODOT" --out /tmp/dupre-oracle-new --stage checks --distance --sibling-first
```

The scorecard combines staged runs. The build fingerprint precedes the new audit files. The driver consolidates the same operations. Raw output includes native paths, all root traces and `archerpass.json`. In the compact file, `shadow` pairs count replies and extensions, `iterations` triples give completed depth, cumulative primary resolutions and elapsed microseconds. `floor` lists independent minima of own HP, queen count, signed board material and rook count. They can come from different replies. The recorded `helper_loss` flag preserves the grader bug for inspection. Use actual winner identities in `outcomes`. An @ prefix indicates an ability. A negative first-completion time means none finished.

Dupré characterization passed 307 checks, with object and resource cleanup warnings on exit. The ladder passed four oracle cases, four boundary cases and terminal ordering. The first sandboxed launch failed to open Godot's usual log and crashed at startup. The rerun passed. The fixture harness wrote temporary logs, with existing resource UID and macOS certificate warnings. I used no prospective blind games and changed no gameplay defaults. These are headless development measurements with variable machine load. I did not run fresh rendered or phone trials, train a model, port the engine, conduct a human match or establish an Elo estimate.

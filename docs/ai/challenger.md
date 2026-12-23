# A complete reply search under seven seconds

[Current work](current.md) · [Committed decisions and proofs](../../tools/dupre_challenger_results.json) · [Independent challenges](../../tools/dupre_challenger_lines.json) · [Live reference](planning-supplement.md)

**20 December 2026 · Offline only. Keep live Dupré.** The challenger finished two primary decisions on all 24 timed middlegames. It matched the live opponent's 9/11 tactical controls, including both hard saves. It lost the Wraith queen three times. Cannon 158 survived its immediate check and then lost to a quiet queen setup. No timed plan passed M4. This establishes an early playable comparison and a repeatable way to find its mistakes.

## Depth and cost

Each row has three seven-second runs. The depth columns show completed / attempted plies. Times are medians to the first and second complete iterations, in seconds. Lines use origin and target, with `@` for an ability. The [scorecard](../../tools/dupre_challenger_results.json) includes every iteration, piece, complete route, acting color, prompts, outcomes and costs. An unfinished deeper attempt never earns a ply.

| Board | Legal | Run 1 | Run 2 | Run 3 | First | Second | Predicted line at the most frequent depth |
|---|---:|---:|---:|---:|---:|---:|---|
| grant27 | 47 | 3/4 | 2/3 | 2/3 | 0.194 | 1.266 | c3d4 f2f3 |
| wraith43 | 49 | 2/3 | 2/3 | 2/3 | 0.177 | 1.312 | a7f7 c3a2 |
| debate33 | 31 | 2/3 | 2/3 | 2/3 | 0.173 | 2.034 | g2g3 c7f4 |
| giant22 | 22 | 2/3 | 3/4 | 3/4 | 0.207 | 1.289 | b5a4 d6e7 d8d7 |
| slime27 | 51 | 2/3 | 2/3 | 2/3 | 0.276 | 1.614 | g4f3 d5c6 |
| bones24 | 33 | 2/3 | 2/3 | 2/3 | 0.254 | 2.312 | @g7e8 a4c6 |
| italian | 34 | 2/3 | 2/3 | 2/3 | 0.252 | 1.751 | d3d4 a7d4 |
| gambit | 29 | 2/3 | 2/3 | 2/3 | 0.186 | 1.494 | a8b8 g5f6 |

The median first answer arrived in **211 ms**, the second in **1.586 s**. Only 3/24 searches finished three plies. Only giant22 did so twice. In both runs the third ply kept the same move. On grant27, the one deeper iteration changed the decision to g2g3, anticipating f2f3 and d1f3. No board reached four or five. The eight curated middlegames give a pilot result, with no estimate of campaign coverage.

There were 401–4,254 primary transitions per middlegame search, median 808, and a median of 138 cutoffs. Generation and ordering together took 35.0% of total think time, leaf scoring 16.0%. The remainder includes settlement, traversal, setup and instrumentation. Median think time was 7.008 s, with a maximum of 7.025 s on this panel. CPU availability varied substantially. There is no measured 10× claim. The first priority is to finish the comparisons that actually change an unsafe move.

The [live incumbent](planning-supplement.md) completed zero candidate comparisons in 18/24 middlegame searches. Its more expensive tactical verifier and different scheduling preclude converting that into a depth ratio. Only debate33 gave the same first move on both engines in the timed pilot. Every selected middlegame move survived the immediate enemy checks. A safe first reply says little about the best long-term choice.

## Actual play and the difficult cases

All 135 initial decisions executed through the CPU and agreed with core replay. The two 27-position fixed batches matched after stripping timings. In the 81 timed decisions, 51 searches hit the clock and retained the last completed line. The other 30 reached their configured ceiling. No invalid action, unscored fallback or selected-root mismatch occurred. The ladder recorded 126 losing-reply witnesses across timed trials, including repeated positions. None displaced the final completed choice. The worst think call was 7.106 s on win44.

The independent grader checked 41 distinct position and move combinations across the two engines, reproducing the archived immediate grades. It tested all legal opposing replies and nested choices. A retained turn needs another actual decision. The challenger made 30 such separately budgeted follow-ups across the five batches.

| Test | What happened |
|---|---|
| fork14 | Qxc7 saved both rooks and king HP against 52 replies and 94 resolved branches. Chosen at one ply and kept at two. |
| queen20 | The first iteration hit the king on f1 and exposed its queen. The second switched to Qxh2, which survived all 35 replies. Median time to that correction was 2.30 s. |
| charge48 | The Minotaur charge through b8 held against all 66 replies and 96 outcomes. |
| Eight mirrored controls | Six passes on every batch. Both queen promotions, both emergency escapes and both knight grants worked. The White knight test promoted to a queen. Black delayed promotion and then chose a queen. The model cannot order a knight promotion, so no amount of extra primary depth fixes that choice. |
| Original immediate wins | Both wins taken in all three trials. On win44 the winning rook capture was already selected in 218–246 ms. Repeated deeper searches of that decision still spent the budget. |
| Quarterly 100 | Ke2 survived to impact on all three trials in the original survival probe. |
| Cannon 34 | The bishop took on e2 and forecast a capture on f6 with a summon on e7. Two plies, no prediction of a useful delayed shot. |
| Corrected promotion race | The pawn advanced in every trial. The four-ply forecast included f3f2 and promotion on c8. The three-ply forecast already included promotion. No added foresight credit. |

The original five recorded M1 actions remain legal with their exact routes. Only partial historical context is available. These are current-rule decisions on old positions. The ten recorded supplement transitions and their packed reference checks passed the stronger successor validation. No new or reserved recordings entered the experiment.

## What the extra ply bought

Both unrestricted runs used the same decision code, public information and evaluator. Only the limits changed. Every earlier completed line, score, node count, transition count and cutoff count matched the corresponding timed search. This isolates the effect of finishing one more primary decision. Times are single observations under the measured machine load. Counts include all earlier iterations.

| Case | At seven seconds | Remove both limits to one more ply | What the extra work did |
|---|---|---|---|
| Wraith 42 | 2 plies in 267 transitions. The interrupted third search brought the cumulative total to 653 / 793 / 840. | 3 plies in 3,989 transitions, 26.49 s | The bishop hit the king on e1 and allowed g4e6, losing the queen without verified compensation. Qxg4 held the queen against 52 replies and 61 outcomes. |
| Cannon 158 | 3 plies in 783 transitions. The interrupted fourth search brought the total to 2,132 / 1,346 / 1,506. | 4 plies in 19,441 transitions, 94.08 s | Bxe4 held against 62 immediate replies. After Qb8 the original defense probe refuted all 58 answers. Ba6 held against 61 immediate replies. |

The failures differ. On Wraith the third iteration had already started Qxg4 in all three timed runs. It started 4, 7 and 8 of 69 legal roots. The second iteration had only an upper bound of −260 for Qxg4 against a best score of −230. A new search must finish a reliable comparison or safely resolve a tactical exchange. Reordering that one move cannot by itself justify playing an incomplete result.

On Cannon the fourth iteration never got past its first root out of 14. The earlier Bxe4 search forecast a summon on a6 and Bxf5. It missed Qb8. The deeper Ba6 forecast was Qxa6 with a summon at b7, mortar d6 and a summon at d7. Qb8 is an alternative intervention. The [older distance experiment](../../tools/DUPRE_TERMINAL_DISTANCE.md) gives the same uncapped transition counts and much lower times. Treat wall time as a reason to measure both arms together again. Do not attribute that difference to a code change.

At the median timed workload, Wraith needed roughly **5×** as many transitions to complete depth three and Cannon roughly **13×** to complete depth four. These are position-specific ratios of work at the existing ordering. A 10× throughput improvement wouldn't guarantee both saves. Test ordering and the cost of individual transitions separately. Re-run the full comparison at a fixed budget after combining improvements.

## A prediction and a successful reaction are different evidence

All [interventions](../../tools/dupre_challenger_lines.json) start from a committed move. A fresh CPU gets the settled board and available history, with a new seven-second limit. No suggested move or earlier forecast reaches that decision. Run once per distinct timed root. These are line tests. They establish neither a forced result nor a match win rate.

- **Cannon 158.** After the timed Bxe4 and Qb8, all 58 moves were refuted. The CPU played Kd8 with an explicit all-refuted status and no score. After the uncapped Ba6 and the same Qb8, the fresh search selected Bc8 at three plies. Its completed iteration was ready after 5.89 s and the independent immediate check held. This is a useful adaptation to a different reply. It cannot repair the original timed miss or establish long-term survival.
- **Corrected race.** After c7, the challenger promoted on c8 against the predicted f2 and the alternative Kh7. A good response to both earns no extra-depth credit because the prior three-ply forecast already showed promotion.
- **Mortar 119.** White has one king HP. The challenger summoned on a2. Its two-ply forecast expected a queen capture on e4. Live Dupré summoned on d4. Both roots passed every immediate reply. When Black instead took on d6, both engines responded with Qxd6 and a summon on d7. When Black fired at e3, the challenger hit the Cannon with the new pawn, then hit again and won before impact after Black played Qxd6. Live Dupré captured the queen with its summoned pawn and moved the king to d4 in time. Neither had committed a three-action prediction of the mortar defense.

The [b4 intervention](../../tools/dupre_challenger_evasion.json) kept the responses to the shot fixed and moved the Cannon to b4. The White queen killed it in one hit for the challenger and two for live Dupré. This exposed a weakness in the test. For the challenger, b4 was already losing on White's very next action. The follow-up [escape audit](../../tools/dupre_challenger_escapes.json) therefore tested every Black primary action after the first pawn hit. Of 36 replies, 33 allowed immediate defeat under the secondary-choice policy. Only Ka4, Ka3 and Kb2 survived that check.

The stress test kept the initial shot and the challenger's actual first hit. It then substituted each of the three survivable replies and tried Qxd6 on Black's next turn. After Ka4 or Ka3, White played Qa8 and killed the Cannon on the a-file. After **Kb2**, White pushed f4. Qxd6 then left White lost. These continuations test a particular Black choice after each escape. No forced-win claim follows from them.

### Timeout correction after the measurement

The final Kb2 position exposed a defect in [the offline ladder](../../tools/dupre_depth_ladder.gd). Of 84 legal primary moves, 82 lost immediately on impact under the CPU prompt policy. Kd4 and Kd3 survived the shell but allowed the queen on d6 to kill the king next. The two- and three-ply searches both chose Kd4 and scored the delayed defeat at −999,998. During an interrupted fourth search, the fallback treated both losing replies as new vetoes. It chose Qxd6 with a summon on d7 and lost at once.

A two-action loss witness can still veto a one-ply choice. After a full two-ply comparison, the selected line already accounts for that reply. The corrected search retains the last complete answer. This buys one more chance for the opponent to make a mistake. The earlier f4 decision remains a separate judgment problem. Preserve the failed play in the archived scorecard.

[The regression](../../tools/test_dupre_challenger.py) failed on the original build. After correction, the real CPU played Kd4 at 206, 362 and 1,003 transitions, including the exact work limit of the failed trial. The original one-ply veto, sampled-edge tests and interrupted reaction still passed. A [fresh seven-second replay](../../tools/dupre_challenger_timeout.json) completed four plies in the course of 1,312 transitions, returned Kd4 in 7.006 s and survived the shell. The extra completed ply in that run is timing variation. The equal-work tests isolate the fix. The full panel has not been retimed after this correction.


## What the challenger does

[This experimental brain](../../tools/dupre_challenger.gd) runs through the ordinary CPU player in a headless process. No campaign or sandbox setting selects it. Each position starts with the book disabled. The CPU receives the available history, seed, pre-decision RNG and safety settings, as in the live exam. The cheap evaluator doesn't use prior positions, repetition, personality, opening knowledge or Dupré's king-specific strategic preferences. It values material, royal HP and direct attacks on kings. Fool's King is explicitly unsupported. The sample contains no Fool boards.

The search receives [the same public snapshot as Dupré](../../scripts/ai/dupre_ai_brain.gd). It uses iterative deepening, distance-sensitive terminal values, tactical ordering and alpha-beta over the complete set of legal **primary** actions. It switches between maximizing and minimizing according to the settled actor. No extensions, sibling hints or root shortlist. Alpha-beta can establish the best value without an exact score for every alternative. A full depth is a completed comparison under the model. One sampled random sequence and a deterministic CPU policy for nested choices leave real alternatives unresolved. The independent immediate grader branches over all player choices after the executed move.

Each trial starts cold at the root. The clock covers the CPU think call, including legal generation, snapshot and import. The ladder rounds remaining milliseconds down. Completion times include setup. Final selection and packaging can run slightly over. Search is synchronous on the main thread. That makes CPU time available for search at the expense of responsiveness. **This cannot ship as the rendered opponent.** The [live comparison](planning-supplement.md) used cooperative scheduling on the same host, runtime and Godot build in an earlier batch. The runs were not interleaved. Primary transitions and live work units have different meanings.

Each completed iteration keeps a native line. Before accepting the output, replay every step from the public snapshot, check its leaf value, then compare the selected root with actual CPU play, including path and prompt ownership. Check the executed board against the authoritative core. Record work in earlier iterations and in the interrupted attempt. A partial search can retain a concrete losing reply as a veto. A change to a random stream on either action invalidates that veto. Keep policy-dependent outcomes conditional. A fallback has no backed-up score.

## How to reproduce

Run from the project root with Godot 4.5.2 and an imported project. Set `GODOT` to the executable. Keep the machine idle during timed decisions. Each output directory must be new. No command below needs a saved game.

```sh
out="$(mktemp -d)"
"$GODOT" --headless --path . --log-file "$out/seed.log" --script res://tools/test_dupre_challenger.gd
"$GODOT" --headless --path . --log-file "$out/trap.log" --script res://tools/test_dupre_pressure_handoff.gd
python3 -B tools/run_dupre_depth_exam.py --godot "$GODOT" --out "$out/oracle" --stage checks --distance
python3 -B tools/run_dupre_challenger.py --godot "$GODOT" --out "$out/base"
python3 -B tools/grade_dupre_challenger.py --godot "$GODOT" --out "$out/base" --report "$out/grades"
python3 -B tools/challenge_dupre_lines.py --godot "$GODOT" --out "$out/base" --report "$out/branches"
python3 -B tools/challenge_dupre_lines.py --godot "$GODOT" --out "$out/base" --report "$out/branches" --evade
python3 -B tools/challenge_dupre_lines.py --godot "$GODOT" --out "$out/base" --report "$out/branches" --escapes
GODOT="$GODOT" python3 -B tools/test_dupre_challenger.py
```

The final command checks the archived scorecards and the corrected timeout behavior. The scorecards preserve pre-fix decisions and script digests. New runs include the correction. Keep any new results separate from the archived batches. Fresh measurements go to `grades/scorecard.json`, `branches/lines.json`, `branches/evasion/lines.json` and `branches/escapes/lines.json` under the temporary directory. The raw batches preserve root bounds and the order in which the last attempt visited moves. The report stores cumulative work, time and complete actions for each iteration. Fixed trials allow 256 primary transitions without a clock. Three serial seven-second trials have no work cap. The ceiling is five plies for the twelve larger supplement cases, three for the eight small controls and four for the seven original M4 inputs including the separate corrected race. An early terminal shortens a line. Never interpret its iteration number as a longer plan.

[Public seed checks](../../tools/test_dupre_challenger.gd) vary one private stream at a time across six seeds for each of Archer, Lunacy and Wraith. All 18 searches kept their scores, lines, counters, root bounds and vetoes. The Archer shot produced four real wins and two misses. [Exhaustive controls](../../tools/dupre_depth_exam.gd) compare exact root values, tied optimal actions and normal windows through depth three under two evaluators and four orderings. Both races, the recapture, the Necromancer reaction and the retained-turn control passed. Forced passes, terminal distance, clock interruption during settlement, full path identity, the pressure handoff and the sampled and deterministic veto cases passed separately.

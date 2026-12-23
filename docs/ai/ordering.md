# Ordering the opponent's replies

[Active work](current.md) · [Public baseline](challenger.md) · [Earlier sibling control](../../tools/DUPRE_SIBLING_ORDER.md)

**Scoring update.** The historical Qxg4 counts below measure when a particular move became available. The [current grader](../../tools/grade_dupre_ordering.py) reports immediate safety separately and excludes Wraith 42 from quality scores. For Cannon and the Qb8 follow-up it measures time to the final verified defense. Agreement with the reference move is recorded separately. See the [reassessment](horizon.md#reassessment-under-m4-v2).

## Original experiment

Use the [public CPU harness](../../tools/dupre_challenger.gd), cheap material and royal evaluator, distance scoring and corrected timeout handoff throughout. Disable the book and all extensions. Keep every legal root and the original root order. Compare three treatments.

1. **Tactical** ranks all legal moves at each node.
2. **Sibling** first tries the move that caused a cutoff in a previous child of the same parent, if the actor and full legal route match. Only a real cutoff skips ranking the remainder.
3. **Royal** starts with the sibling treatment. When ranking interior moves with at least two primary decisions left, keep the highest-priority lethal strikes first. Then try ordinary moves to empty squares from which the mover appears able to deal the enemy king's remaining HP. Keep the previous relative order within each group. A projection can miss a discovered attack or overstate a variant threat. It never sets a score, eliminates a move or bypasses the rules.

The scoring targets are Qxg4 on Wraith 42, Ba6 on Cannon 158, and Bc8 on a separately constructed position after Ba6 Qb8. Compare the exact native move, path and choices with the previously graded play. Check queen retention, resistance to the Qb8 setup and survival of the next attack respectively. Bc8 delays a loss. The extra position cannot repair a failed initial decision. Give no credit for merely starting the move, calculating an upper bound or reaching the target in an unfinished iteration.

Run the three positions serially in Godot headless. Repeat 256 transitions twice. Then run three seven-second trials per board and arm to a ceiling of four plies. Rotate both board order and which arm goes first, second and third. Finally remove both limits to three plies on Wraith and four on Cannon and its reply. Compare exact values at shared depths, resolutions, generation, ranking and cutoffs. Separate targeting a particular horizon from actually playing a safe move at the deadline. In particular, Wraith can reverse its choice at four plies.

Use two of three trials as the repeatability threshold for a pilot solve. Require every Wraith save for the safety gate. Take a promising change to the full panel if it adds a repeatable save without losing another, or substantially reduces the work to the same answers on the blockers without a material regression on the third board. A pilot result alone cannot establish campaign strength or a general speedup.

## Results on the original three decisions

**Keep the tactical order as the comparison build.** The [54 decisions](../../tools/dupre_ordering_results.json) include 18 fixed-work checks, 27 timed decisions and nine searches to specified depths without limits. Every common completed depth agreed on the value. Both fixed batches matched within each arm. The tactical and sibling runs reproduced all six previous transition counts even after switching to the public snapshot and corrected timeout handling.

| Position and arm | Generated | Ranked | Simulated | Cutoffs | Time to horizon, s | Timed successes |
|---|---:|---:|---:|---:|---:|---:|
| Wraith 3 · Tactical | 18,617 | 18,617 | 3,989 | 243 | 6.879 | 0/3 |
| Wraith 3 · Sibling | 19,149 | 6,368 | 4,532 | 243 | 7.036 | 0/3 |
| Wraith 3 · Royal | 20,336 | 7,615 | 5,235 | 251 | 8.732 | 0/3 |
| Cannon 4 · Tactical | 115,177 | 115,177 | 19,441 | 1,901 | 29.323 | 0/3 |
| Cannon 4 · Sibling | 89,782 | 17,428 | 9,948 | 1,305 | 11.349 | 0/3 |
| Cannon 4 · Royal | 82,245 | 14,772 | 8,271 | 1,111 | 9.337 | 0/3 |
| After Qb8, 4 · Tactical | 29,152 | 29,152 | 5,941 | 482 | 7.432 | 3/3 |
| After Qb8, 4 · Sibling | 48,283 | 9,835 | 7,257 | 728 | 7.536 | 3/3 |
| After Qb8, 4 · Royal | 54,891 | 10,309 | 7,525 | 824 | 8.379 | 3/3 |

Counts include earlier iterations. Generated and ranked count primary action occurrences, including duplicate grants. A sibling hint can skip ranking a generated list. Time to horizon is a single uncapped think call including CPU setup and packaging. The last column counts actual successful choices in separate seven-second calls. Wraith's 6.879 s observation and three timed misses are a reminder that a single run near the deadline can mislead.

- **Cannon.** The royal order saved 57.5% of simulations versus tactical and 16.9% versus sibling. With Ba6 tenth of 14, tactical started only 3, 7 and 7 roots at depth four. Sibling started 7, 8 and 9. Royal reached Ba6 in all three runs at 6.21, 5.73 and 4.71 s but completed its evaluation in none. Every timed choice remained Bxe4. Independent replay found the Qb8 refutation and verified Ba6 against all setups through the original two-opposing-turn horizon.
- **After Ba6 Qb8.** Bc8 became the completed selection at depth two. The median time to the retained answer was 474, 387 and 392 ms respectively. Only one timed search finished depth four. All nine played Bc8. This was the only shared timed solve. Its ratios of 1.22× and 1.21× cover just one of three positions. No general speed inference follows.
- **Wraith.** The royal order increased simulations 31.2% versus tactical and 15.5% versus sibling. But every interrupted iteration had already finished evaluating the fourth move, Qxg4. This took 1.35–2.96 s across all nine runs. The same three-ply search had scored the bishop hit at −180 and the queen save at −170. The last fully compared depth was two, so the old handoff played the bishop hit in every run.

The new ordering failed the pilot gate. Park it before wider testing. There is a narrower question worth testing on the full panel. When the incumbent and a better alternative have both been completely searched at the same deeper horizon, should the challenger play the better of the two despite missing other moves?

## Separate timeout experiment

[Implementation](../../tools/dupre_pair_probe.gd) · [Results](../../tools/dupre_pair_results.json)

Use only the tactical order. The two policies share the exact same traversal, clock and stopping point. Each search runs once. When the move differs, the candidate executes through the ordinary CPU, then a fresh CPU executes the baseline move from the same root outside the search clock. A replay supplies no time comparison. Preserve the previous complete iteration, including its forecast. The second policy may switch only when all these conditions hold.

- A clock or work stop interrupted the next iteration after at least two full plies. The incumbent was not already a terminal line.
- Both the incumbent and a superior alternative finished with exact individual scores at that same new depth. The comparison uses the incumbent's **new** score. Never compare a three-ply number to a two-ply number. Never substitute a bound, a tie, a sampled result or a move carrying a known lethal veto.
- Report the switch as a partial comparison, with no selected minimax value or extra completed depth. Save the number of roots finished and the separate scores. Remaining moves could be better still. Nested options continue to use the CPU policy.

Repeat the 27-position development panel at 256 primary transitions twice and seven seconds three times. Use the same tactical, immediate-reply and original safety tests on both executions. Protect both timed tactical saves, both immediate wins, the Minotaur and Quarterly defenses, and king survival. Report every changed action, even on positions without a graded best move. Do not grant planning credit for a timeout substitution. Wraith motivated the change and is a development case.

### What changed at the deadline

**Keep this as the offline challenger for the next experiment.** In both fixed batches no move changed. At seven seconds, 7 of 81 primary decisions changed. The other 74 retained the ordinary move. The 30 additional retained-turn checks remain separate. Independent searches without the clock finished every affected three-ply comparison. Each reproduced both individual scores and chose the same move as the timeout experiment. That is agreement with a particular evaluator at a particular depth. It cannot establish the best play beyond that depth.

| Case | Changes | Finished roots at depth 3 on changed trials | Old → new, scored at depth 3 | Verified consequence |
|---|---:|---|---|---|
| Wraith 42 | 3/3 | 48, 62, 48 of 69 | Bishop hit e1 −180 → Qxg4 −170 | The queen survived 52 immediate replies and 61 outcomes. The ordinary choice gave it up in 3/3. Complete search took 3,989 transitions. |
| Cannon 34 | 3/3 | 62, 65, 54 of 73 | Bxe2 70 → dxe4 80 | Both choices survived the immediate check. The pawn capture held through 64 replies and 70 outcomes. No delayed-shot plan demonstrated. Complete search took 4,153 transitions. |
| Slime 27 | 1/3 | 36 of 51 | g4f3 260 → c6a5 270 | The alternative held against 48 replies. The other two runs played g4f3. Complete search took 5,855 transitions. |

The [Wraith regression](../../tools/test_dupre_pair_probe.py) also tests the decision one transition before and after the switch. At 705 transitions the last full choice stood. At 706 and 840 the CPU played Qxg4 with only two plies complete. At 3,989 the normal complete three-ply choice was Qxg4. These limits are test inputs. The algorithm knows no board name, special square or work threshold.

Both policies passed 9/11 supplement controls in every batch. Both kept the two hard saves, the Minotaur charge, the two original immediate wins and Quarterly survival. Both missed knight promotion for each color. Wraith 42 belongs to the original exam, outside the eleven. The historical queen safety test is deliberately conservative. A [prior deeper study](../../tools/DUPRE_QUEEN_TRADE.md) found compensation for the bishop attack plausible and a dangerous reply just beyond the three-ply queen-save forecast. Saving the queen on this test is useful evidence but insufficient grounds to tune its value.

The primary search on Cannon 158 still chose Bxe4 in all timed runs. Its two-turn refutation remains. A move like Ba6 with an unfinished score is ineligible. No extra M4 planning credit. Next test a bounded continuation at the horizon against quiet defenses, poisoned captures and nonlethal king hits, keeping this handoff under test on both arms.

### How much search fit

In the full-panel runs both policies shared 24/24 completed two-ply middlegames, 18/24 three-ply and 0/24 four- or five-ply results. The depth triples were 3/3/3 on grant27, wraith43, debate33, giant22 and gambit, 2/2/2 on slime27, 2/2/3 on bones24 and 2/3/3 on italian. All selected middlegame moves survived the immediate check. Median search work was 3,682 primary transitions, versus 808 on the earlier [Phase 3b run](challenger.md). Median time to two plies was 497 ms this time. The change in available throughput between runs is large. Both policies in the new comparison had **identical** search work. The higher depth count cannot be attributed to the new handoff. Compare paired results and fixed work, and record sustained clock and system load before making speed claims.

### Checks and limits

The [exhaustive checks](../../tools/dupre_depth_exam.gd) compared exact root values and normal-window choices at depths one through three for both evaluation functions and four orders. The separate [handoff guards](../../tools/test_dupre_pair_probe.gd) cover ties, bounds on either move, missing moves, invalid work, a different horizon, earlier terminal results, vetoes, hidden randomness and same-endpoint routes. The previously failed mortar defense, actual hidden-seed sweeps and the original pressure handoff remain regression cases.

The rule has only three distinct changed positions, all from development. A higher estimate can overlook a delayed shot or choose the wrong sacrifice. The two alternatives are exact only under the current choice policy. This variant is limited to the offline tactical order. Keep the ordinary handoff as the comparison and rollback. No campaign or sandbox behavior changed. No prospective matches entered this trial.

## Reproduce from the game root

Use Godot 4.5.2 with the project imported. Set `GODOT` to the executable. Use a fresh directory and run serially. The checks read packed development fixtures only. No new match exports are needed. The final two Python tests check the archived scorecards. The native cutoff test also reconstructs the Wraith board.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_depth_exam.py --godot "$GODOT" --out "$out/oracle" --stage checks --distance --sibling-first --royal-first
python3 -B tools/run_dupre_ordering.py --godot "$GODOT" --out "$out/pairs"
python3 -B tools/grade_dupre_ordering.py --godot "$GODOT" --out "$out/pairs" --report "$out/ordering"
python3 -B tools/run_dupre_pair_probe.py --godot "$GODOT" --out "$out/probe"
python3 -B tools/grade_dupre_pair_probe.py --godot "$GODOT" --out "$out/probe" --report "$out/comparison"
"$GODOT" --headless --path . --log-file "$out/guard.log" --script res://tools/test_dupre_pair_probe.gd
python3 -B tools/test_dupre_ordering.py
GODOT="$GODOT" python3 -B tools/test_dupre_pair_probe.py
```

Each grade step reads the locked decisions and writes a new `scorecard.json` in its own report directory. The raw ordering batches keep native visits and bounds for every started root. The archived ordering scorecard keeps the target visits and each iteration's forecast. Both reports pin engine version, platform, revision, runtime, fixture and tool digests. Timing uses synchronous CPU think calls in a headless process on the Intel Mac. Execution, independent checks and any second CPU replay are outside the decision clock. The comparison measures decision quality with identical search work. No claim about rendered UI, phone heat, campaign latency, strength against players or a general 10× gain follows from it.

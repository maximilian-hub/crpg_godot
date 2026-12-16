# M5: try the sibling's refutation before ranking the whole move list

**Offline only.** A parent search node remembers the most recent move that actually cut off a previous child, separately for each acting color. At the next child it can try that move first if the current search window permits a cutoff. This is a one-move ordering hint, not a saved score or an instruction to cut. The slot dies with the parent; it is never shared between iterative-deepening iterations, matches, or unrelated branches.

The authoritative core still generates the full legal list. A match requires the same actor, piece ID, kind, origin, destination and entire path. The search resolves that **current legal action**, searches its child under the current window, and observes the normal alpha-beta bound. Only a proved cutoff skips the remainder. Otherwise the rest is ranked in its original stable order, excluding only the already tried occurrence. Failed or interrupted simulations supply no cutoff or exact score. No policy, evaluator, reaction selection, sandbox default, or game rule changed.

## Matched work to the same answer

| Frozen position | Exact depth and choice | Transitions: tactical → sibling | Time: tactical → sibling | Legal hint matches → immediate cutoffs |
|---|---|---:|---:|---:|
| Cannon 158, before the threat | 4, Ba6 | 19,441 → 9,948 | 18.95 → 9.07 s | 1,242 → 1,166 |
| Wraith 42, save the queen | 3, Qxg4 | 3,989 → 4,532 | 9.23 → 5.44 s | 222 → 208 |
| After Ba6 Qb8, resist the loss | 4, Bc8 | 5,941 → 7,257 | 7.07 → 7.13 s | 700 → 680 |

Both orders agreed on the exact value at **every completed depth on all three boards**. Counts include the shallower iterations. Each matched-depth time is a single serial observation; the timed gameplay trials are separate. No claim about frame pacing, mobile or live Dupre.

On Cannon the sibling arm generated 89,782 action occurrences and ranked 17,428 (the frozen baseline ranked 115,177). This was both less ranking **and 48.8% fewer actual simulations**. Wraith ranked 6,368 of 19,147 versus 18,615 ranked in the reference, but needed **13.6% more** simulations. On Qb8 it saved classification on 37,748 remaining moves after early cutoffs, yet needed **22.2% more** simulations. A high cutoff hit rate on its own does not establish that a move is better ordered than the ordinary first move.

The [interleaved seven-second pairs](dupre_sibling_order_results.json) produced **the same choices in all six pairs**. On Cannon both arms played the refuted Bxe4 in 3/3. On Wraith both saved the queen twice and gave it up once. Clock variation matters at this boundary; faster completion of one uncapped run does not establish reliably better gameplay.

There is a measurable distinction between **reaching** and **proving** Ba6. In the three timed fourth iterations, the baseline had started 8, 3 and 7 of the 14 roots; the sibling arm had started 10, 10 and 8. Ba6 was tenth. Twice the hint arm timed out while examining the actual defense; it correctly kept the last completed depth instead of promoting a partial score. No future move or square was supplied to the search.

**Correctness:** small exhaustive fixtures passed at depths one through three with both evaluators, four orderings and exact individual root scores. Normal-window checks verified that the chosen move was optimal, and native line replay reproduced each value. Additional checks exercise a hint that *fails* to cut (all remaining legal actions required), an actual early cutoff, an interrupted hint, a failed simulation, and matching two different paths with the same endpoints. Forced passes, retained turns, reactions, terminal ordering, live-input immutability and lethal timeout vetoes also passed.

**Full frozen exam: no rollout.** In a separate batch of 21 seven-second decisions the sibling arm took all six immediate wins, survived the Quarterly impact 3/3, and promoted first 3/3. It saved the Wraith queen only 1/3 and earned incremental plan credit on **zero** timed motifs. On the uncapped rerun Cannon needed the same 9,948 transitions but 13.88 s instead of 9.07 s: a useful warning against treating one laptop timing as guaranteed. With that extra root time it chose Ba6, then answered the unpredicted Qb8 with Bc8 in a fresh seven-second search using its completed depth-three result. The independent grader confirmed it resists the immediate kill, not that it escapes the forced loss. Keep the technique for offline comparisons; it changes neither shipping brain nor budget. [Full graded scorecard](dupre_sibling_m4_results.json).

**Next experiment:** measure repeated search work before implementing a transposition table. Count identical *complete settled states* at compatible remaining depth, actor, root perspective and terminal distance; include relevant timers, pending effects, piece IDs, RNG and history. Separate repeated cheap leaves from repeated expensive subtrees, don't double-count nested savings, and measure the cost of a reliable key. Do not reuse a score in the census. If there isn't enough affordable repetition to close the measured gap, don't build the cache. In particular, never equate two positions solely because their pieces occupy the same squares.

## Reproduce

Follow-up: [exact-state repeat census](DUPRE_REPEAT_CENSUS.md). The offensive and defensive trees did not contain enough reusable work at these depths to justify a score cache.

From the game root, use a fresh directory per run and run serially:

```sh
python3 -B tools/run_dupre_pv_order.py --godot "/path/to/Godot" --out /tmp/sibling-pairs --sibling-first
python3 -B tools/run_dupre_m4.py --godot "/path/to/Godot" --out /tmp/sibling-exam --distance --sibling-first
```

The first command runs exact-depth pairs and three alternating seven-second pairs per target. The second runs the frozen seven-board gameplay exam, oracle and interruption checks, and independent grading. All M4 follow-ups and shallower controls inherit the same saved arm. Neither previous-line ordering nor the transition profiler is combined with this experiment.

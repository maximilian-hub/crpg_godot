# M5: does searching last iteration's best line first buy another ply?

**Scope:** offline challenger only. Both arms use the same distance scoring, tactical ordering, authoritative primary actions, RNG and secondary-choice policy. The experimental arm, at a new iteration, moves the preceding *completed* line's next action to the front of the current legal list. It follows the hint only while the entire prefix matches. The rest of the list stays in its original order. Matching includes piece ID, action kind, endpoints and path. No action, prior score, cutoff or partial line is imported from another search.

## Results at the same completed depth

| Position | Depth and chosen move (both orders) | Primary transitions, tactical → hint first | Time, tactical → hint first | Hints actually moved |
|---|---|---:|---:|---:|
| Cannon 158: before the threat | 4, Ba6 | 19,441 → 19,441 | 26.71 → 24.78 s | 0 of 6 |
| Wraith 42: save the queen | 3, Qxg4 | 3,989 → 3,989 | 6.19 → 6.23 s | 0 of 3 |
| Cannon: after Ba6 Qb8 | 4, Bc8 | 5,941 → 3,355 | 6.23 → 3.45 s | 3 of 6 |

Counts are cumulative, including earlier iterations. Values agree at **every completed depth**; the Qb8 score is still −999,996 (resist longer, not escape). For both main roots the shallower choice really was searched first already, and it isn't the move we need at the next depth. The hint cannot promote a defense that was not on the previous line. The follow-up is a useful contrast: the newly prioritized defense cuts work by **43.5%**. This is one uncapped pair per position on a headless Mac; time differences at identical work are not speedups.

## Under the seven-second clock

- **Cannon:** both orders selected Bxe4 in 3/3, not Ba6. The independent graded position has a refutation to Bxe4.
- **Wraith:** the ordinary tactical order completed the queen rescue in 1/3, the hinted order in 0/3. Every depth-two result gave away the queen; every completed depth-three result saved it. Three samples and identical work through depth three do not establish a hint-induced slowdown, but they decisively do not demonstrate reliable rescue.

**Decision: no rollout.** Keep the hint reproducible offline, not as the new default. No policy, rule, mobile/desktop setting or production code changed. [Paired measurements](dupre_pv_order_results.json) include completed depth, value, native root, work, elapsed time, actual hint promotions and audited outcomes. Do not equate proving Bc8 faster with spotting Ba6 a turn earlier.

Next: instrument the unmodified search at matched depth on Cannon 158 and Wraith 42. On the baseline Cannon run, generating/classifying/ordering moves consumed 26% and evaluating leaves 17%; on Wraith these were 22% and 23%. The remainder is **not** measured resolver time. Separate descriptor conversion, legal validation, state copying, applying/settling actions (including secondary choices), and traversal overhead. Check profiler overhead and exact work first. Fund one optimization only if its measured share could materially lower time to the correct move.

## Reproduce

Follow-up: [matched-depth transition profile](DUPRE_TRANSITION_COST.md), including instrumentation overhead and the next experiment selected.

Run from the game root, serially, with a fresh directory for each command:

```sh
python3 -B tools/run_dupre_depth_exam.py --godot "/path/to/Godot" --stage checks --out /tmp/pv-oracle --distance --pv-first
python3 -B tools/run_dupre_pv_order.py --godot "/path/to/Godot" --out /tmp/pv-pairs
```

The first command compares all exact root scores with exhaustive minimax on small boards, checks ordinary alpha-beta windows, legal path replay, active-side retention, reactions, forced passes, draw/win/loss ordering, interruptions, invalid resolution, and unchanged input state. It also checks that a hint with a different path isn't substituted and that an absent hint doesn't change the list. The second runs three uncapped pairs and twelve seven-second decisions, alternating arm order. It grades the timed Cannon and Wraith actions against independently audited native actions on the identical frozen positions; an unrecognized action is explicitly ungraded. This is a targeted experiment, not a new run of the full planning exam or a rendered/mobile benchmark.

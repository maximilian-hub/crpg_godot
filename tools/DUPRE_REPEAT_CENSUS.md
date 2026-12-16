# M5: is there enough repeated search to justify a transposition table?

Offline diagnostic, **no score reuse**. The sibling-first challenger still explores every node it would ordinarily explore. Inputs are the frozen Cannon 158 (depth four), Wraith 42 (depth three), and Cannon after Ba6 Qb8 (depth four); no holdouts. Both passes use separate headless processes on the desktop Mac, with reversed board and measurement order.

**Decision: do not build a full-state score cache at the current horizons.** On the two original target positions, virtually all the expensive work happens on distinct states. Making the key cheap or even free does not change that. Revisit at greater depth or if a cheaper, proven rules-equivalence key or broader workload materially changes the opportunity.

| Position | Visited nodes / unique states | Same state, incompatible ply or horizon | Compatible repeats: leaf / internal | Avoidable descendant simulations | Gross time available / cost to encode and look up keys |
|---|---:|---:|---:|---:|---:|
| Cannon, Ba6 | 9,952 / 9,250 | 655 | 47 / 0 | 0 of 9,948 | 3.5 ms / 1,056 ms |
| Wraith, Qxg4 | 4,535 / 4,322 | 203 | 6 / 4 | 4 of 4,532 | 10.0 ms / 932 ms |
| After Qb8, Bc8 | 7,261 / 5,817 | 969 | 446 / 29 | 289 of 7,257 | 343 ms / 799 ms |

Counts include iterative deepening, not just the final level. In these particular runs, every compatible repeat had a usable earlier score or bound. On Qb8, the 475 compatible repeats are only **186 non-overlapping** hits: 166 leaves and 20 internal visits. The ~343 ms is a generous estimate of work a zero-cost lookup could avoid on this observed trace, not an achieved saving. Full keys retained 27.0 / 19.8 / 17.8 MiB of unique byte payload for the respective cases, excluding dictionary and allocator overhead. This reference implementation measures a reliable key, not the fastest possible one.

All **18 runs** reproduced the frozen choices, exact scores and work; both passes reproduced identical counts. Median uninstrumented search times were 11.39 / 7.05 / 6.88 seconds. Reported gross body times and directly metered key-plus-lookup times are medians of two observations, not differences between noisy end-to-end times. Timings are headless, not frame measurements. Tests passed: 133 field/identity checks and four bound/interval-analysis tests. [Machine-readable results, raw phase totals and final-root work](dupre_repeat_results.json).

## What qualifies as reusable

The observer encodes full typed state values, not board appearance, the game recording's position export, or a short hash. It includes the actor, full last move, HP, cooldowns, stun, move history flags, grants and custom piece state, ordered piece/effect/entity lists, all identity and sequence counters, 64-bit RNG streams, global turn and forced-pass state, battle outcome, pending choices/reaction queue and resolution state. Binary dictionary keys use equality on the entire buffer. Derived core indexes, analysis caches and performance counters are deliberately excluded. Array and dictionary insertion order are preserved; this is strict identity, not a proof that all distinguishable states always play differently.

Within a single decision the root perspective, rules, evaluator, secondary-choice policy and other search settings are fixed. We require equal remaining depth **and** equal root ply (terminal distance); differing contexts are reported separately. This offline challenger does not consult external repetition/opening history. No implication for a cross-match cache, another evaluator, or a hypothetical future history-sensitive rule. For the frozen positions the core's square/ID maps are derived from its ordered primary records. This diagnostic is not a general runtime key contract.

For each completed visit the observer records its original alpha-beta window and result. Offline analysis distinguishes an exact score from an upper or lower bound; leaf evaluations are exact even outside a narrow window. A repeat counts as usable only if earlier completed evidence is exact or already closes the *new* window. A wide-window repeat of a weak bound is not a saved subtree. Every counted hit is still searched in the real experiment.

Savings are the union of outermost repeated depth-first intervals, not a sum of all descendant hits. A state is identified **after** the incoming action has resolved; a repeated leaf saves its evaluation, not its parent's simulation. Timings come from the corresponding node in a separate no-key trace with identical work. They approximate an optimistic gross opportunity on this particular traversal, not a speedup: no capacity limits, preserved witnesses/principal lines or changed traversal are modeled. Repeated non-compatible states can still give ordering hints; they do not supply the exact-depth score being tested.

## Where to look instead

In Cannon's final depth-four iteration, **7,675 of 8,889 transitions (86.3%)** went into three distinct root branches: Bxe4 (3,152, exact forced loss), h6–h5 (1,526, upper bound), and Ba6 (2,997, exact best). None of those simulation counts can be reduced by remembering a previously completed subtree in this trace. Wraith is different: its most expensive root took only 169 of the final iteration's 4,264 transitions.

Next test an **offline root-order ceiling** before building another heuristic. In a clearly labeled diagnostic give the fully audited best root *first* as an ordering hint; don't supply its value, prune any legal move, or count it as a prediction. Measure how much work a strong incumbent actually saves versus the unassisted sibling challenger on all three boards. This is not the previous-line-first test: the shallower result can be wrong. If even knowing the right first move doesn't buy enough, stop tuning root ordering. If the benefit is large, then test whether a cheap, unassisted root order can recover a useful share without weakening the timed safety controls. The offered-answer arm would never ship.

## Reproduce

Follow-up: the [root-order ceiling](DUPRE_ROOT_ORDER_CEILING.md) measured the
offered-answer experiment. Its biggest gain was on the already-understood
Qb8 follow-up, not the original Cannon decision.

```sh
python3 -B tools/test_dupre_repeat_analysis.py
"/path/to/Godot" --headless --path . --script res://tools/test_dupre_repeat_identity.gd
python3 -B tools/study_dupre_repeats.py --godot "/path/to/Godot" --out /tmp/dupre-repeat-new
```

Use a fresh output directory; run serially. Each board gets an uninstrumented decision, a node timing trace without keys, and a full keyed trace, twice. Checks compare every iteration's score/line, nodes, leaves, resolutions and cutoffs, root bounds, vetoes and visited root order; the depth exam legally replays the lines and checks root/RNG immutability. Per-visit traces and measured key sizes/times are retained in the output directory. Schema mutation tests deliberately fail on unaccounted fields; interval and bound tests include an incompatible window and an overlapping repeated descendant.

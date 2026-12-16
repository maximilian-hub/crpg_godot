# What if Dupre tried the right move first?

This is a hindsight diagnostic of the **offline depth challenger**, not a new sandbox brain. On three frozen decisions we gave it one advantage: the identity of the best root move from a previous completed search. No score, opposing reply, continuation, or pre-evaluated child was supplied. The question is how much cheaper it is to **prove** that move when it is tried first, not whether a real AI can predict it.

| Position | Target | Normal rank | Simulations: normal → offered first | Median time to target depth | Seven-second proofs of target |
|---|---|---:|---:|---:|---:|
| Cannon 158, avoid the trap | Ba6, depth 4 | 10 of 14 | 9,948 → 9,057 (−9.0%) | 7.95 → 7.44 s | 0/3 → 0/3 |
| Wraith 42, save the queen | Qxg4, depth 3 | 4 of 69 | 4,532 → 4,471 (−1.3%) | 5.62 → 5.28 s | 1/3 → 3/3 |
| After Ba6 Qb8, resist the kill | Bc8, depth 4 | 49 of 55 | 7,257 → 4,112 (−43.3%) | 5.82 → 3.46 s | 2/3 → 3/3 |

Counts include all iterative-deepening iterations. Both arms got the same exact values at every completed common depth. On Cannon the depth-four witness was **not** best at the shallower depths: even the assisted search chose Bxe4 at depths one, two and three. Offering Ba6 actually increased the cost of getting through those three iterations, from 1,059 to 1,181 transitions. On Wraith, offering Qxg4 didn't change the first two iterations' choice of Bxe1 either. Seeing a defense early is not the same as understanding why the alternatives fail.

The large follow-up gain is real but narrow: Bc8 is 49th in the tactical order, and the unassisted challenger already chooses it at depths two and three. At depth four it delays a forced loss; it does not save the game. The previous-line experiment already tested using a shallower answer without hindsight. Neither result justifies a hard-coded move, a root bonus, or accepting a partial principal line.

Both orders **played** Bc8 in all three timed trials on that follow-up position; only the proof depth differed. Wraith saved her queen in all three assisted trials versus one unassisted. Its stable work difference was just 61 simulations, and the two unassisted misses did less work in seven seconds than either uncapped run did in under six. That timed result matters for these trials, not as evidence of a reliable strength gain. These were repeated decisions, not independent games or a claim about other machines.

**Decision: park root-only ordering.** A stronger incumbent cannot eliminate the need to disprove the alternatives. The more promising question is whether we need a full fourth ply merely to see the opponent take the king. Test unassisted depth three with a narrowly scoped leaf check: if the actual next actor has a plausible immediate winning action, match and resolve it authoritatively; change the evaluation only on a witnessed terminal win. Do not interpret a missed candidate, nonlethal hit or exhausted clock as safety. Treat this as a different evaluator/horizon, **not** an exact depth-four result. Benchmark the added per-leaf cost (including misses), king-HP damage that does not kill, special abilities, and unchanged quiet positions. Compare it with ordinary depth three, completed depth four and the seven-second safety controls. If it cannot improve the original decision without making the Wraith queen rescue worse, stop. This is not a request for a new Cannon rule or a general rollout.

## Method and limits

Same authoritative positions, sibling-cutoff ordering, cheap evaluator, terminal-distance scoring, RNG and secondary-choice policy in both arms. The assisted arm looks up an **exact** piece/kind/origin/destination/path descriptor in the freshly generated list at the initial state on each iteration. It moves just that occurrence to the front. Other roots keep their relative order; all descendants, fallback, and timeout rules use the ordinary search. Missing or ambiguous offers invalidate the diagnostic. The unassisted fixture contains only the position. This is the headroom for **one particular intervention**, not an upper bound on every possible permutation of the tree.

Two serial matched-depth pairs and three serial seven-second pairs per board, reversing arm order between repetitions. The timed runs all attempt depth four. For Wraith we credit a depth-three proof from the completed iterations even when depth four times out. Choosing the same action on a shallower iteration or as fallback does not count as proof. Every published principal line is replayed; the input state and RNG are checked for mutation. A poisoned-capture control verifies that the search can overrule a bad offer; additional controls reject a different path and interrupt before and after a completed iteration. Not a blind gameplay test, a frame-pacing measurement or a mobile benchmark.

## Reproduce

Follow-up: [selective terminal leaf](DUPRE_TERMINAL_LEAF.md). It finds Ba6 unassisted under the clock but fails the Wraith queen-safety gate.

From the game root, run serially into a fresh directory:

```sh
python3 -B tools/study_dupre_root_ceiling.py --godot "/path/to/Godot" --out /tmp/dupre-root-ceiling-new
```

The output directory retains raw roots/bounds, work and lines per decision. The [scorecard](dupre_root_ceiling_results.json) contains the frozen identities, scores, descriptor ranks, matched and timed decisions, proof times, and selected-versus-proved totals. The [earlier census](DUPRE_REPEAT_CENSUS.md) explains why these three positions were chosen.

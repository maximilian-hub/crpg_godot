# Choosing the right promotion

[Active work](current.md) · [Pilot implementation](../../tools/dupre_promotion_probe.gd) · [Recorded moves, proofs and timings](../../tools/dupre_promotion_results.json)

**Keep the experiment offline.** The challenger used the knight and won on the returned turn in six of six timed attempts. The reference missed all six. These are three repetitions of one idea in each color. Live Dupré still promotes to a queen.

## What changed on the board

White can push b7 to b8 against a stunned king on a6. The opponent has to pass. A queen on b8 cannot reach a6 in one move. A knight can. The reference promoted to a queen and played Qb4. In the mirrored position it moved the king, then promoted to a queen. The trial chose **b8=N, Nxa6** as White and **b1=N, Nxa3** as Black. Each second move came from a fresh CPU decision after the first move had been executed. The search forecast was withheld from that decision.

The [independent rules check](../../tools/dupre_promotion_oracle.gd) enumerated the four legal primary moves on each of six small boards. Resolving the four options on each pawn move gave 42 first decisions including their choices, followed by 550 legal continuations. Only the knight wins immediately on the returned turn in the first pair. In the second pair a rook and queen both win. In the third pair **every promotion loses** to the enemy rook. Two king moves survive in each color. The trial found the safe escape each time.

## Measured cost

Each entry is the median time in milliseconds for the initial CPU decision across three seven-second trials on the same board. The two work columns count deterministic resolutions through three completed plies. Each explicitly searched option costs one additional resolution without consuming a ply. A policy default in the reference is part of the primary resolution.

| Board | Reference ms | Trial ms | Reference work | Trial work |
|---|---:|---:|---:|---:|
| Knight win, White | 188 | 272 | 180 | 314 |
| Knight win, Black | 136 | 254 | 178 | 321 |
| Queen or rook, White | 134 | 227 | 131 | 259 |
| Queen or rook, Black | 186 | 364 | 151 | 279 |
| Escape, White | 137 | 158 | 123 | 152 |
| Escape, Black | 175 | 221 | 120 | 138 |

The eight mirrored controls went from 18/24 to 24/24 timed successes. They include the two Quarterly knight grants. The corrected pawn race kept c7 and the independent four-ply proof of first promotion. Both immediate wins were preserved. Every timed Italian and gambit decision matched its paired reference and survived the immediate replies. The ordinary opening tests demonstrate neither strategic superiority nor a speedup.

At 840 resolutions, branches that never encountered a promotion matched the reference on every non-timing search field. Both openings used the full clock. Relative throughput on the six timed opening pairs ranged from 0.91× to 1.25×. The White grant took 1,366 ms versus 962 ms despite identical work. The Black grant took 747 ms versus 839 ms. Investigate on a larger sample before rollout. The largest primary overrun was 10.735 ms.

**Cannon 44** exposes avoidable work. With [early return](immediate-wins.md) disabled, the trials spent 297, 80 and 315 resolutions on later choices after already seeing Rxe1 win. Each version completed four plies once in three runs. Both always played Rxe1. Test the interaction with early return separately.

## Scope and safeguards

- The trial branches when a primary pawn move actually requests promotion for its mover. It compares options from the prompt owner’s perspective. Passing, keeping the turn and ending the battle all come from the core. Earlier decisions and their selected pieces remain available if the next iteration runs out of time. Other prompts, including promotions nested inside abilities or releases, retain the existing policy.
- The offline CPU binds the option to one thought. It checks the board revision, side, pawn identity, full route, active brain, pending request and legal options. Default CPU behavior remains available for unrelated requests. The model gives a promoted piece a fresh identity. The follow-up uses that new identity. Each decision needs a fresh ladder because work counters, vetoes and deadlines belong to a single search.
- [Native checks](../../tools/test_dupre_promotions.gd) compare exact and pruned searches against 6,254 exhaustive transitions, including 28 opponent prompts and reversed option order. They exercise interrupted work, stale actions, cancellation while awaiting promotion, other brains and a last-rank capture ending the game before promotion. All 527 checks passed.

## Reproduction

Godot 4.5.2 headless on an Intel Mac. The [runner](../../tools/run_dupre_promotions.py) uses packed development positions and records input hashes, two matched 840-resolution repeats and three timed repeats, rotating board and arm order. The [grader](../../tools/grade_dupre_promotions.py) checks all 130 primary decisions and requests 60 fresh retained turns. Native route, selected option, settled model and replay must agree. Run from the project root with a fresh output directory.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_promotions.py --godot "$GODOT" --out "$out/run"
python3 -B tools/grade_dupre_promotions.py --godot "$GODOT" --out "$out/run" --report "$out/report"
"$GODOT" --headless --path . --log-file "$out/controls.log" --script res://tools/test_dupre_promotions.gd -- "$out/run/panel.json"
python3 -B tools/test_dupre_promotions.py
```

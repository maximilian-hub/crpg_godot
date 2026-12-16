# Can three plies plus a verified king kill avoid Cannon's trap?

**Yes on Cannon; no rollout.** The unassisted challenger found Ba6 in all three seven-second trials. On Wraith the same change lost the queen in all three trials and still chose the sacrifice without a clock. These were repeated decisions on frozen boards, not independent games. Nothing changed in sandbox Dupre.

| Position | Ordinary depth 3 | Depth 3 + king-kill check | Ordinary depth 4 |
|---|---|---|---|
| Cannon 158 | Bxe4, 1,059 transitions, 0.91 s | **Ba6**, 2,310, 2.77 s | Ba6, 9,948, 18.85 s |
| Wraith 42 | **Qxg4**, 4,532, 6.56 s | Bxe1, 6,353, 13.65 s | Bxe1, 16,876, 24.56 s |
| After Ba6 Qb8 | Bc8, 995, 1.96 s | **Bc8**, 1,420, 1.78 s | Bc8, 7,257, 10.25 s |

One uncapped serial run per cell; counts include earlier iterations and every speculative action used by the new check. Time is elapsed headless search, excluding startup, fixture import and grading. Compare counts first: on Cannon the selective search needed **77% fewer transitions than full depth four**, not fewer than depth three. The Qb8 timings also illustrate why counts and single-run wall times aren't interchangeable.

At seven seconds, ordinary depth three chose Ba6 **0/3**, selective **3/3** (2.29–2.47 seconds). The cheap evaluator values the tempting Bxe4 at −140 in ordinary depth three; with the terminal leaf, its exact root score becomes −999,996, a loss in four primary actions in the modeled tree. The selected Ba6 scored −190, *not* the full depth-four score of −210. It is the previously independently audited defense, not proof that every possible human response is harmless. The unprompted line expected the queen to **take** on a6, not play Qb8. In a fresh seven-second decision after the Qb8 challenge, it found Bc8 and reproduced the four-action forced-loss line: it can resist the immediate kill, not escape indefinitely.

Wraith saved the queen **1/3 → 0/3** in the paired seven-second trials. Every selective trial timed out at depth two; none published an unfinished depth-three score. More CPU time alone wouldn't make this variant pass the existing safety gate. We replayed both choices independently with an open search window after the blind-to-answer decisions, so an alpha-beta upper bound isn't being mistaken for a tie:

| Exact value from Wraith's perspective (higher is better) | Save queen, Qxg4 | Hit king, Bxe1 |
|---|---:|---:|
| Ordinary depth 3 | **−170** | −180 |
| Selective depth 3 | −180 | −180 |
| Full depth 4 | −290 | **−260** |

With the selective evaluator the stable order breaks a genuine tie in favor of the bishop. At full depth four the evaluator **actively prefers** the sacrifice. Neither ordering nor a larger time budget explains both. The depth-four lines also feature promotion, so this does not establish that one king-HP weight should be reduced. Next: break those exact lines into king HP, material and promotions; compare with a move that *should* sacrifice material to win. Look for a reusable distinction before changing weights. Keep the Cannon result as a regression target and the challenger offline.

Both arms retained the two immediate wins, Quarterly's independently graded survival through mortar impact, and promotion-first in the corrected race (one timed decision each). Both stayed at depth two in Cannon 34; no new delayed-shot plan. The synthetic controls passed: ordinary and ability wins (Spike Burst and Charge), nonlethal damage, quiet misses, root perspective, time/work cancellation, failed resolution, input/RNG preservation and a small independent exhaustive selective-horizon comparison.

## What was actually tested

The first two iterations, sibling ordering, root fallback, cheap static score, terminal-distance scale, and modeled secondary choices are unchanged. At a *nonterminal* depth-three leaf, inspect the actual side to move. Use Dupre's existing eligible-hit heuristic plus core geometry/ability targets as a screen. On a hit, enumerate current native legal actions, retaining piece, kind and full path, and resolve a plausible kill through the ordinary pure backend. Only a settled win for **that actor** changes the score. Include the winning primary action in the replayable line and charge it to the same time/work budget. A draw, nonlethal hit or miss supplies no bonus or safety proof. An invalid or interrupted resolution discards the unfinished iteration. There is no hindsight input or fourth-ply material search.

This isn't exhaustive lethal detection: the heuristic covers direct ordinary hits and plausible Spike Burst/Charge targets, not every delayed effect, reaction, ranged mechanism or alternate landing of a multi-square target. It does not prove the absence of a win. All legal primary moves are still available in the ordinary three plies. The result at a completed depth is exact for **this selective evaluator** and fixed rules RNG/choice policy; it is not full depth-four minimax.

| Uncapped selective run | Nonterminal leaves screened | Legal lists / extra resolutions / wins | Time in winning checks | Time in misses, including cheap early exits |
|---|---:|---:|---:|---:|
| Cannon | 1,158 | 857 / 857 / 857 | 1.38 s | 53 ms |
| Wraith | 4,090 | 1,793 / 1,793 / 1,793 | 3.89 s | 855 ms |
| Qb8 | 431 | 425 / 425 / 425 | 0.70 s | 1.4 ms |

Per-leaf times include screening, generation if necessary, and confirmation, not ordinary static scoring. Repeated leaves in different branches are counted separately. No trees were pooled or run in parallel.

## Reproduce

Follow-up: the [queen-trade audit](DUPRE_QUEEN_TRADE.md) separates HP, material and promotion and checks whether the opponent can actually avoid the kill.

From the game root, run serially with a fresh output directory:

```sh
"/path/to/Godot" --headless --path . --script res://tools/test_dupre_terminal_leaf.gd
python3 -B tools/study_dupre_terminal_leaf.py --godot "/path/to/Godot" --out /tmp/dupre-terminal-leaf-new
```

The [scorecard](dupre_terminal_leaf_results.json) keeps per-decision native lines, timings, extension counts and grades. Historical grades are joined by pinned position and full native action; an unknown choice is ungraded, not automatically safe. No mobile/rendered timing, new blind matches or human-strength claim.

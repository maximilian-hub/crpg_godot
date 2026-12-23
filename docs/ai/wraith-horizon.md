# Dupré • Escaping the second Wraith activation

[Roadmap](../../AI_ROADMAP.md) · [Current phase](current.md#wraith) · [Worker baseline](wraith-worker.md) · [Results](../../tools/dupre_native/wraith/horizon/checks.json) · [Tests](../../tools/test_dupre_wraith_horizon.py) · 22 December 2026

**Completed offline · 3d.3e.3b.2c**  
**Next · 3d.3e.3c.1 · Worker checks and timing on the earlier kings**

On a new eight-action trap, the five-ply player took a free knight and lost. An offline estimate of the hunted king's escape time found the defense at depth two. That player survived in both colors when asked to choose afresh each turn. Keep the estimate as a candidate for timed comparison. The signed preview, regular Dupré and game rules are unchanged.

## Why the first move matters

Black has one HP, a king on h8 and a pawn on a7. White has a Wraith King on e1 and a knight on b6. In the [longer trap](../../tools/dupre_wraith_horizon.py), a Wraith on h5 is chasing Black's king. There are cursed marks on g7, f7 and f6. The Wraith advances after White's first and fourth actions. A mark can give it another step immediately.

**1…axb6 loses.** After taking the knight Black has only three king moves left. The Wraith can reach every escape square in time. White can win simply by shuffling the king between e1 and d1. In each color Godot tried every legal continuation after the capture against that shuffle. Of 153 paths, 15 ended when the king stepped onto the Wraith and 138 ended on action eight.

**1…Kg8 or 1…Kg7 survives.** One route against the shuffle is h8 → g8 → f8 → e8 → d8. The [independent proof](../../tools/dupre_native/wraith/horizon/proof.gd) also allowed the opponent to choose every possible reply. Exactly two of six first moves permit survival through the hit. The White counterpart starts on h1. The opposing king shuffle is a demonstration of the loss, while the defensive proof allows other opponents' moves.

The same capture survives through action seven. Removing the marks or delaying the first activation by one round also saves it through action eight. In a shorter trap, a Wraith on h7 uses just the g7 mark on action six. Moving the activation one round earlier makes the capture lose sooner. Removing that mark lets the king escape after taking the knight.

## How early does each search find a defense?

A ply counts one primary action. One unit of work pays for a primary or an answer, including earlier iterations and extra win checks. The table gives the **first completed iteration** choosing a safe defense. The cost is cumulative through that iteration. Partial comparisons can change a move between iterations.

| Threat and defender | Plain search, plies | Extra win check, plies | Work with extra check | With estimate, plies | Work with estimate |
|---|---:|---:|---:|---:|---:|
| Action six, White | 6 | 5 | 2,231 | 1 | 6 |
| Action six, Black | 6 | 5 | 1,304 | 1 | 6 |
| Action eight, White | 8 | 7 | 21,164 | 2 | 32 |
| Action eight, Black | 8 | 7 | 16,256 | 2 | 32 |

The figures use the [later move order](wraith-limits.md#start-only-after-two-completed-plies). With the original ordering only the first work figure changes, to 2,233. Both five-ply builds missed the second activation. We lifted the cap to eight only in disposable diagnostic builds on small positions. With the extra win check disabled, search needed the full six or eight plies. With it enabled, the last opponent action was visible one ply earlier. Both methods agreed with Godot on every first move at the tested horizon.

At 840 resolutions **per decision**, the later order alone lost all four traps against the shuffle. Adding the 50-point estimate saved all four. On the long White defense the new search completed 4, 3, 3 and 4 plies and walked h1 → g2 → f3 → e4 → d5. The previous player finished five plies on each decision and lost. This shows why depth alone is a poor measure of useful play. Neither the early preference nor survival through the hit proves the rest of the game.

## What the estimate buys and misses

The [isolated scoring patch](../../tools/dupre_native/wraith/horizon/urgency.patch) counts how many walks the one-HP king has before the next activation. It expands the king's possible squares on an empty board and the Wraith's reach through connected marks. If every destination is in reach, it charges the value of one HP, 50 points. It does not extend the line, change legal actions, prune a move or claim a terminal score. On the long trap the first activation must enter the search before the estimate sees the danger.

The estimate ignores blockers and stuns, skips longer or special movement cases and assumes the marks and source survive. An attack on the source, a replacement summon or another projectile could change the outcome. The [Godot replay](../../tools/dupre_native/wraith/horizon/lines.gd) independently counted the turns and walked real projectile routes for the possible destinations. Across the search variants it matched 3,294 forecasts covering 9,572 actions.

| Earlier panel, later move order | Losing limits out of 2,483 | Previously losing limits saved | New losses |
|---|---:|---:|---:|
| Existing evaluation | 1,289 | — | — |
| 50-point estimate | 530 | 759 | 0 |
| 100-point estimate | 310 | 993 | 14 |

The 50-point estimate closed the Slime failures at 10–32 for both colors. On the reflected Slime boards it still lost at 0–9. The earlier 134 positions kept all completed first choices and all 34 available direct wins. At 840 units all still passed the earlier short survival test. A separate sample of 240 limits around iteration boundaries on the new boards saved 84 with no new losses. Repeated limits on related positions cannot establish a win rate.

**Retain the queen and rook counterexamples.** Replacing the knight with a stunned queen isolates the larger material reward. The 50-point estimate still takes it and loses on both eight-action boards. Doubling the penalty saves those cases but introduces 14 losses on the earlier Black rook trap. There Black first chooses Kg8, where the rook can cut off the escape. The safe move is Kg7. The original sweep stopped at 235 on this board because the baseline already completed depth three at 234. The stronger penalty needs 252 units.

**Extending the sweep revealed another 16 losses.** We checked 107 additional limits across eight boards through one unit past the slowest relevant iteration. The 50-point version introduced no losses. With the 100-point version Black still chose Kg8 through 251, for 30 new losses in total at 222–251. Keep that variant out of the rollout. A future experiment could examine the opponent's ability to cover escape squares and the cheapness of checking a specific threat before increasing the weight again.

## Cost at five plies

Across the four knight traps the 50-point estimate increased work from 4,780 to 8,257 resolutions, about 73%. On Wraith 43, Fork 14 and Wraith 42 combined, work changed from 623,027 to 623,018. The two expensive retained-turn controls stayed at 17,816,961 combined and are excluded from the timings.

| Sum over each panel, milliseconds | Original search | With estimate | Original process CPU | With estimate |
|---|---:|---:|---:|---:|
| Four traps, first batch | 3.73 | 6.63 | 8.80 | 11.75 |
| Four traps, repeat | 3.69 | 6.15 | 8.52 | 10.96 |
| Three recorded positions, first batch | 1,020 | 1,017 | 752 | 821 |
| Three recorded positions, repeat | 655 | 686 | 660 | 693 |

Each [batch](../../tools/dupre_native/wraith/horizon/timings.json) and [repeat](../../tools/dupre_native/wraith/horizon/repeat.json) used all six orders of the three builds and reversed position order on alternate runs. These are medians after warmup on the Intel Mac. Each trap panel was repeated 12 times per process and normalized. Search time uses the internal elapsed clock. Process CPU also includes startup, decoding and serialization. CPU cost increased about 5–9% on the recorded panel. Elapsed results varied. Keep the original evaluation available for the seven-second worker comparison.

## Reproduce

Use a completed [worker run](wraith-worker.md#reproduce) for its verified public inputs and independent safety records. The [runner](../../tools/run_dupre_wraith_horizon.py) rebuilds the engines, checks full root scores against bounds, replays fresh decisions and compares both scoring experiments with address and undefined-behavior sanitizer builds on the new cases and refusal controls. Fresh timing observations are stored separately.

```sh
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_horizon.py --godot "$GODOT" --worker "$WORKER_RUN" --out "$work/trial"
PYTHONPATH=tools python3 -B -m unittest test_dupre_wraith_horizon
```

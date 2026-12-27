# Dupré • When the obvious threat beats the last good reply

[Roadmap](../../AI_ROADMAP.md) · [Previous comparison](deeper-order.md) · [Protocol](../../tools/dupre_native/deeper/tactics/protocol.json) · [Tests](../../tools/test_dupre_search_trial.py) · 23 December 2026

**3d.3f.3b · Offline search experiment**

## Why Wraith 42 slowed down

The [first ordering trial](deeper-order.md) finished seven plies on four additional middlegames. It also lost a full ply on one tactical board. On Wraith 42 the previous search needed 2.96 million simulated actions to finish seven. Trying a reply that worked on a similar move, then adding principal variation search, pushed that to 8.48 million. Both often chose a useful reply.

The [diagnostic](../../tools/probe_dupre_reply_cost.py) limits use of the earlier reply to the last few decisions. With only one ply left, using it spared 15 million ranking operations and cost only 3,594 extra resolutions. Extending the same rule to **two plies left** cost 2.32 million additional resolutions. Of 119,444 legal hints tried at that distance, 119,211 worked. The successful ones cost 4,394,710 resolutions in their subtrees, against only 982 for failures. A successful proof can be expensive. When a new attack can end the game immediately, proving that an older move is sufficient can require examining an entire list of enemy replies.

| Use the hint when this many plies or fewer remain | Wraith 42 total work at seven |
|---|---:|
| Never | 2,904,405 |
| One | 2,907,999 |
| Two | 5,232,726 |
| Three | 5,479,718 |
| Four | 7,482,383 |
| Five | 7,666,246 |
| Six | 8,476,792 |

These are [inclusive costs](../../tools/dupre_native/deeper/tactics/layers.json) with the same narrow probes. Descendant work overlaps between distances. On Gambit even the three-ply option reduced work from 7.56 million to 5.20 million. A general limit on distance would give back some of those gains.

## Two changes to test

- The [threat check](../../tools/dupre_native/deeper/tactics/alert.patch) uses the existing conservative test for a possible win by the player to move. If at least two plies remain and the test fires, use the ordinary tactical move order before trying a remembered defense. Only the resolver can award a win. The final ply keeps its cheap shortcut.
- [History](../../tools/dupre_native/deeper/tactics/history.patch) rewards moves that refuted alternatives in this search. Earlier misses get a small penalty. The weight scales with the square of remaining depth. Scores saturate. This 32 KiB table is local to the decision and breaks internal ordering ties only. Different pieces and paths may share a preference for the same side, command kind, origin and destination. Each full route still has to be generated or validated. The root order and evaluator stay fixed.

## Equal completed depth

[All results](../../tools/dupre_native/deeper/tactics/work.json) matched the earlier first choices, scores, exact root improvements and refusal boundaries. We checked 193 starts at five and 51 at seven per build, including seven expected refusals each. Godot verified the 163 distinct changed forecasts in 783 actions.

| Resolutions | Previous combined search | Threat check | History | Both |
|---|---:|---:|---:|---:|
| 22 starts at five | 1,785,172 | 1,653,283 | 1,745,677 | 1,615,003 |
| 22 starts at seven | 80,938,230 | 71,163,547 | 74,519,626 | 65,913,135 |
| Six supported middlegames at seven | 37,279,093 | 36,679,341 | 33,531,728 | 32,855,946 |
| Wraith 42 at seven | 8,476,792 | 1,275,811 | 7,389,583 | 1,301,982 |
| [327 earlier public positions](../../tools/dupre_native/deeper/tactics/transfer.json) at five | 35,458,528 | 34,361,868 | 33,786,934 | 32,442,259 |

The threat check alone reduced work on 15 of the 22 seven-ply starts, with seven equal. Together the changes saved work on 20, cost a little more on the White knight bait and tied on Race. Compared with the original search before both ordering studies, total seven-ply work fell 40.0%. On the 327 previously reviewed positions, five-ply work fell 47.0% relative to the original 61,218,217. Of those positions, 264 cost less and 60 more. All five-ply decisions and scores held. Godot replayed 640 distinct changed forecasts in 2,733 actions. These positions are correlated within the same seven games.

## Small interruptions

The [2,483 work cuts](../../tools/dupre_native/deeper/tactics/interrupts.json) exposed a tradeoff. The earlier combined version and the threat check each yielded 490 losing responses. History alone or together with the check brought that to 455. On the White rook trap the first safe comparison arrived 36 resolutions sooner, at 160. On Black it arrived one later, at 207. Stopping at exactly 206 would therefore lose a previously saved defense. Neither regressed against the original search before the ordering studies, which needed 220 and 222 respectively. In the next experiment, test wider windows for the first three plies to limit retry costs on these small trees.

Both timed candidates passed 100 injected clock cuts, 100 work limits and 100 cancellations each. Address and undefined behavior sanitizers covered 35 bounded and 24 open-root searches per candidate. The open comparison checked 186 ties each.

## Seven-second comparison

The [timed runs](../../tools/dupre_native/deeper/tactics/clock.json) used three rotations with identical clocks, ordered tickets and controllers. History alone was an equal-depth diagnostic. No other heavy jobs ran alongside these measurements.

| Measure | Previous combined search | Threat check | Both new changes |
|---|---:|---:|---:|
| Seven plies on 66 starts | 45 | 48 | 50 |
| Seven plies on 18 supported middlegame starts | 12 | 12 | 14 |
| Seven in at least two of three trials | 4/8 | 4/8 | 5/8 |
| Time to six on the 18 middlegame starts | 12.58 s | 12.77 s | 12.24 s |
| Middlegame wait through commit | 100.02 s | 100.92 s | 94.70 s |
| Total wait on 66 starts | 191.92 s | 176.39 s | 169.28 s |
| Median wait on those starts | 876 ms | 862 ms | 729 ms |
| Wraith 42, first move | 6.96 s at six | 1.51–1.71 s at seven | 1.56–1.57 s at seven |

The proposed ordering regained Wraith 42 in every run and finished Bones 24 in two. Italian, Gambit, Wraith 43 and Slime 27 reached seven in every run. Grant 27 still stopped at six and the other two middlegames require additional kings. Wraith 42's *reply* still relied on the partial comparison for d7–a7. Completing the first move sooner provides no new verdict on the queen trade.

Across 531 decisions there were no overruns, no new emergency moves and no failed pursuit defenses. The two known forced-pass exceptions invoked the reserve in each run. The grader reproduced the published results and checked the partial switches. Godot replayed 417 lines and 1,709 actions and tested 977 immediate outcomes in 28 distinct positions.

**Continue offline with both changes.** Compared with the previous combined player in these rotations, total waiting fell 11.8% across the panel and 5.3% on the middlegames. The screen alone added about 0.9 s to the latter. Retain the combined search for further tests, with a correction to the Black interruption boundary before considering play. The [repeat census](deeper-repeats.md) also supports testing a small, strictly verified position cache.

## Reproduce

From the [ordering comparison](deeper-order.md#reproduce) keep the proof and compared directories. Use a new directory per command. The work phase compares generated records with the archived hashes. Supply the original public export for the optional transfer check. Run timing alone.

```sh
python3 -B tools/test_dupre_search_trial.py
python3 -B tools/probe_dupre_reply_cost.py --proof "$work/proof" --comparison "$work/compared" --out "$work/layers"
python3 -B tools/dupre_search_trial.py tactics work --godot "$GODOT" --proof "$work/proof" --previous "$work/compared" --out "$work/tactics"
python3 -B tools/dupre_search_trial.py tactics guard --godot "$GODOT" --proof "$work/proof" --comparison "$work/tactics" --out "$work/safety"
python3 -B tools/dupre_search_trial.py tactics transfer --godot "$GODOT" --proof "$work/proof" --comparison "$work/tactics" --public "$PUBLIC" --out "$work/transfer-tactics"
python3 -B tools/dupre_search_trial.py tactics clock --godot "$GODOT" --proof "$work/proof" --comparison "$work/tactics" --out "$work/clock-tactics"
```

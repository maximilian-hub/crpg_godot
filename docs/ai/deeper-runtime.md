# Dupré • Quicker early comparisons and cheaper simulations

[Roadmap](../../AI_ROADMAP.md) · [Protocol](../../tools/dupre_native/deeper/runtime/protocol.json) · [Measurements](../../tools/dupre_native/deeper/runtime/work.json) · [Tests](../../tools/test_dupre_runtime.py) · 23 December 2026

**3d.3f.3c · Offline**

## Recovering both early defenses

In the [previous comparison](deeper-tactics.md), a fast narrow probe that needed a wider retry delayed the safe response in a Black rook trap. [Keep normal windows for the first three iterations](../../tools/dupre_native/deeper/runtime/early.patch). Beginning with the fourth iteration, continue using the same narrow probes and required full retries. Move history remains active. It learns from a different early tree, so later work can change as well.

| Work at the first safe response | Before ordering studies | Sibling reply only | Narrow probes | Threat and history | Wider first three |
|---|---:|---:|---:|---:|---:|
| Black rook bait | 222 | 159 | 206 | 207 | 162 |
| White rook bait | 220 | 135 | 196 | 160 | 116 |
| Losing stops in all 2,483 deliberately small limits | 530 | 382 | 490 | 455 | 366 |

Against the most recent build the early change recovered 45 interruptions on Black and 44 on White with no new losses. The original sibling-only search was still three actions faster on Black. At seven the 22 starts cost 67,077,355 resolutions instead of 65,913,135, a 1.8% increase. Grant 27 accounted for most of it. Five fell slightly to 1,612,657. Across 193 starts at five and 51 at seven, choices and scores held. Godot checked 14 distinct changed lines in 57 actions.

## What each simulation costs

The [isolated study](../../tools/dupre_native/deeper/runtime/cost.json) ran six cyclic orders of the 22 starts on the Intel Mac. Each line adds one change. The table reports the median of six sums of the native last completed iteration timestamp at a cap of five, before committing the move. The search tree was identical across all six builds.

| Cumulative change | Total for 22 starts | Six middlegames | Batches faster than previous |
|---|---:|---:|---:|
| Wider first three | 1,295 ms | 642 ms | — |
| [Create a second board only when there is a prompt](../../tools/dupre_native/deeper/runtime/continuation.patch) | 1,198 ms | 599 ms | 6/6 |
| [Reuse the move and ranking lists at the same ply](../../tools/dupre_native/deeper/runtime/scratch.patch) | 1,109 ms | 559 ms | 6/6 |
| [Collect high-value targets once per ranking](../../tools/dupre_native/deeper/runtime/targets.patch) | 1,084 ms | 546 ms | 6/6 |
| [Scan the piece list when only move existence matters](../../tools/dupre_native/deeper/runtime/pass.patch) | 1,067 ms | 535 ms | 6/6 |
| [Settle a generated route without re-generating it](../../tools/dupre_native/deeper/runtime/generated.patch) | 966 ms | 494 ms | 5/6 |

The median reduction is 25.4%. One batch of the last build took 1,383 ms, slower than even the first build in that batch. Keep this observation in the distribution. The six-board median fell 23.1%. Worker time, tail latency and the risk of overshooting a clock need a separate check.

## Is a move still checked?

Only two paths use the private entry point. Search either just generated a move on the unchanged parent or explicitly validated a remembered route against it. Replays, win verification and submitted commands use the checked resolver. All prompt selections remain validated. The controller still looks up the selected action on the current live board, including the full path.

In the [validation run](../../tools/dupre_native/deeper/runtime/validation.json), 188 public boards yielded 2,205 legal first actions and 255 pending choices. The [sanitized route test](../../tools/dupre_native/deeper/runtime/routes.cpp) checked that 11,535 altered commands and answers were rejected without mutation. The two paths emitted identical state, legal route and event transcripts. A separate compile forced the generator check back on inside every simulation. The results matched for every complete five- and seven-ply request, including the old refusals. The earlier and faster executables also matched at work limits zero and 840 with the higher ceiling.

The [interruption checks](../../tools/dupre_native/deeper/runtime/interrupts.json) include 100 cancellations, 100 hard work limits and 100 clock stops per variant. All cancellations returned no choice. No late result survived. A separate sanitizer run checked 35 bounded and 24 full-window searches, including 186 tied root scores. The same two forced-pass reactions are still unsupported.

## Older positions

Both new versions produced identical deterministic results on the [327 earlier public positions](../../tools/dupre_native/deeper/runtime/transfer.json) from seven development games. At five the same moves and scores cost 32,435,831 resolutions compared with 61,218,217 in the original preview. This is 47.0% less work. Counts fell on 263, rose on 61 and tied on three. The worst case cost 85% more. Godot replayed 481 different lines in 2,006 actions. These positions are related turns from a small group of games. They check transfer of work savings without using human annotations or claiming a playing strength improvement.

## Seven seconds in Godot

The [three rotated batches](../../tools/dupre_native/deeper/runtime/clock.json) per build used the same controller, seven-ply cap, seven-second ceiling and 50 ms reserve for handing back the move. Values below cover three runs of each first decision through the real board commit.

| Version | At least seven, 66 starts | At least seven, 18 supported middlegames | Median | p95 | Total | Middlegames only |
|---|---:|---:|---:|---:|---:|---:|
| Threat and history | 50 | 14 | 750 ms | 6.96 s | 169.74 s | 95.02 s |
| Wider first three | 50 | 14 | 739 ms | 6.97 s | 168.10 s | 93.40 s |
| Plus all five optimizations | 54 | 15 | 507 ms | 6.97 s | 150.23 s | 79.73 s |

All three variants finished the first six plies in 63 of 66 starts. Race won on the first iteration in the other three. The faster player reached seven on Fork 14 in every run and on Bones 24 three times instead of twice. Grant 27, Mortar 119 and Cannon 34 stopped at six every time. Five of the eight development middlegames reached seven in a majority of runs. Grant missed on time. Debate and Giant remain outside the rules coverage.

Compared with the matched prior build the optimized search saved 11.5% of total waiting and 16.1% on supported middlegames. Time in the native search through ply six on the same 18 middlegame starts fell from 12.41 to 9.40 s. The p95 did not improve. On the fastest build 68.1 million of 179.9 million resolutions on the 66 starts went to unfinished iterations. This is the next opportunity for pacing.

The faster worker still played b4–e1 on Wraith 42 in 1.23–1.24 s. In the ensuing position it finished seven in 5.99–6.13 s, confirming d7–a7 and a score of 220. Previously it picked the same reply from two exact scores in the unfinished seventh iteration. A full iteration gives us a forecast for the follow-up. The queen trade itself remains ungraded.

**Carry the faster build into the next comparison.** Across all 531 actual decisions the 18 known emergency responses remained. There were zero deadline emergencies and no late moves. Both pursuit defenses held in both colors. Godot replayed 356 distinct forecasts in 1,372 actions and checked 977 immediate continuations from 28 positions. None lost a king immediately. The [cache study](deeper-table.md) will measure the cost of remembering a position. The installed preview is unchanged.

## Reproduce

Keep the proof and tactics output from [the previous experiment](deeper-tactics.md#reproduce). Use a new destination for each stage and leave the machine free of other heavy jobs during either timing run.

```sh
python3 -B tools/test_dupre_runtime.py
python3 -B tools/probe_dupre_runtime.py --proof "$work/proof" --comparison "$work/tactics" --out "$work/cost"
python3 -B tools/dupre_search_trial.py runtime work --godot "$GODOT" --proof "$work/proof" --previous "$work/tactics" --out "$work/runtime"
python3 -B tools/check_dupre_runtime.py --proof "$work/proof" --comparison "$work/runtime" --out "$work/routes"
python3 -B tools/dupre_search_trial.py runtime guard --godot "$GODOT" --proof "$work/proof" --comparison "$work/runtime" --out "$work/interruptions"
python3 -B tools/dupre_search_trial.py runtime transfer --godot "$GODOT" --proof "$work/proof" --comparison "$work/runtime" --public "$PUBLIC" --out "$work/transfer-runtime"
python3 -B tools/dupre_search_trial.py runtime clock --godot "$GODOT" --proof "$work/proof" --comparison "$work/runtime" --out "$work/clock-runtime"
```

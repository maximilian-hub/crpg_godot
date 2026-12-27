# Dupré • Reusing a completed position

[Roadmap](../../AI_ROADMAP.md) · [Repeat census](deeper-repeats.md) · [Protocol](../../tools/dupre_native/deeper/table/protocol.json) · 23 December 2026

**3d.3f.3d.2 · Offline**

## What counts as the same question?

The [census](deeper-repeats.md) found repeated work even with a strict state comparison. Here the [worker](../../tools/dupre_native/deeper/table/table.patch) reserves up to 8,192 results inside one decision. Each result includes a copy of the position and a legal continuation with a score. The table uses the board layout to choose a slot, then checks complete equality. Pieces, ordering, grants, stun and ability clocks, actor, history, stored pieces, projectiles, marks and public random state must all agree. An address conflict can discard a useful result. It cannot qualify two different positions for reuse. Remain at the same ply from the root and the same remaining depth. A new decision starts empty.

An exact score can answer the original question. A bound only counts if it already proves the branch cannot matter to the parent. For example, if the search needs at least 50 for this branch to be interesting and the previous visit has an upper bound of 30, another search can be skipped. Nothing interrupted goes in the table. Keep the full list of root results and the direct responses that can veto a move. Skip leaves and wait for 4,096 resolutions before starting the experiment. Test all eligible interior positions and [only those with two or more plies left](../../tools/dupre_native/deeper/table/deeper.patch) separately.

**Decision set before the trial.** Keep the uncached player unless a variant reaches seven on an additional supported middlegame in two of three runs, or lowers the median and saves at least 5% of total waiting on the 22 starts. Compare against the same machine and a fresh rotation. Hits and work savings alone do not qualify the change.

## Counting completed work

All variants chose the same actions and scores at each completed depth in the [controlled runs](../../tools/dupre_native/deeper/table/work.json). There were 193 requests through five and 51 through seven. The same seven refusals occurred at either cap. Godot replayed all 15 new lines in 95 actions. Across the 22 supported starts the savings include changed traversal elsewhere in the tree.

| Eligible interior nodes | At five | At seven | Lookups at seven | Exact returns | Lower cutoffs | Upper cutoffs |
|---|---:|---:|---:|---:|---:|---:|
| None | 1,612,657 | 67,077,355 | — | — | — | — |
| At least one ply left | 1,417,224 | 55,228,300 | 6,929,138 | 90 | 197,628 | 150,042 |
| At least two plies left | 1,493,089 | 57,873,128 | 1,366,124 | 48 | 18,355 | 28,262 |

The wider table saved 17.7% of work at seven. Almost all useful entries were bounds. The narrower table saved 13.7% while doing about one fifth as many lookups. Each reserves 13,565,952 bytes (12.94 MiB) per active search after warmup. This is capacity in addition to the rest of the worker. The [collision tests](../../tools/dupre_native/deeper/table/collisions.cpp) forced the same address and tag on 20 mismatched states per variant, tested the two edges of score cutoffs and cycled through twice the capacity. The [checks](../../tools/dupre_native/deeper/table/validation.json) also covered 321 interrupted searches and cold starts on either side. Eight switches from a previous depth were backed by an exact comparison.

## Earlier games and interruptions

On the [same earlier public positions](../../tools/dupre_native/deeper/table/transfer.json) the 327 five-ply choices and scores held. The starting preview needed 61,218,217 resolutions. The faster uncached player needed 32,435,831. The wider and narrower cache variants took 27,877,359 and 29,543,135 respectively. Versus the starting player, counts rose on 20 boards with the wider table and 29 with the narrower one. Relative to the faster player the incremental aggregate savings were 14.1% and 8.9%. Pure Godot verified 510 lines in 2,149 actions.

The [safety tests](../../tools/dupre_native/deeper/table/interrupts.json) found no change in any of the 2,483 small work limits. All 366 losing cuts remained. As expected, these interruptions came before the cache warmed up. Each variant also passed 100 cancellation, 100 clock and 100 work controls, 35 bounded searches with sanitizers and 24 full-window checks.

## Actual seven-second runs

[Three rotations](../../tools/dupre_native/deeper/table/clock.json) on the Intel Mac. Each row covers 66 first decisions. All three workers finished the first six plies on 63 starts. The other three won on the first iteration.

| Cache | Reached seven | Median | p95 | p99 | Total wait | Supported middlegames |
|---|---:|---:|---:|---:|---:|---:|
| None | 54 | 495 ms | 6.97 s | 6.97 s | 150.20 s | 79.58 s |
| All eligible | 57 | 425 ms | 6.96 s | 6.97 s | 138.41 s | 72.03 s |
| Two or more remaining | 57 | 331 ms | 6.96 s | 6.97 s | 136.56 s | 70.24 s |

Both designs finished seven on Cannon 34 in all three runs. That is a tactical position. The middlegame count stayed at 5/8. Grant 27 and Mortar 119 again reached six. The 531 played decisions included 18 emergency responses on the two known forced-pass positions, zero late moves and zero new emergencies. The pursuit defenses held. Godot replayed 365 forecasts through 1,437 actions and checked 926 immediate outcomes from 27 positions, with no immediate loss.

The median peak resident size of the whole Godot process rose from 196.9 MiB without the cache to 207.0 MiB with the wider table and 209.0 MiB with the narrower one. These measurements include the engine, test harness and allocator. The narrower rule reduces lookups while reserving the same capacity.

**Choose the narrower table for desktop trials.** It reduced median waiting by 33.2%, total waiting by 9.1% and waiting on supported middlegames by 11.7% against the matched uncached engine. It gave the lowest total and median even with a slightly larger search tree than the wider version. The difference in totals between those two was just 1.85 seconds across 66 starts. The [eight tests](../../tools/test_dupre_table.py) preserve this result. Keep the uncached player available for memory comparisons before deciding on mobile. With 49.3 million resolutions still spent on unfinished work, measure [pacing](deeper-pace.md) next.

## Reproduce

Keep the proof and runtime folders from the [previous comparison](deeper-runtime.md#reproduce). Use fresh destinations and run the clock without a concurrent workload.

```sh
python3 -B tools/test_dupre_table.py
python3 -B tools/dupre_search_trial.py table work --godot "$GODOT" --proof "$work/proof" --previous "$work/runtime" --out "$work/table"
python3 -B tools/check_dupre_table.py --proof "$work/proof" --comparison "$work/table" --out "$work/conflicts"
python3 -B tools/dupre_search_trial.py table guard --godot "$GODOT" --proof "$work/proof" --comparison "$work/table" --out "$work/cuts-table"
python3 -B tools/dupre_search_trial.py table transfer --godot "$GODOT" --proof "$work/proof" --comparison "$work/table" --public "$PUBLIC" --out "$work/transfer-table"
python3 -B tools/dupre_search_trial.py table clock --godot "$GODOT" --proof "$work/proof" --comparison "$work/table" --out "$work/clock-table"
```

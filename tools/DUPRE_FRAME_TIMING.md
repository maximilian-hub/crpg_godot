# Dupre frame timing on the Intel MacBook Pro

A saved Necromancer turn reproduced the freeze. In the worst baseline frame, 266 of 270 ms went to deciding which moves counted as forcing. Rejected summons took the expensive classification path and skipped its cooperative checkpoint. At turn entry, a second cost came from the sandbox rebuilding button styles when the thinking signal refreshed the controls.

The patch checks the slice budget between all forcing candidates, reuses the summon rejection predicate instead of scoring placements twice, and preserves existing button styles when their inputs match. Policy preparation now uses the search loop's 3 ms target. The full decision still has a five-second soft budget.

## Rendered measurements

Godot 4.5.2, Vulkan Mobile, Intel Iris 6100, 2560 × 1600 sandbox window. Each column covers three fresh process launches and five additional warm decisions, with the board, side and seed held fixed. Classic used the full starting army with book play disabled. Necromancer used Black to move in saved Minotaur–Necromancer quickloss frame index 10. The sandbox was in manual play with its normal signal handlers. Times below are wall-clock milliseconds.

| Metric | Classic before | Classic after | Necromancer before | Necromancer after |
|---|---:|---:|---:|---:|
| Median entry to first yield | 17.4 | 11.0 | 15.3 | 13.3 |
| Median startup frame gap | 23.6 | 19.1 | 21.8 | 22.5 |
| Median thinking-on signal cost | 6.2 | 2.5 | 5.5 | 2.0 |
| Median longest uninterrupted interval | 19.5 | 18.7 | 190.1 | 32.2 |
| Median longest frame gap | 36.9 | 31.7 | 193.0 | 40.3 |
| Worst observed frame gap | 55 | 79 | 270 | 164 |
| Frames over 16.7 / 33.3 / 50 ms | 1050 / 9 / 2 | 1092 / 11 / 1 | 1095 / 49 / 14 | 1229 / 38 / 10 |
| Frames sampled | 2091 | 2204 | 2290 | 2289 |
| Median decision time | 4319 | 4574 | 5040 | 5026 |
| Median opponent replies examined | 120 | 120 | 19 | 10.5 |
| Decisions using fallback | 0/8 | 0/8 | 8/8 | 8/8 |

Both fixtures selected the same move in all timed trials. Classic's maximum and count above 33 ms increased despite the quicker startup. In its worst patched frame only 19 ms of the 79 ms gap overlapped instrumented AI work. Necromancer traded reply coverage for shorter stalls. Keeping the earlier 10 ms policy threshold with the forcing-loop fix yielded a median 10 replies and 61 frames over 33 ms across eight Necromancer decisions. The 3 ms threshold had the better distribution on that fixture. Comparisons are descriptive. System load varied across launches and some headless verification overlapped rendered trials.

One idle five-second sample had three gaps above 33 ms and a 45 ms maximum. A cold baseline book hit took 53 ms including sandbox signals, and the three patched book hits had a median of 36 ms. All examined zero replies. DisplayServer returned zero for refresh rate. Frame gaps measure the process-frame signal cadence. Actual GPU presentation, animation smoothness by eye, and the transition from a human move's animation into automatic CPU execution need a live playtest.

## Search checks and remaining hotspot

With unlimited time and the same 48-leaf cap, old and new selected identical actions and paths after 48 Classic replies or 32 Necromancer replies (quiescence also consumes leaves). With both limits disabled, both patched scheduling thresholds agreed on all six exact Classic roots and nine exact Necromancer roots, with 120 and 835 replies respectively and zero invalid roots. Full verification chose a Bone Pawn summon on the Necromancer board. The timed fallback chose a bishop move.

The worst patched timed Necromancer frame contained 160 ms of reply search. A separate uncapped headless trace localized a comparable 189 ms interval to quiescence, including 179 ms classifying actions. The next experiment should put checkpoints between those classifications and compare completed work under the wall-clock budget. The 3 ms cooperative target permits longer individual operations.

## Reproducing a trace

From the project root, use the Godot executable for the intended test device.

```sh
godot --path . --log-file /tmp/dupre.log tests/sandbox/dupre_frame_trace.tscn -- necro 3000 6 timed
python3 tools/summarize_dupre_trace.py /tmp/dupre.log
```

The four arguments select the fixture (`classic`, `necro`, `book`, `idle`), policy checkpoint threshold in microseconds, number of decisions in this process, and budget (`timed`, `fixed`, `complete`). The Necromancer fixture requires the saved match named in the benchmark scene's script. Add `--headless` for fixed-work comparisons. The trace buffers monotonic timestamps in memory until two process frames after the thought returns. Wait intervals are excluded from phase costs. A null first-yield value means the decision completed synchronously. Trace collection is opt-in and game-record exports retain their existing format.

## Ready aura at the turn boundary

Five paired trials in the rendered Intel Mac sandbox followed White's stationary, ready Arakne through e4 and Black's e5 at normal animation speed. Each pair used seed 90210 and repeated Dupre's actual reply with two human-controlled armies driven by model submissions. A second five-pair series disconnected the Match Insights listener inside the benchmark. Idle post-draw gaps had a median near 16.7 ms.

| Turn entering | Normal draw gap, median / worst | Insights disconnected, median / worst |
|---|---:|---:|
| Black, automatic Dupre | 192 / 217 ms | 88 / 96 ms |
| White, after Dupre | 149 / 197 ms | 25 / 29 ms |
| Black, human-controlled | 197 / 206 ms | 20 / 36 ms |
| White, after human-controlled Black | 160 / 281 ms | 20 / 31 ms |

Across all 40 boundaries the observed emitter kept its identity, contained live particles, and stayed ready and enabled on the frames bracketing settlement. A tracked square survived across 38 boundaries and advanced in position and age on every one. The missing intermediate draws account for the visible jump. These timestamps measure engine post-draw cadence on this fixture.

The Insights tracker synchronously simulates whether an enemy action can damage the king, then explores responses and counterattacks to establish whether damage is unavoidable. Median times for those two queries ranged from 59–69 ms and 61–87 ms respectively across the four groups. The sandbox's own settled handler took 3–5 ms. Automatic Dupre could also run its opening decision in the same frame before drawing again.

### After frame-budgeting Match Insights

The HUD now captures one detached position at settlement. Material, center and ability counters publish immediately. Check and unavoidable-damage analysis advances across frames, targeting 2 ms per frame shared across all pending turns. The HUD says “Analyzing…” while counters catch up. Ordered jobs preserve historical counts; only the current position publishes current danger. Resetting or replacing the board discards the old jobs.

Same rendered fixture, five fresh pairs, Insights enabled. Each cell is the median / worst post-draw gap at the turn boundary:

| Turn entering | Before | After |
|---|---:|---:|
| Black, automatic Dupre | 192 / 217 ms | 54 / 98 ms |
| White, after Dupre | 149 / 197 ms | 20 / 36 ms |
| Black, human-controlled | 197 / 206 ms | 24 / 33 ms |
| White, after human-controlled Black | 160 / 281 ms | 21 / 31 ms |

The emitter remained active at all 20 patched boundaries. Across the four groups, median turn-change-to-settlement fell from 134–186 ms to 8–12 ms. Synchronous capture and cheap metrics cost at most 3.4 ms on this fixture. The longest observed tactical slice was 13.7 ms: a legal-action enumeration, action, choice, or forced-pass resolution is indivisible. Final tactical counters caught up 0.87–1.14 seconds after the second handoff. This trades HUD latency for animation continuity, not a reduction in total simulation work. Automated Black still runs a Dupre opening decision before the next draw. These are desktop measurements; they do not establish mobile frame times.

The benchmark waits for queued jobs to drain. The summarizer reports missing synchronous check/mate markers as null on the patched build and reports the longest observed Insights slice separately. The disconnected listener remains a benchmark-only diagnostic control.

```sh
godot --path . --log-file /tmp/handoff.log tests/sandbox/dupre_handoff_trace.tscn -- 5
godot --path . --log-file /tmp/control.log tests/sandbox/dupre_handoff_trace.tscn -- 5 without-insights
python3 tools/summarize_dupre_handoffs.py /tmp/handoff.log /tmp/control.log
```

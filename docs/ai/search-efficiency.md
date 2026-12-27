# Dupré • Can we reach the same answers sooner?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Larger search limits](extended-depth.md) · [Persistent session](session-2026-12-22.md)

## 3d.3l.1 · One change at a time

All three [trials](../../tools/dupre_engine/reuse/plan.json) start with the same seven-ply Openings engine. Each search has its own memory. The opening book and soft pace target are off. Compare work through the last depth both engines completed, including the cost of failed tries. The work ceiling of six million simulated transitions applies to each decision. It is independent of the seven-second clock.

| Change | Work through shared depth | Change | Less / more work | Gained / lost depth |
|---|---:|---:|---:|---:|
| Openings | 40,774,066 | — | — | — |
| [Reuse independent of irrelevant history](../../tools/dupre_engine/reuse/passage.inc) | 36,480,848 | −10.53% | 53 / 0 | 2 / 0 |
| [Try an earlier suggestion first](../../tools/dupre_engine/reuse/carry.inc) | 39,537,525 | −3.03% | 35 / 16 | 0 / 0 |
| [Try a narrow score range first](../../tools/dupre_engine/reuse/window.inc) | 41,727,716 | +2.34% | 18 / 25 | 1 / 0 |

All three preserved the first move on all 57 positions. On every common completed iteration the exact values, winning route and legal alternatives agreed. Godot [replayed](../../tools/dupre_engine/reuse/work.json) 442 distinct forecasts, covering 1,995 actions. The narrow range helped Wraith 43 but cost more overall. Set that attempt aside. The earlier suggestion saved just 1.21% of the work on the 24 packed references. Time it separately to measure its overhead.

The first trial let Wraith 43 finish seven at 5,307,701 transitions and Cannon 34 at 5,722,217. Both had run out of work at six. The same moves scored 220 instead of 180 and 70 instead of 50 respectively at the extra ply. Savings at equal depth were 8.43% on the 24 packed positions, 9.15% on eight pursuit studies, 51.69% on eight ending studies and 11.52% on the 17 unfinished games. The small ending studies accounted for 226,559 of the 4,293,218 transitions saved.

### When is the previous move relevant?

A table entry can only be used with the same legal continuations, remaining depth, actor, ply distance, rights, effects and other state. Two move orders can reach the same position with different last moves. Today's native rules inspect the previous move for en passant. If either previous move crossed two ranks, keep the original strict comparison. Otherwise check all the other state as before. This changes only the test for table hits. Keep the actual history on both boards. A future rule that reads prior moves needs a corresponding check here.

[Verification](../../tools/dupre_engine/reuse/history.json) exercised 8,192 history cases, keeping 1,536 separate and sharing 6,656. It checked 32 possible capture configurations and 20 distinct state changes forced onto the same address. Godot also checked 269 actions, including a double step whose history survives two abilities. Opposite side, mismatched rights or a meaningful difference in the last move must never receive a cached score.

## 3d.3l.2 · Qualification

[Check each candidate](../../tools/dupre_engine/reuse/qualification.json) against the fixed controls, full root evaluations, interruption boundaries and a separate real worker. Preserve clocks, memory measurements, proof and submission checks. Only compare elapsed time to the same result, at the same depth, with the same pace. List deeper and shallower decisions separately. Keep changes to search depth or strategy out of this trial.

[Both searches](../../tools/dupre_engine/reuse/limits.json) kept all 587 control decisions, including the nine expected rejections and eight opening requests. Reuse with a stricter test of when history matters finished an extra ply on six and lost none. The value rose from −90 to −40 on both forced-pass studies. Earlier suggestions gained three levels on separate boards but lost one in the 840-transition impact case, keeping the move and −10 score.

Godot replayed 1,139 lines comprising 5,184 commands. Safety on the 2,483 small work limits matched the reference. Each trial passed 100 clock, cancellation and work cuts, the four partial comparisons, 35 bounded studies and 24 full-root comparisons in an instrumented build. The two allocation checks used 155 and 159 limits respectively. The next comparison measures each player on the seven-second clock.

### 3d.3l.2 · Seven-second worker comparison

[432 decisions](../../tools/dupre_engine/reuse/timed.json) on the 24 supported boards with the book off. Three appearances per board, per pace, per player. Every decision came from the worker within the recorded deadline. The 170 different requests produced 136 distinct forecast lines. Godot replayed 576 commands and examined 902 immediate outcomes. Neither method lost reliable depth. Both took Wraith 43 from one to at least two completions of seven in three Maximum trials.

Include a board in a speed comparison only if all six runs in the pair match in depth, action, resulting board, verification, score, status and stop reason, with no clock cutoff. These totals therefore cover 17 boards on Maximum and 24 on Balanced. Medians are over individual decisions in the matched sample.

| Pace and method | Matched waits | Total before | Total after | Median before → after |
|---|---:|---:|---:|---:|
| Maximum, reuse when previous moves cannot matter | 51 | 28.989 s | 24.010 s | 76 → 53 ms |
| Maximum, try earlier suggestion | 51 | 28.989 s | 25.152 s | 76 → 72 ms |
| Balanced, reuse when previous moves cannot matter | 72 | 34.122 s | 31.056 s | 237 → 214 ms |
| Balanced, try earlier suggestion | 72 | 34.122 s | 35.748 s | 237 → 245 ms |

The only different submission was on Slime 27. One Maximum control stopped after four plies and 37,724 transitions, playing g4–f3. The other two controls and both trials at seven played c5–b6. A fresh reply and renewed search valued both at 250 on the longest review. Neither allowed an immediate loss. The control's fourth-ply stop occurred in a batch with a long gap in system time.

**Clock caveat.** A [post-run diagnostic](../../tools/check_dupre_clock_gaps.py) compared the time between original input and output file writes to the sum of the controller waits. The [record](../../tools/dupre_engine/horizon/clock-gaps.json) identifies four batches with an absolute difference over 15 seconds across the three clock experiments. This flag cannot locate the interruption within a batch or establish its cause. Keep every decision in the main analysis and repeat the time comparison without affected pairs.

Two Maximum control batches, round3-4 and round3-5, had gaps of roughly two and four hours. Omitting the four matched pairs from those batches cuts the apparent 17.18% reuse saving to **3.69%** and the 13.24% earlier-suggestion saving to **2.42%**. Removing all appearances of the four boards instead gives 0.80% and 9.06%, with a higher median for earlier suggestions. No Balanced batch triggered the flag.

**Decision.** Include the history check in the next integration trial. On Balanced it saved 8.99% of total wait with a lower median while preserving every decision and completed depth. Wraith 43 provides a reason to retest Maximum. Leave earlier suggestions out given the 4.77% extra wait on Balanced and their smaller fixed-work benefit. Require another paired Maximum comparison before quoting an expected saving. Keep the right to reject either optimization in the combined player.

[Timing driver](../../tools/time_dupre_reuse.py) · [Replay and fresh replies](../../tools/check_dupre_reuse_clock.py). To reproduce the file-time check, use the original scratch directories before moving them. Supply the three timed directories, the reuse audit directory and an unused output path.

```sh
python3 -B tools/check_dupre_clock_gaps.py --reuse "$RTIME" --depth "$HCLOCK" --delay "$DCLOCK" --review "$RANALYSIS" --out "$OUT/clock-gaps-new.json"
```

## 3d.3l.3 · Time inside the search

A dedicated macOS [sampling build](../../tools/profile_dupre_search.py) took a [CPU profile](../../tools/dupre_engine/reuse/cpu.json) while reproducing all 57 decisions of the history trial. Of 16,671 samples, 18.8% were in evaluation, 14.6% in attack geometry and 11.1% in memory copies. Inlining can charge work to the caller. These percentages point to an experiment and give no direct estimate of potential speedup. The sampling code is linked only in this single-process measurement.

The first change checks an [empty-board displacement table](../../tools/dupre_engine/reuse/geometry.inc) before looking up blockers. It preserves the real side, movement type, grants, occupied squares and the special treatment of a projected piece's origin. The second finds both opposing kings during the material scan and tests their safety in one more [pass](../../tools/dupre_engine/reuse/royals.inc) over the army. All three versions including the combination [reproduced](../../tools/dupre_engine/reuse/equivalent.json) all 587 controls and all 57 larger searches, including counters. The geometry test compared 31,580,160 results with the previous function under address and undefined behavior sanitizers. Time the arms in eight balanced rotations. Keep time through the last completed depth and time for the whole process separate.

### 3d.3l.3c · Cost of the same decisions

[Eight rotations](../../tools/dupre_engine/reuse/cost-timed.json) of all four builds used the same 57 boards with a one-million-transition ceiling per board. Each configuration appeared twice at each order within each group. All results, including unfinished iterations and search counters, agreed after excluding timestamps. The measurements include the entire process for each group. Savings in completing the last full iteration are counted separately by board.

| Configuration | Median CPU, s | Median elapsed, s | Faster CPU totals | Boards earlier / later / tied |
|---|---:|---:|---:|---:|
| Previous-move reuse | 14.865 | 15.088 | — | — |
| Displacement table | 14.372 | 14.850 | 8 / 8 | 42 / 14 / 1 |
| Shared king search | 14.777 | 15.098 | 5 / 8 | 44 / 12 / 1 |
| Both | 13.924 | 14.161 | 8 / 8 | 47 / 9 / 1 |

Keep the combination for follow-up. Its median elapsed time fell 6.14% and CPU time fell 6.33%. The CPU reduction was 6.73% on six middlegames, 6.70% on the other 18 packed studies, 6.09% on the 17 unfinished games, 1.47% on sparse endings and 0.60% on pursuit studies. The isolated king scan's elapsed median was slightly worse. Use the same compiler and compare against both the component and end-to-end baselines before projecting these numbers to real play.

## 3d.3l.4 · Copying and move order

The [two trials](../../tools/dupre_engine/reuse/nodes.json) use the faster attack checks. One copies only the occupied piece slots on generated moves. Each ply has separate working space. The other finds the highest-ranked reply and postpones sorting the rest until a second reply is needed. It keeps all priorities, duplicate routes and history updates.

[All three builds](../../tools/dupre_engine/reuse/nodes-checked.json) reproduced all 587 controls and 57 larger searches including counters. In [sanitizer tests](../../tools/dupre_engine/reuse/node-limits.json) the new code checked 622,602 transitions against the full copy. Tests filled spare slots with invalid data in 248 cases to catch stale reads. The 100 deadline, 100 cancellation and 100 work cuts passed. The checks also cover 2,483 limited requests and 155 memory boundaries. The latter include six partial comparisons and two decisions too early to score.

### 3d.3l.4b · Repeat the same work

[Eight rotations per build](../../tools/dupre_engine/reuse/nodes-timed.json) · The control includes the two faster attack checks. Each run uses the same 57 positions as the previous test with the same search results, including a one-million-transition ceiling.

| Change | Median CPU, s | Median elapsed, s | Faster CPU runs | Earlier / later boards |
|---|---:|---:|---:|---:|
| Control | 14.677 | 15.124 | — | — |
| Fewer copied slots | 13.910 | 14.195 | 8 / 8 | 51 / 6 |
| Deferred sorting | 13.776 | 14.018 | 7 / 8 | 33 / 24 |
| Both | 13.513 | 13.790 | 8 / 8 | 52 / 5 |

**Keep both for the next trial.** CPU fell 7.93% and elapsed time fell 8.82%. The combination was faster on both measures in every rotation. Median CPU fell 3.76% on the six middlegames, 6.92% on the other 18 packed positions, 5.28% on pursuit, 8.09% on endings and 10.12% on the 17 unfinished games. Larger, later samples and other machines could differ. Measure combined time directly before claiming any overall gain.

To reproduce the last trial from the qualified attack experiments, supply the original inputs and separate scratch folders for checks and timings. Keep timed runs alone on the machine.

```sh
python3 -B -u tools/dupre_nodes.py --build --baseline "$LMASTER" --book "$BSCREEN" --direct "$BMARK" --source "$MATCH" --previous "$COST" --out "$NODES"
python3 -B -u tools/check_dupre_nodes.py --godot "$GODOT" --baseline "$LMASTER" --book "$BSCREEN" --direct "$BMARK" --source "$MATCH" --previous "$COST" --tests "$NODES" --out "$NTEST"
python3 -B -u tools/time_dupre_nodes.py --baseline "$LMASTER" --book "$BSCREEN" --direct "$BMARK" --source "$MATCH" --previous "$COST" --tests "$NODES" --out "$NTIME"
```

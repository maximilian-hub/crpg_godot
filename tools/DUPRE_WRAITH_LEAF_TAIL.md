# Wraith 42: the long evaluation and the rescue rollout gate

The original investigation asked whether the desktop paired-rescue schedule regularly reaches a pathological tactical follow-up. The later fix concerns fallback selection only; neither changes scoring, legal moves, search depth, or the time budget.

## Reconstructing the outlier

The earlier `window.log` brackets **109.536 ms** between `extension_static` and `extension_bookkeeping`. This was the 166th follow-up in paired run 2. That log did **not** store a board, stage breakdown, or thread CPU time. There is no way to assign those historical milliseconds to individual functions retroactively.

We replayed the same saved board, fresh brain, seed 90210, masks, search limits and ordinary evaluator. A development-only profile separates material, own and opponent legal-action generation, direct threats, lethal checks, king effects and endgame. Only a slowest leaf and leaf 166 are retained per turn; positions are exported after the measured window, never per evaluation. The measured unit is elapsed time, not CPU cycles.

All four profiled runs (two per arm) matched the old trace's first 830 non-scheduling phase labels through that evaluation. All produced the **same** rebuilt leaf at 166 (position + perspective digest prefix `6186d50d31db`): 67 own actions, 60 opposing actions, score −626.1. This is strong reconstruction evidence, not a historical checksum. At this leaf the evaluator took 3.88 / 2.51 / 5.41 / 4.52 ms across the four runs. The slowest timed evaluator in each run took 7.75 / 8.63 / 8.72 / 10.97 ms. The two legal-action passes accounted for **67.6–68.8%** of measured evaluator time across 774 follow-ups. The probe is synchronous; separately measured outer intervals include return, cleanup and trace overhead.

We then replayed the rebuilt leaf and each run's worst leaf in isolation: five unique positions, 25 rotated repeats each, fresh pure-core import outside the timed evaluation. The 166th leaf took **2.43 ms median, 3.53 ms p95, 4.47 ms maximum**. The largest single evaluation across all 125 was 5.36 ms. All scores/action counts matched the captures; enabling the profiler also preserved the complete ordered action descriptors and endgame result on each input. Isolated runs exclude competing rendering and search, and are not a frame-time prediction.

**Interpretation:** this is not evidence that this particular chess position intrinsically requires ~100 ms to evaluate. Tail spikes occur elsewhere on either arm. System scheduling, contention or thermal changes are possible; wall clocks can't distinguish them. No engine rewrite or heuristic change is justified by this incident.

## Frame gate and recommendation

Two fresh windows, eight seven-second turns per window, no internal leaf timers. The first ran paired/reference/reference/paired twice, the second the reverse. Same saved position, masks, RNG seed, renderer and scheduler; no other project benchmarks ran alongside. All 16 selections were unverified timeouts and no root was invalid. Medians of run-level frame statistics (same summarizer as the original four-pair study):

| Arm | Runs | Queen saved with Qxg4 | p95 / p99 frame (ms) | Longest compute slice (ms, median) | Replies covered (median) |
|---|---:|---:|---:|---:|---:|
| Original order | 8 | 4 | 27.71 / 43.86 | 41.08 | 32.5 |
| Paired rescue | 8 | 7 | 24.11 / 29.90 | 38.60 | 35.5 |

The direction of the p99 comparison held in **both** new windows (50.05 → 31.73 and 43.86 → 28.66 ms). The longest uninstrumented follow-up was 48.62 ms, on the reference arm and at a different ordinal. Conversely, one paired timeout still chose the bishop hit at 36 covered replies. The previous four trials per arm had slightly worse median p99 with pairing; neither set proves a general improvement in frame pacing. A known-good tactical behavior is the reason to adopt, not a claim that swapping two slots makes GDScript compute faster.

**Historical rollout:** initially desktop sandbox only. Since M2, all production Dupres use paired rescue; the reference order is available in the offline fixture benchmark via `--pair-screen=off`. The numbers below are desktop measurements.

### Why the remaining 36-reply miss happened

In gate1 run 4, 36 replies had completed but Dupre had **started a 37th**. The seeded work-boundary replay matches all 890 non-scheduling phase labels, the action and work counts. With no wall clock and all other settings held fixed:

| Stop | Completed replies on bishop hit / queen rescue | Choice |
|---|---:|---|
| Immediately after 36 replies | 3 / 3 | Qxg4, saves the queen |
| Inside reply 37, after 182 total follow-up moves | 3 / 3 | Bishop hits e1, leaves queen exposed |
| Immediately after reply 37 completes | 3 / 4 | Qxg4 |

These are **pre-fix** choices. In all three cases, the bishop-hit branch already had a nine-point queen-loss witness. During reply 37 the queen rescue itself was being examined. The selector required a ready candidate and couldn't use its three previously completed replies after a timeout marked it incomplete. This is distinct from the earlier 26-reply imbalance.

### Reusing committed evidence at a clock-only cutoff

At the same 890-phase boundary, the desktop paired fallback now plays **Qxg4**: 37 replies started, 36 covered, 182 follow-ups completed. The exact identities, running minima and witness flags of all 36 committed replies match a stop immediately before reply 37. The rescue still has only 3 covered replies; it remains **incomplete**, and the selected move is an **unverified fallback**. No extra reply, extension or legal-action pass is needed.

Reply 37 is an opponent pawn promotion. The promotion has settled, but Dupre is still scoring its own possible tactical answers. The partial score supplies no positive evidence. The settled position can nevertheless veto the rescue if the battle ended, our king disappeared/lost HP, or any of our starting queens/rooks disappeared. Otherwise only the old evidence counts: a witnessed loss on the alternative, capture of the actual attacker by the threatened major, at least one exact reply score, comparable forcing coverage, equal risk and no observed loss. This is not proof that an unanswered promotion or any other unexamined reply is harmless.

The fixed-work controls stop immediately before, during and after this reply. Clock-only stops select Qxg4 at all three boundaries. A work cap alone, simultaneous clock/work caps, or a rejected reply even with an expired clock do **not** grant the mid-reply exception. This is a fallback-correctness change, not a throughput or frame-time improvement.

Reproduce without a GUI or the historical log: `godot --headless --path . --script res://tools/dupre_rescue_boundary.gd`. For danger and first-reply controls run `godot --headless --path . tests/headless/dupre_major_exchange_characterization.tscn`.

Fresh smoke check (four rendered seven-second turns, same desktop, masks on): paired schedule saved the queen at 41 and 37 covered replies; reference schedule played the bishop hit at 38 and 39. All four timed out, with zero invalid roots. Neither paired clock happened to land inside the rescue reply itself, so this checks integration, **not** the frequency or effect size of the new exception. The deterministic test above isolates that case.

## Reproduction

Use separate fresh desktop windows; do not run other benchmarks alongside them. With an Intel Iris 6100 on AC, 2560×1600 macOS sandbox, the Godot renderer named `mobile` is running on the desktop, **not** on Android. External background work and thermal state were not controlled. Use actual paths to Godot and fresh writable log/output paths:

```sh
godot --path . --log-file /tmp/diagnostic.log tests/sandbox/dupre_frame_trace.tscn -- wraith42 3000 4 timed breadth bounds-off pair-cycle leaf-tail
godot --path . --log-file /tmp/gate1.log tests/sandbox/dupre_frame_trace.tscn -- wraith42 3000 8 timed breadth bounds-off pair-cycle reverse-pair
godot --path . --log-file /tmp/gate2.log tests/sandbox/dupre_frame_trace.tscn -- wraith42 3000 8 timed breadth bounds-off pair-cycle
python3 -B tools/study_dupre_leaf_tail.py /tmp/diagnostic.log /tmp/gate1.log /tmp/gate2.log --godot /path/to/Godot --replay-out /tmp/new-leaf-replay
```

Optionally add `--historical /path/to/previous/window.log` to compare the original phase prefix. Neither the profiling nor the historical log is required to run the clean frame comparison. Compare only unprofiled, seven-second sandbox turns in that gate.

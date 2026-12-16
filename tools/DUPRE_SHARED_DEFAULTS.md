# M2 — one production Dupre (14 December 2026)

Dupre now owns both defaults: paired rescue screening and an uninstrumented mask query object per brain. The desktop sandbox previously installed the same settings after construction; mobile and non-sandbox callers previously did not. Search logic, the wall-clock-only guard, UI, serialized records and player limits are unchanged. In particular, a work-cap interruption, invalid branch or canceled search is not a clock-only rescue. A partial score never becomes exact.

## Correctness gate

Run from the project root with Godot 4.5.2. No device or original match exports required.

```sh
python3 -B tools/check_dupre_layout_parity.py --godot "/path/to/Godot"
```

The test instantiates each real sandbox layout, configures its manual CPU, restores M1's saved position/RNG/known history, disables the book and applies the identical 48-unit work limit. Compare both layouts' legal actions, selected path and every candidate row, including reply counts and rescue evidence, against each other; compare candidates and work to the original six M1 fixed-work decisions. These are deterministic decisions, not measurements of speed or evidence of improved play.

Companion headless scripts: `tests/sandbox/dupre_desktop_rollout.gd` (both armies, layout startup, limits, reset, replacement, switch away/back and standalone construction); `tools/dupre_rescue_boundary.gd` (clock-only vs work/both/invalid at witnessed Wraith reply boundaries); `tools/test_dupre_attack_query.gd` (ordered identity against authoritative attack queries). The fixture benchmark's historical experiments still default to a plain scan and ordinary rescue order; use `--attack-query=mask --pair-screen=on` for the shared playing configuration. In a layout parity trial neither is injected.

## Desktop smoke and decision

On the implementation build both sandbox characterization suites and the lifecycle test passed, as did all 78 major-exchange checks, all six clock/work/failure boundary cases, and 10,752 ordered query comparisons.

Same rendered Wraith board, seed, 7 s budget, 3 ms cooperative threshold and 2560×1600 Intel Iris 6100 macOS sandbox as M1. Each row reports medians across turns, not pooled frames. No Android device measurement.

| Configuration | Turns | Covered replies | Frame p99 | Longest AI slice |
|---|---:|---:|---:|---:|
| M1 measured desktop | 3 | 40 | 27.85 ms | 24.28 ms |
| Shared defaults, first launch (overlapped end of headless parity check) | 3 | 36 | 28.39 ms | 38.76 ms |
| Shared defaults, fresh isolated launch | 3 | 38 | 30.83 ms | 34.61 ms |
| Interleaved control: explicit desktop configuration | 4 | 37.5 | 35.20 ms | 60.54 ms |
| Same window: constructor defaults | 4 | 36.5 | 39.70 ms | 56.12 ms |

All 14 new turns saved the queen with Qxg4, with no invalid roots and no claim of complete verification. The isolated repeat crossed M1's 10% investigation threshold. In a third window we ran reference/current/current/reference twice, with no competing game benchmark. The control explicitly installs the old settings before thinking; it tests configuration, **not a historical binary**. Across the first and second half, p99 rose from 27–31 to 40–50 ms for the control, and from 25–28 to 51–56 ms for the new defaults. The new arm had higher median p99, lower median longest slice; both arms exceeded M1. System load and thermal state were not controlled. No conclusion of frame-time parity, speedup, or thermal causation.

**Decision:** retain one playing configuration. The matching fixed-work results establish behavioral parity; moving the defaults did not introduce a different desktop search path. Record sustained rendering tails as unresolved rather than attributing them to masks (both configurations used masks). Before making a performance claim, repeat with controlled background load, cooldown between launches and reversed order. This is not a blocker for the offline M3 depth experiment.

To repeat the pacing check run `tests/sandbox/dupre_frame_trace.tscn` in a desktop window with `-- wraith42 3000 3 timed breadth bounds-off default`; for the interleaved control use `-- wraith42 3000 8 timed breadth bounds-off defaults-cycle`. Summarize the Godot log with `tools/summarize_dupre_trace.py`.

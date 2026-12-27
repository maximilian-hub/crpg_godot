# Dupré • Does an extra move change the defense?

[Roadmap](../../AI_ROADMAP.md) · [Active work](current.md#deeper-search) · [Baseline](../../tools/dupre_native/deeper/baseline.json) · [Evidence](../../tools/dupre_native/deeper/checks.json) · [Tests](../../tools/test_dupre_deeper.py) · 22 December 2026

**3d.3f.1 · Complete offline**  
**Next · 3d.3f.2 · Compare the three ceilings at seven seconds**

## Decision

Carry the seven-ply search into timed testing. In a [known pursuit](wraith-horizon.md), White can take a queen with a2–b3 while a Wraith closes in on the king. Five and six plies both favor that capture. At seven, Dupré sees the lethal reply on action eight and moves the king from h1 to g2 instead. Black also saves the king in the reflected position. The installed [seven-king preview](desktop-preview.md) still plays at five.

| Test | 5 plies | 6 plies | 7 plies |
|---|---:|---:|---:|
| Live through the sixth action against knight or queen bait | 4/4 | 4/4 | 4/4 |
| Live through the eighth against knight bait | 2/2 | 2/2 | 2/2 |
| Live through the eighth against queen bait | 0/2 | 0/2 | 2/2 |

These are mirrored constructions. Each move was chosen again from the resulting public position. With the opposing king alternating between e8 and d8, White played h1–g2–f3–e4–d5. With the opponent on the first rank, Black chose h8–g8–f8–e8–d8. The first decisions cost 9,098 and 7,281 resolutions at seven. The independent [exhaustive check](../../tools/dupre_native/wraith/horizon/checks.json) proves the safe **first** choices against all replies to the specified horizon. The actual continuations here use just one opposing line. Surviving that interval establishes neither the winner nor a general planning result.

## Control and scope

The [builder](../../tools/dupre_deeper.py) reconstructs the shared [Wraith worker](wraith-wins.md) from the frozen patches and checks its source and optimized search executable byte for byte. The packed board inventory and earlier control groups match their published hashes. We saved the old results before inspecting the extra iterations. All inputs are packed or authored. This test uses no private recordings.

The control includes 193 starts. At unlimited work 149 reached depth five, 35 verified an immediate win, two proved a sequence of consecutive turns at depth four and seven refused a result. Five refusals are unsupported kings on the 27-board panel. Two are the known forced-pass reactions. At zero work those two positions yield an unverified legal action before the unsupported descendant is reached. Keep these distinct from the emergency CPU.

The enlarged build matched **579/579** requests at a five-ply cap, including full search, an 840-resolution limit and zero work. Comparison drops only timing fields and retains every root, bound, selection, counter, stop, forecast and policy choice. No changes to evaluation, branching, ordering, randomness or book. Both longer caps keep the same support boundaries. The search branches its own promotion choices and uses the existing policy for other prompts.

## How far did it search?

A ply is one primary action. Consecutive turns may belong to one player. Seven plies permit at most seven such decisions before the extra immediate terminal check. An eight-action forecast can be a seven-ply search with a verified finish. A shorter proof of a win retains its actual depth. An interrupted search reports the last completed depth, including when a better action has won an exact two-way comparison in an unfinished iteration.

- [Raise the limit](../../tools/dupre_native/deeper/seven.patch) only in a disposable build. Preserve the old ID reservations through five. Reserve up to 64 future slots per name family at seven, including the terminal check. Overflow rejects the comparison. Test the extra line slot, every reserved piece, entity and effect ID, overflow, both victory signs, draw and distance through action eight.
- On 35 bounded positions at each new cap, 32 reached seven, two proved retained wins at four and one took an immediate win. The independent six-ply runs reproduced all corresponding iterations. On 24 positions we also calculated each root with a full window, checking bounds and 186 equal-score comparisons.
- Godot independently replayed **233 forecasts and 853 actions**. In eight additional timing controls a Wraith hits on action seven or eight or one turn later. Both sides have pawn choices. Godot resolved all 3,808 transitions under 32 first choices at the two horizons. The root scores matched. Disabling the extra terminal check removes the beyond-horizon win or loss at the expected depth.
- The checked builds used AddressSanitizer and UndefinedBehaviorSanitizer on a worker thread for the [interrupt probe](../../tools/dupre_native/deeper/guard.cpp) and on the deeper command-line cases. The request tests include invalid depths, the old parser and both forced-pass boundaries.

## Cancellation finding

The old engine polled cancellation just before reading the clock. A flag set during the last read could leave an internal result. This happened in 10 of 100 deliberately placed interruptions, all at that exact boundary. The worker still owns cancellation and checks the job before publishing it. We observed no stale move in gameplay.

With a [final flag check](../../tools/dupre_native/deeper/finish.patch), 100/100 cancellations cleared the result. At 100 clock cuts and 100 work cuts the last completed tables remained intact. Four of those 200 cuts selected an unscored alternative after a strictly better exact comparison. The [instrumented clock](../../tools/dupre_native/deeper/ticks.patch) is test-only. These counts describe injected conditions, not frequencies in play.

## Reproduce

From the project root use the original Intel Mac toolchain, local cJSON 1.7.15 and the Godot 4.5.2 executable. The full run checks the recorded compiler and release hashes. The fast tests require only Python.

```sh
python3 -B tools/test_dupre_deeper.py
work="$(mktemp -d)"
python3 -B tools/run_dupre_deeper.py --godot "$GODOT" --out "$work/proof"
```

Use the resulting proof directory for the timed comparison. Keep the original [M4 panel](../../tools/dupre_m4_protocol.json) separate. A new depth ceiling alone cannot establish better plans, representative speed or the human win rate.

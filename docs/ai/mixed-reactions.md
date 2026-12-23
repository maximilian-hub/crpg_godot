# Dupré • Resolving several reactions to one move

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Evidence](../../tools/dupre_native/mixed/checks.json) · [Runner](../../tools/run_dupre_mixed.py) · 22 December 2026

**Keep the ordered queue in the offline engine.** All eight [previous emergency cases](slime-handoff.md#boundaries-and-fallback) reached five plies and produced a legal worker decision. The [installed six-king preview](slime-release.md) remains the control and still uses the emergency move on these constructed boards. The ordinary game is unchanged.

## Can a player get here?

I found no route from a [standard start](../../scripts/state/chess_position_presets.gd) under the current [core rules](../../scripts/core/pure/classic_chess_core.gd). This conclusion comes from the sources of damage and the two king slots. We have no estimate of frequency in custom encounters.

- Split needs a surviving Slime King to take damage. Raise Dead needs a living Necromancer and the death of a knight, bishop, rook or queen. King defeat ends the sequence. Both kings must therefore be present for both prompts to fire.
- In that matchup an ordinary attack hits one victim. En passant removes a pawn. Promotion creates no new king. Engulf stores a piece alive. Spit Out and the summons require an empty square. Destruction of a Slime Pawn or Bone Pawn on the last rank cannot trigger Raise Dead.
- A mortar, volley, Wraith, wave or retaliating Rage needs Cannon, Archer, Wraith, Leviathan or Minotaur respectively. Other special routes such as Skitter and checker jumps also require a different roster. None of those hazards starts on a normal Slime versus Necromancer board.
- Position import allows an existing mortar without a living Cannon King. The [old fixtures](../../tools/dupre_handoff.py) use that property. An encounter designer can put the Slime King and an eligible casualty in one blast. The native engine used to discard even a completed first iteration when it found such a reply at the second ply.

## What changed

The [native patch](../../tools/dupre_native/mixed/reactions.patch) replaces separate fields for a waiting Necromancer, successive deaths and promotion delays. Each board carries up to eight entries containing the caller, event square, priority and sequence number. On this Intel build the board grew from 1,560 to 1,608 bytes. No heap allocation is needed for the queue.

A pending promotion preserves insertion order. When Godot asks for the next reaction, Split has priority 90, the opposing Necromancer has 1 and the original actor's Necromancer has 0. Ties use the earlier sequence. A turn-entry hit can happen after the side to move has changed. The original actor still determines priority and summoning sickness. Every placement gets fresh legal squares. An invalid caller or a call with no target finishes unresolved. A terminal battle cancels the queue.

A second issue appeared with two mortars. The [save codec](../../scripts/state/chess_position_codec.gd) sorts entities by ID. The core executes them in insertion order. On one forced move, changing only the impact order changed Black's last Raise Dead placement from **e3 to f4** and the five-ply score from **0 to −10**. The [worker patch](../../tools/dupre_native/mixed/ticket.patch) preserves the current core order when preparing the private request. It leaves saved data alone. It cannot recover an order already lost before loading a save.

## What actually played

Godot 4.5.2 ran the worker and CPU headlessly on the Intel Mac, with the opening book off and a seven-second limit per thought. All 22 decisions completed five plies, including 43 actual choices. The median Think took 12.8 ms and the slowest took 89.2 ms. The longest of the original eight took 18.7 ms. These are small constructed boards. Timing covers setup, search and return of the thought. Execution and independent grading follow the clock.

| Position | Decisions | Observed behavior |
|---|---:|---|
| Immediate impact | 5 | Slime used Engulf to leave the blast in every case. The Necromancer still raised a pawn. |
| Impact on the reply | 5 | The first move committed without a prompt. Every forecast included two Split placements and Raise Dead on the reply. |
| New search after that move | 5 | A fresh five-ply search played the reply. Slime chose twice, then the Necromancer chose. The reply could differ from the earlier forecast. |
| Slime unable to move | 5 | Only a distant pawn could move. Both Split choices and Raise Dead executed. |
| Two mortars, reversed order | 2 | Each decision produced two Split placements and two Raise Dead placements. The workers preserved the two distinct outcomes. |

The original Black fixtures **both** queued Split first. A vertical mirror reverses the row scan of the blast. We kept all eight originals and added an immediate and delayed Black case with the casualty first. Tests now inspect the queue events and require both hit orders for both colors. For the delayed cases we checked the original forecast, the fresh reply and a specified pawn move that keeps Slime in the blast.

## Evidence and limits

| Independent check | Result |
|---|---|
| One specified action on each of 32 boards, including previous handoffs | 3,238 transitions, 21,908 events and 898 rejected answers matched Godot |
| Worker moves, forecasts and delayed controls, including repeated prefixes | 3,126 transitions, 22,245 events and 606 rejected answers matched Godot |
| Resume a detailed diagnostic snapshot | 785 pending states, including 513 after a turn change, matched on all 2,564 immediate answers and their continuations |
| Compare choice policies in those states | 785 selections and 1,356 individual Raise Dead scores matched |
| Compare ordinary alpha-beta bounds with full windows on every root | 425 scores across five iterations on 17 boards |
| Earlier checks | 1,258 promotion transitions, 28 controller decisions, 34 earlier decisions including 12 additional retained turns, and the prior release and cancellation checks preserved |

The two replay panels overlap. They check ordered legal continuations, state, events, IDs, prompt ownership, random streams and invalid answers with and without event emission. Cases include three casualties in one blast, a second Split from another impact, the death of a queued caller, loss of the last legal square, promotion before impact and forced release followed by enemy promotion.

**The tests enumerate every legal answer to each specified command. Search still uses Dupré's existing choice policy for these reactions.** It explores the moving pawn's own promotion options separately. With one legal pawn move, budgets of one to three commands failed to finish the first ply. Four commands covered the move, two Split placements and Raise Dead for exactly one ply. This establishes correct work accounting. It gives no extra credit for foresight, strength or speed.

The diagnostic importer now handles turn-entry prompts with a surviving primary mover and full context. It still excludes some interrupted ability and promotion snapshots. Actual worker requests start from settled positions. Eight malformed snapshots were rejected. A ninth queue entry or exhausted sequence counter rejected the entire command without events or parent mutation. Reactions on entry during a forced pass remain unsupported. Unsupported descendants still invalidate the whole search. The Wraith, counter overflow, expired deadline and missing-library controls still used the reserve. Address, undefined-behavior and thread sanitizer checks passed.

## Cost on supported positions

The [first batch](../../tools/dupre_native/mixed/cost.json) and [repeat](../../tools/dupre_native/mixed/cost_repeat.json) compared the old and new native engines on the same 19 supported positions. After warming up each engine, we alternated which one went first over six pairs per batch. Each run performed 1,922,267 simulated commands. All decisions, scores and work counts matched. Timing covers the native search through its last completed iteration, excluding Godot and the final handoff.

The median paired time ratios were 0.98 and 0.92 with the queue. Individual pairs ranged from 0.73 to 1.59, and total time across all runs was 1.02 times the control. **No clear speed change emerged.** Keep the ordinary seven-second comparisons and repeat on a quiet device before attributing any timing difference to the queue.

## Reproduce

The original full run uses the source tree before the [Wraith rules changes](wraith-reference.md). Its fast checks reconstruct the original rules in a disposable copy. Use the [handoff build directories](slime-handoff.md#reproduce) on the Intel Mac. The runner stages both patches in a fresh temporary directory and compares deterministic results. Each run checks its own times against the seven-second ceiling.

```sh
python3 -B tools/run_dupre_mixed.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --handoff "$work/handoff" --slime "$work/slime" --out "$work/mixed"
python3 -B tools/measure_dupre_mixed.py --handoff "$work/handoff" --mixed "$work/mixed"
python3 -B tools/test_dupre_mixed.py
"$GODOT" --headless --path . tests/headless/dupre_choice_characterization.tscn
```

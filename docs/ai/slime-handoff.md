# Dupré • Who owns the next choice?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Controller](../../tools/dupre_native/handoff/cpu.gd) · [Results](../../tools/dupre_native/handoff/checks.json) · 22 December 2026

**Keep the corrected controller for the rendered preview trial.** The previous offline Slime player could answer a prompt after losing control. The new controller left all 70 interrupted choices for the replacement. The installed preview still uses the promotion repair and routes Slime to regular Dupré. This experiment changed neither the normal CPU nor its search strength.

## How a canceled choice got through

When a rook damages the Slime King, Split can ask for two placements. In automatic mode the CPU scheduled a reaction for later. It then looked up whatever prompt was open when the callback ran. Switching to manual play, changing the brain or canceling the schedule could leave that callback alive. Even removing the controller from the scene tree could let it answer.

Manual execution had a second route to the same mistake. A pawn captured a rook on the last rank, promoted and triggered Raise Dead. A controller change at the Raise Dead prompt canceled the ticket. The CPU still ran its manual reaction loop when the primary action returned.

| Deliberate interruption | Cases | Earlier controller answered after cancellation | Candidate answered after cancellation |
|---|---:|---:|---:|
| Automatic Split, either placement | 28 | 20 | 0 |
| Automatic forced release | 14 | 10 | 0 |
| Automatic Raise Dead | 14 | 10 | 0 |
| Manual Raise Dead after promotion | 14 | 10 | 0 |
| **Total** | **70** | **50** | **0** |

These are targeted fault tests. They give no estimate of how often a player encounters the issue. The seven changes were cancellation, configuring manual mode, disabling, changing brain, reseeding, changing sides and leaving the tree. Disabling and changing sides already prevented an answer. In every interrupted candidate case a separate test owner submitted the outstanding choice and the board settled. All six uninterrupted automatic cases completed normally.

The new [controller](../../tools/dupre_native/handoff/cpu.gd) remembers the board, revision, controller generation and exact pending prompt before deferring a reaction. The two Split requests can have the same sequence number and even share a legal square. Each has its own prompt object. A manual answer checks the original ticket for cancellation before every placement. A player responding to the opponent can still make a deliberately requested choice without its own primary move.

The inherited behavior also warrants a separate review of the [shared CPU](../../scripts/ai/chess_cpu_player.gd). The measurements here compare two experimental controllers. Moving the fix into shared code would affect regular Dupré, Ryck and LeMay and requires their own tests.

## What played through

The [Godot reference](../../tools/dupre_native/handoff/chains.gd) expanded every answer after one specified move per board. The native resolver built with address and undefined-behavior sanitizers matched **470 transitions** on ten supported boards. These included 34 Split prompts, 24 forced releases, eight promotions and 56 Raise Dead prompts. It also resumed 44 saved intermediate states in the two Slime release scenarios across both colors. The separate [promotion repair](first-preview-review.md) retained all 1,258 transitions on 26 boards.

The actual worker and CPU played 28 decisions with 44 prompt answers, including the earlier Slime controls. Each selected move, path, prompt owner, answer and settled position matched the search forecast and independent rules replay. Examples in both colors included the following.

- A rook hit the loaded Slime King. Slime placed two pawns and released the opponent's pawn. The opponent chose its queen promotion.
- A forced release and a voluntary Spit Out each promoted a friendly pawn. Both decisions belonged to the Slime player.
- An ordinary pawn captured a rook and promoted. The opposing Necromancer chose first, then the moving Necromancer. Both Raise Dead placements committed.
- A carrying Slime used Spit Out and took a mortar hit on turn entry. It chose both Split placements after the side to move had changed.

Earlier results survived on all 17 non-Slime positions at both the seven-second limit and the 840-command limit. These 34 decisions included 12 additional retained turns across the two settings. The knight underpromotions and all 28 earlier release handover tests were preserved.

One initial failure on the capped Gambit board was in the comparison harness. The correct queen move executed. Replaying the prior comparison move then requested a worker ticket that a replay does not have. The [test player](../../tools/dupre_native/handoff/player.gd) now retains the original replay controller and uses the candidate for actual worker decisions. The full decision fingerprint matches the earlier preview.

## Boundaries and fallback

**The handoff build refused simultaneous Split and Raise Dead.** The [later offline queue](mixed-reactions.md) resolved these cases. The following results describe the earlier control. Four synthetic boards put a Slime and a knight under one mortar blast with a Necromancer present. We varied color and the order of the affected squares. The native resolver refused the combined reaction without events or mutation. On four delayed versions it completed depth one, encountered the unsupported interaction at depth two and discarded the entire result. On all eight boards the controller reported an emergency move and committed exactly one legal primary. On the immediate boards the authoritative game rules then settled both Split placements and Raise Dead. This is a safety check. The reserve has no tactical guarantee.

The standalone diagnostic importer also has narrower support for **starting from a partially resolved prompt**. It rejected separate snapshots of promotion with queued Raise Dead and Split after a turn-entry mortar. The corresponding actions worked when started on a settled board. The worker searches settled boards and Godot owns pending prompts. Keep this distinction if support for resuming searches mid-action is ever added.

The 71 lifecycle cases include the 28 manual comparisons above, replacement during search, stale commands, disabling, cancellation, deadlines, Wraith 42, turn-counter overflow, rejected continuations, missing workers and shutdown. Two native stress runs each replaced a Slime search 100 times. One used address and undefined-behavior sanitizers and one used the thread sanitizer.

The [headless preview check](../../tools/dupre_native/handoff/loader.gd) used a temporary scene and cache. Missing files, a mismatched library, configuration or Godot version, and a changed controller input each disabled the experimental option and selected regular Dupré. Only the matching case loaded the worker. A worker that becomes unavailable during a thought instead uses the explicitly labeled emergency action.

**Follow-up.** The [rendered trial](slime-desktop.md) found a separate stall in Manual mode, repaired it in the disposable preview and measured handoffs, frame gaps and decision times. The opening book, live defaults, sealed games and M4 score are unchanged.

## Reproduce

Use the earlier [verified build directories](slime-material.md#reproduce) on the Intel Mac. The [runner](../../tools/run_dupre_handoff.py) uses the original control from that comparison and creates a fresh temporary output. It never installs a library.

```sh
python3 -B tools/run_dupre_handoff.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --cargo "$work/cargo" --slime "$work/slime" --out "$work/handoff"
python3 -B tools/test_dupre_handoff.py
```

# Dupré • Slime on the native worker

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Reproducible results](../../tools/dupre_native/slime/checks.json) · 22 December 2026

**Keep the candidate offline.** The Intel Mac worker can search and play both Slime middlegames. This raises native coverage from 17 to 19 of the 27 packed positions and from three to five of the eight [development middlegames](planning-supplement.md). The installed [experimental player](desktop-preview.md) still routes Slime games to regular Dupré. The normal game, saved matches and opening book are unchanged.

## What the player did

Two fresh Godot 4.5.2 headless processes played each position three times with a seven-second ceiling, no opening book and a five-ply limit. Time includes preparing the public snapshot, dispatch, search and return to a playable thought. The real CPU then executed it and Godot checked the resulting board. Execution and independent grading are outside the clock.

| Position and side to play | Five-ply decision | Simulated commands | Median ms, batch 1 / 2 | Full range, ms |
|---|---|---:|---:|---:|
| grant27 · Quarterly Initiative as White vs Slime | g2–g3 | 210,464 | 321 / 575 | 307–589 |
| slime27 · Slime as Black vs Arakne | Bc5–b6 | 145,161 | 228 / 251 | 225–251 |

All 12 decisions completed five plies. The 840-command diagnostic stopped at two on both boards. The timed decisions matched the unrestricted five-ply searches, including the selected route. Every root action was also searched with a full window. This confirmed the selected scores despite upper bounds in ordinary alpha-beta search.

The [earlier review](planning-supplement.md) identified threats on f3 and c6. After g3 the new forecast includes ...Qxf3 and Qxf3. After ...Bb6 it includes dxc6 and ...Qxc6. The latter line continues with Arakne moving from c4 via c5 to b4. A principal variation shows one response under the search assumptions. **Neither position establishes a planning win.** The independent rules test found that every first move on both boards survives the immediate opposing action. A sharper test needs meaningful competing defenses. The remaining three middlegames still count as unsupported.

## What was verified

The [candidate patch](../../tools/dupre_native/slime/slime.patch) applies to a temporary copy of the [promotion repair](first-preview-review.md). It stores one swallowed piece per side outside the occupied squares. It preserves the piece's ID, original square, movement history, HP, attack, stuns and grants. Releasing it restores that piece in core insertion order without allocating a new ID. A carrying king cannot move, castle or attack. Voluntary Spit Out is available while the timer is positive even during cooldown. Forced release waits if all adjacent squares are occupied.

| Comparison with Godot | Result |
|---|---:|
| Starting boards | 2 packed and 48 authored |
| Distinct states, including interrupted actions | 1,764 |
| Ordered legal actions, including 1,937 abilities | 18,461 |
| Commands and answers in the exhaustive first-move trees | 1,780 from 612 first moves |
| Pending choices resumed from serialized state | 200 |
| Invalid answers rejected without mutation | 404 |
| Piece-to-square attack checks | 615,168 |
| Scores from both perspectives at three ply offsets | 10,584 |
| Policy answers | 88 Split, 66 forced release, 48 promotion |
| Matched searches | 46 at 840 commands, 12 short interruptions, 10 complete three-ply controls |
| Additional complete five-ply comparisons on the queen controls | 4, with every first move searched independently |

The [rules probe](../../tools/dupre_native/slime/oracle.gd) compared events, quiet settlement, pending options, owner, resulting state, legal replies and random streams. The separate multi-move lines restore the same wounded, stunned queen with both grants after early or forced release. The timer runs from two to one to zero on the Slime's own turn entries. In a normal central Split there are 56 ordered placements. On the edge, creating a pawn on its terminal rank removes it immediately. Three paths on that fixture can legally use the same square twice. The open release fixture has five ordinary outcomes and twelve promotions per color.

The [judgment probe](../../tools/dupre_native/slime/judgment.gd) restores the first Split placement and the turn context. Search assumes the existing public response policies for Split and release. Each answer consumes work. Only the moving pawn's own promotion branches in the main search. A promotion after release uses the pawn owner's queen policy. The independent rules comparisons enumerate every option, including underpromotions. A five-ply result counts five primary decisions. It does not imply five complete turns by each player, or best play at every intervening prompt.

The address and undefined-behavior build reproduced the judgment and search comparisons. Twelve malformed or unsupported cargo inputs returned unsupported. A turn-counter overflow below a completed one-ply iteration invalidated the whole search. All 17 earlier packed searches stayed identical, and the eight other unsupported positions remained excluded. With the previous hash-locked public snapshots, all 327 playtest decisions matched the repaired baseline at equal work limits, including the 14 recovered positions.

## A controller bug the search could not reveal

A forced release can happen after the opposing CPU has finished executing its plan. A voluntary release can also put an opponent's pawn on its promotion rank. The former experimental CPU only answered promotions while executing its own plan and still controlling the current turn. In the first integration run this left a promotion waiting indefinitely.

The [candidate CPU](../../tools/dupre_native/slime/cpu.gd) recognizes a release promotion separately. It checks the active pawn, side, controller generation, board revision and exact pending prompt again before answering. Ordinary promotion still goes through the previous plan, preserving tactical underpromotion. The [handover test](../../tools/dupre_native/slime/handover.gd) reproduced four missed answers with the earlier controller, completed the four equivalent candidate cases, and verified 20 interruptions. An independent controller could choose a rook after cancellation, disabling, changing side, changing brain or reseeding. The timed CPU also executed both Split placements and the opponent-owned promotion in both colors. Rendered control changes, automatic play and longer games need a separate review.

## Engulf at the horizon

With a wounded enemy queen adjacent to Slime, the five-ply search changes its mind as it sees further. An ordinary hit deals one damage in place. Engulf temporarily removes the queen. The fast leaf evaluator counts only pieces on the board, so a swallowed queen temporarily disappears from material. The [live evaluator](../../scripts/ai/dupre_classic_core_backend.gd) already accounts for carried pieces.

| Queen HP | Engulf score minus contact score at depths 1, 2, 3, 4, 5 |
|---|---|
| 1 | 0, 0, 0, −90, 0 |
| 2 | +90, +90, 0, −90, −90 |

The results matched in both colors and in Godot. A pawn is worth 10. At two HP, the short search chose Engulf. At three plies it saw a second hit that captures the stunned queen. By five, direct contact led by a queen. This is a horizon effect on constructed boards. It does not show that always penalizing Engulf would help. In particular the one-HP case returns to equality at five.

**[Follow-up experiment](slime-material.md).** Giving a swallowed piece its original material value changed three decisions under the short cap and none at full depth. Keep this page's original Slime worker for M4 and preview integration checks. Unverified interactions such as simultaneous mortar reactions and unsupported cargo types remain outside the validated scope.

## Reproduce

Start with the verified coverage, Quarterly and repaired worker directories from [the repair instructions](first-preview-review.md#reproducing-the-checks). Use a fresh temporary output directory. The native build uses the Mac toolchain and the same cJSON and Godot ABI as the earlier worker.

```sh
python3 -B tools/run_dupre_native_slime.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --worker "$work/repaired" --out "$work/slime"
python3 -B tools/test_dupre_native_slime.py
"$GODOT" --headless --path . tests/headless/dupre_choice_characterization.tscn
```

The [runner](../../tools/run_dupre_native_slime.py) takes an optional `--public` argument for the original review's hash-locked public snapshots. Without them it still verifies the public panels, choices and CPU. The fast test checks archived evidence and source hashes. No command installs a library or changes a sandbox controller.

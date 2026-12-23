# Dupré • Wraith rules reference

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Native generation](wraith-targets.md) · [Native resolution](wraith-pursuit.md) · [Evidence](../../tools/dupre_native/wraith/checks.json) · [Checks](../../tools/test_dupre_wraith.py) · 22 December 2026

**3d.3e.1 is complete.** The [mixed-reaction worker](mixed-reactions.md) still declines all three Wraith boards at one and five plies. The installed six-king preview still routes Wraith games to regular Dupré. This step established the standard a native implementation must meet and fixed two live rules problems. It gives no new strength or timing estimate.

## What the three games exercise

Each public position has one Wraith pursuing the opposing king. The original 168 actions exercise targeting, captures, mark creation and turn changes. **Zero** move an existing projectile. Testing just those actions would let an engine with no pursuit pass that part of the comparison.

| Board | Side | Opponent | Moves + summons | Marks | Round / due | If forced due now |
|---|---|---|---:|---:|---:|---|
| wraith43 | White | Arakne | 41 + 8 | 7 | 21 / 23 | 49 hits |
| fork14 | Black | Quarterly | 35 + 15 | 0 | 6 / 7 | 50 advances |
| wraith42 | Black | Quarterly | 56 + 13 | 2 | 20 / 22 | 69 hits |

A separate copy of each board changes only the activation timer. Every original and shifted action hands play to the opponent. The three shifted boards are synthetic rules checks. Only the original boards count toward coverage. Keep Wraith 42 scored on immediate king safety. Report the queen and reply separately.

The [oracle](../../tools/dupre_native/wraith/oracle.gd) also expands [42 constructed boards](../../tools/dupre_wraith.py) in both colors. Across all 48 boards it checked 830 primary actions, 852 choice answers, 11,928 events and 212 invalid commands or answers. Every step agreed between silent and event-producing resolution. Every settled result was reimported and checked for the same ordered replies and projectile order. Changing all incoming random seeds reproduced every branch apart from the seed fields themselves. No stream advanced. This comparison covers these rules and fixtures only.

## Decisions for the native implementation

- Use the ordered list of projectiles. A source can have two. A third summon replaces the oldest, so the oldest target becomes eligible again. A new summon starts at the source and waits three rounds. The [position codec](../../scripts/state/chess_position_codec.gd) used to put `entity_10` ahead of `entity_9`. Reloading changed the allowed summons and the victim of replacement. Positions with Wraiths now retain their stored order. Other positions retain the existing sort.
- At the end of the owner's action, process due Wraiths in order before passing control. Include forced passes. Recheck the target's current square and use the current marks for each projectile. Damage that ends the battle stops further pursuit. A stored target remains tracked while engulfed and a due timer stays due. Check for contact on release.
- Follow [Godot's routing](../../scripts/core/pure/wraith_core_rules.gd). Minimize activations, then distance in steps. Use square order for equal mark costs. A better chain can start with an unmarked step. A mark from either army can be consumed for an immediate extra projectile step. There is no extra player turn. An impact takes priority over consuming a mark on the target. A lethal hit creates or refreshes a mark, preserving an existing mark's ID. En passant leaves its mark on the captured pawn's square.
- Check contact at each landing, including a castling rook and the first step of Skitter. With one HP the king dies on the first step and the last move ends there. With two HP the second step completes. A pawn killed on arrival never promotes.
- **A surviving pawn carries its pursuit through promotion.** Retarget the existing Wraith to the new ID before continuing resolution or notifying live listeners. Keep the source, square, timer and summon order. The [live probe](../../tools/dupre_native/wraith/promotion.gd) starts with a real summon. Before the repair all eight cases produced an orphaned target and failed core import. After the repair all four pieces for both colors reloaded, retained the six legal replies and remained ineligible for a duplicate summon. The same Wraith hit five moves later, leaving one mark. The live board reported zero projection mismatches.
- Resolve the pending choice for its actual owner. The victim controlled all 90 Split and 12 Raise Dead prompts while the attacker still owned the turn. The 12 release prompts and two promotion prompts also belonged to the correct piece owner. Preserve the queue, action owner and remaining resolution phase across answers. Never run pursuit a second time on resumption.

These changes apply to future play and saves. Older snapshots with an orphaned ID still fail validation. Previously reordered saves retain the order in the file. No user records were rewritten.

## Preview compatibility

The [revalidation](../../tools/refresh_dupre_wraith.py) changes the allowed manifests for these precise rules. The signed libraries, launcher and rosters are unchanged. The old six-king directory stays intact and the original five-king manifest is backed up next to it. The [headless results](../../tools/dupre_native/wraith/preview.json) cover all seven loader cases, rollback, failed launch recovery, 19 play checks and 17 controller checks. The 14 worker decisions still completed five plies. The constructed mixed reaction still used an emergency move and Wraith still selected the regular brain. The previous rendered results belong to the [original release](slime-release.md).

## Reproduce

Run from the project root. The fast checks run without an engine. With `GODOT` set, the same test also reconstructs the public positions from committed fixtures and repeats all 1,682 transitions. That run needs no saved games, preview installation or previous build directories.

```sh
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot" python3 -B tools/test_dupre_wraith.py
```

The full comparison also varies the incoming seeds, runs the live promotion probe and rechecks the old binary. It uses the verified [coverage](native-coverage.md) and [mixed](mixed-reactions.md) outputs from before this change. It checks the public positions against their recorded fingerprints and the previous executable against its recorded binary. The preview test also needs the installed Intel Mac bundles. It changes files only in a freshly imported copy.

```sh
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
"$GODOT" --headless --path . tests/headless/wraith_core_characterization.tscn
python3 -B tools/run_dupre_wraith.py --godot "$GODOT" --coverage "$work/coverage" --mixed "$work/mixed" --out "$work/wraith"
python3 -B tools/check_dupre_wraith_preview.py --godot "$GODOT" --coverage "$work/coverage" --out "$work/wraith-preview"
```

Keep the raw `oracle/grade.out` for the native comparison. The committed evidence stores each complete transcript's digest. For historical source checks the [archive helper](../../tools/dupre_rules_archive.py) reverses [the three changes](../../tools/dupre_native/wraith/promotion.patch) in a disposable copy and requires byte-for-byte matches with the old manifests. Historical full build commands require the corresponding older source tree. The current tests verify the new sources independently.

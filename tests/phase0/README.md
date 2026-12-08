# Phase 0 battle scenarios

The original scene records choreography from the MVC migration. Its setup writes
removed model fields and several cases call retired action methods. Use these
current entry points for demo changes, from the project root.

    godot --headless --path . tests/headless/classic_core_live_presentation_characterization.tscn
    godot --headless --path . tests/headless/classic_core_live_authority_characterization.tscn
    godot --headless --path . tests/headless/minotaur_core_characterization.tscn

## Coverage map

| Phase 0 scenarios | Current coverage |
| --- | --- |
| Ordinary hand capture, promotion exchange, wall Charge | Live presentation checks the defender through hand exit, pawn and replacement release before the next turn, and stun stars plus aura dispersal at landing. |
| Basic move, castle, promotion choice, ability damage, battle end | Classic core, live authority and live presentation suites exercise rules and resulting views. |
| Rage, Raise Dead, Skitter, Spike Burst, volley | King-specific core suites cover legal outcomes and reactions. The live presentation suite samples staged movement, summons and projectile effects. |
| CPU control modes and turn scheduling | CPU player characterization covers scheduling and battle completion. |
| Placement variation, near/far hand layering, grip offsets, capture sounds, cooldown art, exact projectile/death timing, skull-anchor placement | Preserve the original scene as a reference. The suites above provide partial coverage. Use a sandbox visual/audio pass when editing these details. |

## Original scenario checklist

The original scenarios cover these behaviors:

- battle control supports player-vs-player, player-vs-CPU, and CPU-vs-CPU;
- the default board initializes with 32 pieces and White to move;
- pawn two-step movement, action locking, last-move state, movement animation,
  and turn completion occur as one resolved action;
- attacks against surviving multi-HP defenders lunge to the target and return
  before the action completes, without changing the attacker's board square;
- Arakne Spike Burst damages its target, consumes the action, and starts its
  cooldown;
- Charge stops adjacent to a surviving king and finishes its movement animation
  before the turn changes;
- Minotaur Rage is queued after surviving damage, waits for its current intro
  animation, damages adjacent pieces, and then completes the action;
- Rage reactions remain ahead of already-queued Raise Dead choices;
- Raise Dead can target the defeated piece's square after Rage leaves it empty;
- Bone Pawns summoned on their opposite back rank are immediately destroyed;
- Raise Dead pauses the action in the Controller's current non-move selection
  mode, then resumes the queue after a valid choice;
- defeating a king completes the battle, reports the winner, and leaves input
  locked.

Manual checks remain necessary for presentation details that should not be made
fragile pixel assertions during this migration:

1. Board, pieces, HP bars, highlights, cooldown buttons, and result overlay look
   unchanged.
2. Castling animates the rook before the king.
3. En passant removes the adjacent pawn and then moves the attacker.
4. Promotion replaces the pawn representation with a Queen.
5. Charge aura/audio start on targeting and stop on selection/cancellation.
6. Charge into a wall moves the Minotaur and applies stun stars.
7. Rage grows and restores the Minotaur before adjacent explosions/damage.
8. Raise Dead shows the Necromancer aura only while its selection is active.

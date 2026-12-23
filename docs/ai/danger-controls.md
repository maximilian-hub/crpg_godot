# Can Dupré see a loss one move further?

[Current work](current.md) · [Earlier experiment](horizon.md) · [Frozen positions and survival sets](../../tools/dupre_danger_controls_v1.json) · [Rules checker](../../tools/dupre_danger_controls.gd)

**Before comparing engines**, the rules checker examined 160 legal first moves across 12 constructed positions. It resolved 28,659 transitions. These are three tactical ideas. Each has a color reversal and a second version in which the defending king can take one extra hit. The [completed comparison](danger.md) scores both versions against these frozen sets.

## What makes a move safe here?

The defender needs a strategy that prevents defeat through four primary decisions, including the first move. An early win or draw also passes. A living king at the cutoff says nothing about a later loss. The rules checker uses the actual side to move, stops exploring a branch only when the answer is determined and rejects any unresolved choice or random outcome. Every first move gets a separate result at two and four plies. There is no Dupré score or human move preference in the test.

| White to act, king at one HP | Legal | Survive two | Survive four | All four-ply defenses |
|---|---:|---:|---:|---|
| Queen can block a rook | 28 | 2 | 1 | Qb1 |
| Knight can take a pawn | 9 | 7 | 3 | Nc3, Na3, Nd4 |
| Stunned king facing a knight | 3 | 3 | 1 | cxd4 |

**The queen offer.** White has Ka1 and Qf5. Black has Kb3 and Rh1. Both Qf1 and Qb1 stop the immediate capture. After Qf1 Rxf1, every answer loses on Black’s next move. For example, Kb1 Rxb1 ends the game. After **Qb1 Rxb1, Kxb1** removes the attacker. The checker also tried every way Black could decline the queen. Qb1 was the only move that held. The test rewards survival even when it costs a queen.

**The tempting capture.** Taking the pawn with Nxd6 lets Black play Rh1. Every defense then fails. Three different knight moves hold for four plies. All three earn equal credit.

**A stunned king.** Both quiet pawn advances allow Nc2 followed by Nxa1. Taking the knight immediately removes the danger. The stun prevents the king from stepping away.

At two HP **every legal move** survives this horizon on all six boards. These are synthetic durability controls. A projected hit alone cannot count as a lethal threat. The paired cases do not require the player to keep material or allow damage. The [replay tests](../../tools/test_dupre_danger_controls.py) check the legal root sets, mirrored results and concrete lines in both colors at both HP levels.

## How to use the controls

1. Before timing, add mixed-king positions and ordinary development turns from the packed pool. Freeze the entire manifest, actor, seed, context, work and grading rules. Include the existing Cannon 158 defense as a regression. Keep Wraith 42 as an immediate safety check with the trade reported separately. Never use a proposed solution as input to search. Feed the player only the position and public context.
2. Keep the [combined player](combined.md) in both arms. Toggle only the search for a terminal action by the actor at the end of ply three. Require a legal, settled, deterministic win before claiming a lethal reply. Count every additional resolution. Preserve conditional estimates and explicit uncertainty for chance or unresolved choices. A fourth move in an extended line does not earn four completed plies.
3. Compare two 840-resolution repeats, three seven-second repeats with alternating order and a complete three-ply search without either cap. Require agreement on the first two iterations and replay any changed timed selection at matched work. Check no false lethal claims on the two-HP controls and no new avoidable immediate losses. Count four-ply saves and losses separately, by motif. A move outside a surviving set needs a replayable refutation. For a new tactical gain, require success in at least two timed repeats and verify the same defense in the complete search.
4. Report the extra cost and any loss of completed depth on ordinary boards. Keep the check experimental if gains occur only on previously studied examples, if a new loss appears, or if timing noise prevents a clear comparison. These controls do not award M4 planning credit or justify a live rollout.

## Reproduction

Use Godot 4.5.2 from the project root. Regenerate to a temporary file. Keep the locked evidence unchanged when investigating a discrepancy.

```sh
out="$(mktemp -d)"
"$GODOT" --headless --path . --log-file "$out/rules.log" --script res://tools/dupre_danger_controls.gd -- "$out/controls.json"
cmp tools/dupre_danger_controls_v1.json "$out/controls.json"
GODOT="$GODOT" python3 -B tools/test_dupre_danger_controls.py
```

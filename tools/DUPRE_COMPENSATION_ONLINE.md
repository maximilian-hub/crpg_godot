# Does checking compensation change the move within seven seconds?

**Not on this panel. Park the experiment.** The online check changed the completed Wraith decision, but none of the ten matched seven-second pairs selected a different move. “Online” means during the challenger's decision, sharing its real clock and simulation budget. It does not mean deployed in the game or accessing a network service.

| Position | Seven-second choice, both arms in both pairs | What we learned |
|---|---|---|
| Laptop Cannon 158 | Ba6 | Quiet defense retained, no compensation simulations |
| Laptop Slime 85 | Rf4–g4 | Same ordinary rook choice; the check didn't trigger. Not proof of improved exchange judgment |
| Android Wraith 42 | Bishop hit b4–e1 | Both stopped at depth two. The experimental arm found an escape in unfinished depth three, correctly did not publish that score |
| Classic queen offer, enemy at 2 HP | Qd3 hits h7 | Known three-ply win against every reply preserved; +999,997 |
| Same board, enemy at 3 HP | Same queen hit | +30, **not a proven win**. Both still chose it; no evidence of better play. Different from ordinary depth three's +60 alternative in the earlier audit |

Uncapped on Wraith: the terminal-leaf reference chose the bishop hit (6,353 resolutions, 9.49 s). The experimental arm chose Qxg4 (6,399, 8.93 s); both reported −180 for their chosen line. The latter spent 96 extra probe resolutions and 84 ms confirming a defense; a changed alpha-beta traversal explains why total work rose by only 46. One duration per uncapped arm does **not** demonstrate a speedup. The timed probes took 76–104 ms on Wraith. This was headless, not a rendering or device benchmark.

The legal defense was Ke2 after accepting the queen and taking a second bishop hit. All 52 immediate Black replies after Ke2 failed to win or recover enough material to bring Black's net loss below a rook. That is evidence about **this continuation**, not all attacking plans or whether the original sacrifice was sensible. The player regards it as a reasonable practical attack, and the Android export has no issue note. Don't grade switching to Qxg4 as a strength gain.

## What counted as evidence

Only the separate experimental depth-three challenger cares about this pattern: an actual nonterminal king HP loss at the root, an opposing reply that removes an original rook/queen, then another nonterminal king HP loss with a net material deficit of at least a rook. Require alternating decisions from the settled core. Keep the normal terminal-leaf check first. On qualifying leaves, try at most two legal defenses, king actions first, stable within groups. For each, enumerate the attacker's **full legal replies**, resolving autonomous effects and secondary choices normally. A terminal defensive result can settle a branch early; otherwise a defending line has to survive all replies without sufficient immediate material recovery. A win/loss is a rules result, never inferred from HP geometry. The leaf cap is 96 additional transitions per candidate leaf, not per decision; it is independent of traversal order. All are charged to the shared search clock/work limit. Running out of the local cap yields unknown, and global timeout/invalid resolution abandons the iteration.

As an experimental preference only, a witnessed escape discounts **one pawn** from the attacking heuristic leaf. No root veto; no change to terminal scores, attack rules, or shipping evaluation weights. No penalty for unknown evidence. On the three-HP control two probes remained unknown. A one-pawn discount and the chosen horizons are not calibrated policy. The ordinary sandbox brain already has a narrower loss-and-rescue comparison in its timeout fallback; this tests whether the *depth challenger* gains from additional simulations, not whether production detects hanging queens. See the [production evidence](DUPRE_FALLBACK_EVIDENCE.md) and the [preceding trade audit](DUPRE_QUEEN_TRADE.md).

## Reproduce

From the game root (laptop Slime recording in saved_matches), run serially:

```sh
python3 -B tools/study_dupre_compensation.py --godot "/path/to/Godot" --out /tmp/dupre-compensation-new
"/path/to/Godot" --headless --path . --script res://tools/test_dupre_compensation.gd -- /tmp/dupre-compensation-new
```

Both arms receive positions only, never the next recorded move, desired outcome, or note. Two pairs per board, reversing arm and board order, plus one uncapped Wraith comparison. No holdouts opened. Full [scorecard](dupre_compensation_results.json). Focused checks cover known exact sacrifice values, HP controls, independent replay of every answer to the witnessed escape, work/timeout/invalid branches and root immutability. The original terminal-leaf checks also run independently.

**Next:** use one player-reviewed good sacrifice and one avoidable material loss from different positions, with the defender's reply and a plausible alternative. Existing unreviewed Android exports remain valuable for replay facts and timing, but their move-quality labels should not drive policy without corroboration. No need for a batch, and no reason to tune this case again while waiting.

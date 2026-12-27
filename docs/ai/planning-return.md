# Dupré • What seven plies actually added

[Roadmap](../../AI_ROADMAP.md) · [Lab build](lab.md) · [Session comparison](session-2026-12-22.md) · 23 December 2026

## 3d.3h.1 · Repeat the planning exam

**Both arms met every safety objective. Neither earned incremental M4 credit.** In Cannon 158 both depths found Ba6 and answered Qb8 with the only immediate escape. At seven Dupré predicted that exact sequence, including the later loss. At four he expected White to take the bishop. He had found the defensive idea by depth three.

[M4 v2](../../tools/dupre_m4_protocol.json) remains intact. This [transfer test](../../tools/dupre_engine/planning/protocol.json) uses the signed lab player, which differs from M3 in its score, ordering, terminal checks, promotion support, public inputs, controller and deadline reserve. The four-ply control changes one depth constant in a temporary copy. Each arm played all seven boards three times in rotating order, at Maximum, without a book, through actual Godot CPU submissions. All original positions matched their historical hashes. The public versions differed only in the replacement random streams. They match the seven published development boards.

We sealed [42 decisions](../../tools/dupre_engine/planning/decisions.json) before generating challenges. Each [fresh answer](../../tools/dupre_engine/planning/responses.json) had its own seven seconds and saw only the new board. The [first scorecard](../../tools/dupre_engine/planning/first/results.json) includes 34 reference searches and 15 independent shallower comparisons. The [repeat](../../tools/dupre_engine/planning/results.json) needed 32 and 14 respectively. Both replayed the identical 47 lines through 175 primary actions under the pure rules. An extra terminal check can add one action to a forecast. It contributes no completed ply.

| Question | Up to four plies | Up to seven plies |
|---|---:|---:|
| Original decisions safe | 21/21 | 21/21 |
| Ordinary searches reaching cap, first and repeat | 15/15, 15/15 | 14/15, 15/15 |
| Other decisions | 6 verified immediate wins | 6 verified immediate wins |
| Timely commitments including fresh responses | 27/27 | 27/27 |
| Median original decision, first and repeat | 14 ms, 15 ms | 316 ms, 319 ms |
| Total wait for 21 originals, first and repeat | 0.37 s, 0.40 s | 26.45 s, 25.96 s |
| Forecast setup plus successful fresh answer | 6/6 | 6/6 |
| Motifs with new evidence over the preceding completed depth | 0 | 0 |

All first moves and all 12 fresh answers agreed across runs. On the first pass Cannon 34 ran out of search time once at six, retained the completed Qd6 and committed at 6.896 s. The repeat reached seven every time on this board. The slowest move took 6.759 s. The repeat used project-relative paths in the receipt so the protocol can travel with the project. Both sets of timing evidence are preserved. These familiar diagnostics cannot establish a representative depth or win rate.

- **Cannon 158** · Ba6 holds against all 61 immediate setups for the required two enemy turns. Of 55 legal answers to Qb8, only Bc8 survives the next reply. In a separate full-window search with three plies remaining, Qxa6 scored slightly higher than Qb8. With six remaining, Qb8 tied Qxa6, Qc7 and Qd8 for the best opposing result. Only the longer player predicted Qb8.
- **Corrected promotion** · c7 secures first promotion. All four replies tied at both remaining depths. The forecast expected Kg8. After the adversarial …f2 all six fresh decisions executed c8=Q. The idea was already visible at depth three.
- **Cannon 34** · Qd6. Neither predicted a high-value shot by Black. Keep the choice for independent review below.
- **Race and Win 44** · Both terminal victories taken in all trials. **Quarterly 100** · Ke2 held through impact. **Wraith 42** · King survived. The queen could fall to g4–e6. Preserve the trade as an ungraded question.

## 3d.3h.1b · Is the exam right to ask for a shot?

The [Cannon 34 check](../../tools/dupre_engine/planning/pressure.json) gave all 73 first moves full scoring windows at every depth. At seven, Qd6 and Qe7 scored +70. Ke7 and the best five immediate shots scored +60. Ten points are worth one pawn in this evaluation. Ordinary search returned the same maximum using 7,599,636 simulated commands against 43,883,994 in the open-window analysis. This ratio measures the cost of ranking all the losing alternatives on this board. It is separate from the roadmap speed target.

Ten new six-ply opponent searches reproduced these first-move scores with the perspective reversed. In deeper follow-ups, White answered Qd6, Ke7 and all five leading shots with Bxf6. We allowed fresh seven-ply searches to complete without a clock, using the same prompt policy, and replayed the choices and forecasts in Godot. These are challenges to the original decisions. They cannot replace the sealed lines.

| Continuation | Actual damage and counterplay |
|---|---|
| [Five strongest immediate shots](../../tools/dupre_engine/planning/impact.json) | The a5 and e4 shots hit one white pawn each. The f3, e3 and g3 shots hit two each. White took the knight before impact. |
| Ke7, Bxf6, [offered shot on d2](../../tools/dupre_engine/planning/impact.json) | White hit the Cannon King, then saved the king and queen. The shot hit one pawn. |
| Ke7, Bxf6, [Dupré's own shot on g2](../../tools/dupre_engine/planning/corner-results.json) | The target area held two pawns, a knight and a rook. The fresh continuation saved the rook and lost a pawn and the knight. A second line explicitly tried h4 and Rh3. Nf3 was unavailable, with f3 occupied. A new White decision replaced that illegal suggestion. The same two pieces fell. |
| Qd6, Bxf6, Qxf6 | White summoned a bone pawn on b7. Black fired at e3, allowing the pawn to take the a8 rook. |

### Why investigate ties?

At that last position, [another full-window comparison](../../tools/dupre_engine/planning/rook-results.json) verified the rankings. At six plies Ra7 and Rb8 led. At seven, both tied the e3 shot, which came first. All three scored +50 for Black. Each fresh six-ply opponent search agreed. We then played ten more uncapped turns at up to seven plies per decision in each branch. Every mortar had landed at the common endpoint. Both kings retained the same HP across all three branches.

| Black's choice | Rook survived | White pieces struck by Black's e3 mortar | Next assessment for White |
|---|---|---|---:|
| Shoot immediately | No | Two pawns | +30 |
| Ra7 | Yes | Two pawns and two bone pawns after firing later | −10 |
| Rb8 | Yes | Two pawns and two bone pawns after firing later | −10 |

This evidence favors testing a generic tie-break. In particular, try searching the previous completed best move first. A later move must prove an improvement to replace it. A bound alone cannot show equality. Measure how many other choices change, especially openings, promotions, tactical saves and interrupted searches. All lines above share one evaluator. The best long-term move remains unproved.

## 3d.3h.1c · Prove both sides of the loss

The [offline strategy finder](../../tools/dupre_engine/proofs/finder.cpp) produced a strategy for White to win within six actions in both Cannon 158 and Quarterly 100. It separately produced a strategy for Black to avoid defeat through five. That brackets the exact result with optimal play. The winning strategies include **every** legal Black alternative. The survival strategies include **every** legal White alternative. The [independent referee](../../tools/dupre_engine/proofs/proof.gd) reconstructed each branch with the pure core. An option is controlled by the player who actually chooses, including when a move causes a reaction for the other player. The role can change between a primary and its subchoice. Turn passes and settlement cost zero plies.

- In Cannon 158 all 13 alternatives to Ba6 lost within four actions. After Ba6 the proof selected Qb8. Black's survival proof selected Ba6. Even after Bc8 White forces the win in three more actions.
- In Quarterly 100, Ke2 also plays for the longest resistance. Qc1 forces the eventual win. Other moves may delay as well.
- Both initial positions and their prefixes after two and three actions have matching upper and lower bounds. The [28 verified trees](../../tools/dupre_engine/proofs/claims.json) also cover duplicated grants, both sides, promotions, retained turns, different kings and a hidden knight defense. The referee checked 14,594 primary actions and 200 prompt options, reaching 7,974 endpoints. The optimized and sanitizer runs matched. All 28 one-command-short attempts withheld the proof. Twelve damaged claims failed.

Each positive token selects a legal option by its one-based position at a claimant node. Each negative token binds the number of alternatives the referee must replay at the other player's node. A result gets credit only after the entire strategy has replayed. A missing certificate is inconclusive. Order hints and the final threat filter can miss a solution. The referee never uses either. The finder has no role in ordinary player decisions.

## Reproduce

Use the [engine setup](engine.md#reproduce) with the `finish` revision and [install the lab](lab.md#verify-or-rebuild) on the original development Mac. Use a fresh output directory for each step. The first command here times the release. Keep other heavy workloads stopped. The later offline diagnostics can take several minutes. Use `$work/base` for the independently reconstructed baseline and `$work/engine` for the build from the archived source.

```sh
python3 -B tools/time_dupre_planning.py --godot "$GODOT" --engine "$work/engine" --out "$work/plan"
python3 -B tools/dupre_planning.py --godot "$GODOT" --engine "$work/engine" --out "$work/plan"
python3 -B tools/check_dupre_planning.py --godot "$GODOT" --engine "$work/engine" --out "$work/plan" --grade "$work/grade"
python3 -B tools/dupre_planning_offense.py --engine "$work/engine" --initial "$work/plan" --out "$work/roots"
python3 -B tools/review_dupre_offense.py --godot "$GODOT" --engine "$work/engine" --initial "$work/roots" --out "$work/pressure"
python3 -B tools/dupre_offense_impact.py --godot "$GODOT" --engine "$work/engine" --trial "$work/pressure" --out "$work/impact"
python3 -B tools/review_dupre_corner.py --godot "$GODOT" --engine "$work/engine" --trial "$work/pressure" --out "$work/corner"
python3 -B tools/review_dupre_rook.py --godot "$GODOT" --engine "$work/engine" --trial "$work/corner" --out "$work/rook"
python3 -B tools/dupre_proofs.py --out "$work/finder"
python3 -B tools/dupre_proofs.py --sanitize --out "$work/debug-finder"
python3 -B tools/check_dupre_proofs.py --godot "$GODOT" --engine "$work/engine" --baseline "$work/base" --finder "$work/finder" --debug "$work/debug-finder" --out "$work/proofs"
python3 -B tools/test_dupre_planning.py
python3 -B tools/test_dupre_proofs.py
```

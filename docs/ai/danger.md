# A fourth move Dupré needs to see

[Current work](current.md) · [Frozen survival tests](danger-controls.md) · [Main results](../../tools/dupre_danger_results.json) · [Cost experiment](../../tools/dupre_danger_window_results.json)

**Keep the king-danger check in the offline challenger.** It found a defense against a new rook trap and recovered the previously studied Cannon defense within seven seconds. It can still miss both on a shorter budget. This test gives evidence of better tactical judgment and does not establish general playing strength. Live Dupré is unchanged.

## The new save

White has a one-HP king on a1 and a knight on b5. Black has a king on b3, rook on h4 and pawn on d6. The three-ply reference took the pawn with **Nxd6**. It expected the rook to move to h5. Black can instead play **Rh1**. The [independent replay](../../tools/dupre_danger_audit.gd) found a winning reply to all 11 defenses. Moving the knight lets the rook take the king. Moving to a2 or b2 lets the black king take it. Moving to b1 loses to the rook.

The candidate played **Nc3**. If Black takes the knight, White can escape to a2. If Black plays Rh1, the knight can interpose on b1. The frozen checker also accepts Na3 and Nd4. Every one of these moves survives through four primary actions. Survival beyond that point is open.

When the same king has **two HP**, both versions take the pawn. The extra check distinguishes a hit from a kill. It also lets both players offer a queen on b1 in the separate one-HP blocking test. Neither player was told to preserve a piece or to play any particular move.

## What changed in seven seconds

The [runner](../../tools/run_dupre_danger.py) locked 24 development boards, both arms, scoring rules, public contexts and input hashes before play. Two 840-resolution repeats preceded three serial seven-second repeats and one complete three-ply run per arm. The order of boards and arms rotated. The initial decisions total 288 with another 24 actual retained turns. Only the three timed repeats enter the table.

| Test | Reference passes | King danger passes | Criterion |
|---|---:|---:|---|
| One-HP knight trap, both colors | 0/6 | 6/6 | Hold through four actions |
| Other synthetic controls | 30/30 | 30/30 | Same, including both HP settings |
| Cannon 158 | 0/3 | 3/3 | Survive all opposing setups in the earlier rules probe |
| Wraith 42, Minotaur 48 | 6/6 | 6/6 | Immediate safety |
| Quarterly 100 | 3/3 | 3/3 | Survive to impact |
| Promotion and grant | 6/6 | 6/6 | Execute the winning second move |
| Both direct wins | 6/6 | 6/6 | Verify and execute the win |
| Four ordinary boards | 12/12 | 12/12 | Immediate safety only |
| **Total** | **63/72** | **72/72** | Repeated development checks |

There is **one new tactical idea** in the nine extra passes. The mirrored knight trap accounts for six. The remaining three repeat the [known Cannon case](../../tools/DUPRE_CANNON_BA6.md). Both versions survived the immediate replies on all 72 timed decisions. The difference shows up one turn further out. A fourth action checked at a leaf never earns a fourth completed ply. Neither a terminal reply nor a repeated defense earns M4 planning credit.

### Where the clock still matters

- **Cannon 158** went from Bxe4 to Ba6. Bxe4 loses to the Qb8 setup. Ba6 held against every tested setup. Its median cost rose from 986 to 3,967 ms. On the 840-unit budget both played Bxe4. At that cap the candidate had yet to complete the third ply.
- **Wraith 42** finished three plies once in three runs with the reference and zero times with the candidate. Two reference decisions came from comparisons of fully evaluated moves within an unfinished iteration. The candidate played the bishop attack from its last completed depth. The uncapped versions made the same respective choices. Both pass immediate safety. The value of offering the queen remains unresolved.
- **Ordinary turns** reached three plies 12/12 in both arms. The median Italian increased from 4,905 to 6,606 ms. The largest thinking overrun in the main run was 2.147 ms. A late result never earned depth credit.
- **Equal work** tells a different story. The [grader](../../tools/grade_dupre_danger.py) replayed every timed disagreement with both arms given the smaller observed work allowance. At 170 and 206 units both took the pawn. At 792 both chose Bxe4. The candidate had only completed two plies in all three cases. Wraith still differed at all three matched caps. The timed saves require enough work to reach the decisive comparison.

## What the engine actually proves

Each arm keeps the [combined player](combined.md), full primary move generation, promotion planning, terminal distance, immediate verification and the same timeout policy. The [candidate](../../tools/dupre_danger_probe.gd) screens a position after three primary actions for a possible lethal attack. It regenerates the actual actor's legal actions and asks the core to resolve a candidate. Only a settled, deterministic win qualifies. A prompt, a sampled prefix, a changed random stream, a draw and a damaging but nonlethal ability cannot supply the fourth move. The check charges a resolution for each attempt. Earlier choices resolved by policy remain assumptions in the recorded search. An unsuccessful screen leaves the static estimate in place. It cannot establish safety against every ability or delayed interaction.

The repeated fixed searches agreed after removing timing. Both arms agreed on the first two iterations wherever completed. All partial comparisons reproduced in the complete searches. Regenerating the legal routes and reapplying them confirmed all 1,459 fourth-action wins encountered in the twelve small uncapped searches, including losing branches the player avoided. A survivable first move can still have losing continuations after a bad defense.

## Saving work with alpha-beta

The [follow-up](../../tools/dupre_danger_window.gd) exploits a property of this specific extension. The actor at a leaf can only gain from finding an immediate win. If that actor is maximizing and the static score already reaches beta, an improvement cannot undo the cutoff. If the actor is minimizing and the score is at or below alpha, the same logic applies. Use the actual actor even after a forced pass. Always check the opposite boundary, where a lethal move could reverse the choice. This argument does not extend to a general exchange evaluation.

Across the same 24 uncapped initial decisions, the filter skipped 10,263 of 12,997 screens. It reduced fourth-action simulations from **3,633 to 900** and total resolutions from **22,773 to 20,040**. That is 75% of the extension work and 12% of total work. The executed moves, completed values, forecasts and exact root values held. Six upper bounds on Wraith became less precise. Each remained at or below the selected value. Keep bounds distinct from exact scores when using a partial search.

The Italian needed two extra resolutions instead of 644. Wraith dropped from 654 to seven. Cannon still needed 639 of 680. Most of its extra work survives this optimization because the new scores also change which earlier branches get pruned.

### Does it save time?

The [cost pilot](../../tools/run_dupre_danger_window.py) compared the two versions of king danger on six boards selected after seeing the work totals. Each had two matched 840-unit repeats and three new serial seven-second runs. Board order rotated. The order of the two batches reversed on the middle timed run. Medians below come from these paired runs only.

| Position | Without filter, ms | With filter, ms | Completed three plies |
|---|---:|---:|---:|
| Knight trap, White | 183 | 173 | 3/3 each |
| Cannon 158 | 3,405 | 3,414 | 3/3 each |
| Wraith 42 | 6,574 | 5,382 | 2/3 → 3/3 |
| Italian | 5,100 | 4,196 | 3/3 each |
| Leviathan 22 | 1,162 | 1,161 | 3/3 each |
| Two-HP queen block, White | 992 | 627 | 3/3 each |

The geometric mean of the six median ratios was 1.16×. All 18 paired timed moves agreed. The filter finished all 18 three-ply comparisons. The unfiltered version finished 17. Unfiltered Wraith completed twice here after missing all three in the main study. Host speed varied. These selected examples support keeping the filter for offline work. They cannot support a general speed claim or a release decision.

The next study will measure the cost of running the search and rules together in a compact native representation. Keep the slower version available to check results. Preserve the earlier public reference, the [planning exam](../../tools/DUPRE_FORESIGHT_EXAM.md) and all held-out player games.

## Reproduction

Run from the project root with Godot 4.5.2. The recorded host was an Intel Mac. Use fresh directories. The [rules controls](danger-controls.md#reproduction) regenerate separately. The scripts only use packed development data. The grader sees answers after all primary batches are locked.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_danger.py --godot "$GODOT" --out "$out/run"
python3 -B tools/grade_dupre_danger.py --godot "$GODOT" --out "$out/run" --report "$out/report"
python3 -B tools/run_dupre_danger_window.py --godot "$GODOT" --out "$out/run" --report "$out/pilot"
"$GODOT" --headless --path . --log-file "$out/test.log" --script res://tools/test_dupre_danger_probe.gd
python3 -B tools/test_dupre_danger.py
```

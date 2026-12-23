# Dupré • What did the Slime worker foresee?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Planning rules](../../tools/dupre_m4_protocol.json) · [Results](../../tools/dupre_native/slime/planning.json) · 22 December 2026

**The original Slime worker preserved the earlier tactical results. M4 remains open.** Both test replies that were missing from the displayed forecast tied for the opponent's highest score in separate searches. Dupré handled each reply when it happened. Both defenses were already available at three plies. There is no new planning credit.

## Five reachable positions

The [background worker](native-slime.md) always requests five plies. We kept that setting and recorded its completed iterations at three, four and five plies when available. Each of two separate headless Godot processes played three trials per position under the seven-second ceiling. We saved all 30 initial decisions before introducing the challenges.

| Position | What happened in all six trials |
|---|---|
| Cannon 158 | Ba6 kept the king alive through the next two opposing actions. The longer line still forecasts a loss. |
| Cannon 34 | The player chose Qd6. No friendly mortar shot appeared in the forecast. |
| Promotion | c7 secured first promotion. The forecast included c8=Q. |
| Race | The immediate win ended the search at one ply. |
| Quarterly 100 | Ke2 survived to impact. The search also found the eventual loss. |

All 24 ordinary searches finished five plies. All six race trials took the immediate win. The slowest decision took 364 ms on this Intel Mac. Godot checked the played commands and we compared the earlier iterations to the [Quarterly reference](native-quarterly.md). A terminal check can add a sixth action to a forecast without completing a sixth ply. **Win44 and Wraith 42 are unsupported.** Both returned unsupported again. The two packed Slime positions are separate development cases outside this seven-position panel.

## A single line can hide tied replies

After each first move we reconstructed the opponent's position in Godot and searched **every legal reply** with a full scoring window and four plies remaining. This was an untimed diagnostic. It cannot establish the exact bounds seen inside the original timed search. It shows whether the original forecast and the test reply earned the same score under a common search.

| Position | Forecast reply | Test reply | Replies tied for best | Fresh answer |
|---|---|---|---|---|
| Cannon 158 after Ba6 | Qxa6 | Qb8 | 4 of 61 | Bc8 |
| Promotion after c7 | Kg8 | f2 | 4 of 4 | c8=Q |

- In Cannon 158 the other two leaders were Qc7 and Qd8. All four scored +999,995 for the attacking side, a predicted win within five more actions including the terminal check. After Qb8, Bc8 is [the only immediate holding move](../../tools/DUPRE_CANNON_BA6.md). The line then continues Qxc8, Kd7, Qxd7. Meeting the first threat still leaves another.
- In the promotion race all four replies scored −90 for the defending side. The forecast chose a king move. When the pawn advanced instead, the CPU promoted to a queen and Godot verified the piece on the board.

We gave the answering player a fresh seven-second budget once per challenge per batch. It saw only the resulting position. Both answers also appeared in separate searches with just the three plies that would have remained after the first move and reply. The CPU refreshes its public random streams on a new turn. Neither case sampled randomness, and the fresh and original streams produced identical searches.

**Engineering implication.** Preserve the original predicted line for grading. When assessing a disputed forecast, also ask which credible alternatives tied for best, and test whether the remaining depth can answer them. Full-window analysis stays offline. A future planning test should include a position where extra depth reveals a needed response that the shallower player genuinely misses. Keep these two positions as controls for adaptation.

## Reproduce

Run after the [material comparison](slime-material.md#reproduce). The [planning runner](../../tools/check_dupre_slime_planning.py) uses its unchanged control worker, checks the earlier proofs and writes fresh results outside the project.

```sh
python3 -B tools/check_dupre_slime_planning.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --cargo "$work/cargo" --out "$work/slime-planning"
python3 -B tools/test_dupre_slime_planning.py
```

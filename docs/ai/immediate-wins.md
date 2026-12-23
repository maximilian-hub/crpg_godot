# When Dupré can finish thinking after one ply

[Current work](current.md) · [Search trial](../../tools/dupre_win_probe.gd) · [Recorded decisions](../../tools/dupre_win_results.json)

**Keep this option in the offline challenger.** It played both immediate wins in every trial, with no false early returns on the five controls. The [live opponent](../../AI_OPPONENTS_CURRENT_IMPLEMENTATION.txt) has its own tactical checks and remains unchanged.

## Waiting time

Median time inside the headless CPU's think call, in milliseconds, across three seven-second trials per arm. The first iteration includes legal generation, public snapshot and import. The last column includes verification and handing the answer back to the CPU. Execution, animation and independent grading happen afterwards.

| Position | Plain first iteration | Plain decision | Trial first iteration | Trial decision |
|---|---:|---:|---:|---:|
| Cannon 44, Black Rxe1 | 84 | 7,002 | 104 | 106 |
| Original pawn race, White cxb7 | 7 | 244 | 10 | 11 |

The trial checked all 37 legal Cannon actions and replayed one. In the race it checked 11 and replayed one. The first comparison already selected the same winning move as the longer search in both positions. The trial reports **one completed ply**. The two savings of 6.896 s and 0.233 s are differences between medians. Neither gives an encounter-wide speed estimate or a playing-strength result.

## Proof and interruption

1. Finish the entire first iteration. Require terminal distance scoring, the actor's maximum one-action score of 999,999, one move in the line and an exact result for that move.
2. Match the piece, kind, origin, target and full path against the legal actions at the root. Charge another primary resolution and replay it through the core without automatic policy answers. Require completion, the actor as winner, unchanged random streams and a matching score inside both budgets. A pending prompt disqualifies the move. Other roots can have prompts. The pawn race includes a separate promotion.
3. On interruption retain the previous committed result. A failed check cannot certify the outcome. An earlier incomplete comparison still uses the usual fallback. Preserve the existing [timeout policy](ordering.md) when deeper work continues.

The [native tests](../../tools/test_dupre_win_probe.gd) cover both colors, two winning roots in reversed orders, work and injected clock boundaries, draws, losing results, a changed path, bounds, flat scoring, a delayed Archer attack, five pending choice types and six volley seeds. Four samples killed the king. None could certify a deterministic win. All 310 checks passed.

## Cost and controls

All ten fixed-work control pairs agreed on every search field except timing and the extra trial flag. The five controls reached the verification step zero times. Maximum observed overrun across the timed decisions was 38 ms. A cooperative clock check cannot interrupt a single core operation.

| Control | Plain median ms | Trial median ms | Observation |
|---|---:|---:|---|
| Corrected race | 115 | 104 | Both advanced the pawn and finished four plies. |
| Minotaur charge | 7,003 | 7,001 | Both charged b8. |
| Quarterly knight grant | 1,104 | 1,010 | Both executed the grant and kept the turn. Immediate safety remains unresolved on a retained turn. |
| Quarterly pending impact | 5,999 | 7,001 | Both chose Ke2. The third trial finished four plies versus three. |
| Italian opening, book off | 7,002 | 7,007 | First trial differed, d4 at two plies versus Bg5 at three. Both survived the immediate replies. |

Swapping the search versions while fixing each of the four differing work totals reproduced the corresponding depth and move every time. In the Italian position both chose d4 at 2,510 resolutions and Bg5 at 2,735. This identifies the effect of reaching different depths. It does not identify why throughput varied.

**Quarterly follow-up.** After observing the timing gap, repeat the complete fourth iteration in four alternating pairs with no clock. All eight searches used exactly 4,544 resolutions and matched on every non-timing search field. Medians were 2.822 s plain and 3.006 s with the check, a 6.5% increase. The ranges overlap substantially. Keep ordinary-turn overhead open for a larger controlled benchmark before integration.

## Reproduction

Godot 4.5.2 headless on an Intel Mac, revision `88458b9` plus the local changes pinned by the scorecard. Use only packed development positions. The [runner](../../tools/run_dupre_win_probe.py) rotates case order and swaps which version runs first. It locks two 840-resolution repeats and three timed repeats, 70 decisions in total. The [grader](../../tools/grade_dupre_win_probe.py) checks committed outputs and verifies distinct played moves independently. The four matched-work replays and eight Quarterly follow-ups are separate from the original trials.

Run serially from the project root.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_win_probe.py --godot "$GODOT" --out "$out/run"
python3 -B tools/grade_dupre_win_probe.py --godot "$GODOT" --out "$out/run" --report "$out/report"
"$GODOT" --headless --path . --log-file "$out/guards.log" --script res://tools/test_dupre_win_probe.gd
python3 -B tools/test_dupre_win_probe.py
```

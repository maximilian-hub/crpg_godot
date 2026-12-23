# When can Dupré stop thinking?

[Active work](current.md) · [Paired decisions and proofs](../../tools/dupre_combined_results.json) · [Offline player](../../tools/dupre_combined_probe.gd)

**Keep promotion planning and immediate-win verification together in the offline challenger.** The combined player stopped on all 40 deterministic victories across the fixed and timed trials. It never stopped on a forecast that needed a second turn. The live opponent still uses the current promotion policy. This study measures pacing on known positions. General search speed, campaign strength and the two-plan exam remain open.

## Where time came back

These are median thinking times for the winning decision in three paired seven-second runs per board. The reference already [plans promotions](promotions.md). Both arms use the same clock and charge for all choices. Only the candidate [checks for a win](immediate-wins.md) after completing the first iteration.

| Winning decision | Reference ms | Combined ms | Reference work | Combined work |
|---|---:|---:|---:|---:|
| Cannon 44, Rxe1 | 4,644 | 37 | 3,993 | 38 |
| Original pawn race, Kxb7 | 147 | 11 | 240 | 16 |
| After knight promotion, White | 34 | 4 | 75 | 7 |
| After knight promotion, Black | 37 | 4 | 75 | 7 |
| After queen promotion, White | 213 | 10 | 472 | 20 |
| After queen promotion, Black | 239 | 10 | 471 | 20 |
| After Quarterly grant, White | 193 | 11 | 445 | 21 |
| After Quarterly grant, Black | 216 | 12 | 445 | 21 |

Cannon 44 saved 4.607 seconds. The reference explored 315 promotion answers deeper in the tree after already seeing the winning capture. The combined player settled all 37 legal first moves, replayed the exact winning route once and stopped. In the pawn race, all 11 legal moves, four options for a different pawn move and the replay cost 16 resolutions. The fourth ply in the reference carried no useful new information on either board. The combined player gets credit for **one completed ply**.

**An actual second turn matters.** On the knight board, the one-ply search preferred a queen. At two plies Dupré found b8=N followed by Nxa6. He made the promotion, waited for the forced pass, then searched from the new board using the same player. The second decision took seven resolutions, including the confirmation. The same sequence worked with colors reversed. Across all 18 timed second decisions the median fell from 196 to 10 ms. The first decision still has to find the setup.

## What stayed intact

- Both versions passed all 24 timed attempts across eight mirrored controls. These include two different winning promotions, king escapes where promotion loses, and the Quarterly grants. The two colors and three repeats measure consistency. They do not represent 24 independent ideas.
- In the corrected pawn race both played c7 and passed the four-ply race test. In Quarterly 100 both played Ke2 and survived through the delayed impact. Both openings passed immediate safety. This says little about the strategic merit of either opening move.
- Each 840-resolution run had 20 decisions per arm. After removing timings, the second run reproduced the first exactly. The two arms also agreed on every search field for moves that continued play. On winning turns they agreed on the first iteration and the executed route.
- Of 100 combined decisions, 40 ended on a verified win. The other 60 continued. The [independent grader](../../tools/grade_dupre_combined.py) replayed the distinct first moves and reconstructed the six distinct retained positions before resolving the actual second moves. No sampled outcome entered a proof.

## What still costs time

Both versions needed the full clock in both openings. Each completed three plies in five of six timed opening searches. The Italian produced both disagreements. In trial two the combined arm reached two plies to the reference's three. Trial three went the other way. Swapping the work limits reproduced all four outcomes. At 1,023 and 2,556 resolutions, Dupré played d4. At 3,503 and 3,896 he played Bg5. A slow run can still change the move.

The largest measured overrun was 64.288 ms on the combined gambit search. The clock is checked between operations. An overdue operation can delay returning the already-completed decision. No late iteration received credit.

### Equal-depth diagnostic

After the timed runs, each version completed four more searches per board without a clock, alternating who went first. All eight searches per board agreed on work, move and every non-timing search field apart from the check flag. The table gives the medians in milliseconds for the initial decision only.

| Board | Plies | Work | Reference ms | Combined ms |
|---|---:|---:|---:|---:|
| Italian | 3 | 2,588 | 11,955 | 12,752 |
| Gambit | 3 | 1,237 | 5,830 | 5,208 |
| Quarterly 100 | 4 | 4,544 | 7,128 | 8,563 |
| Grant as White | 3 | 1,072 | 2,069 | 1,557 |
| Grant as Black | 3 | 1,072 | 1,408 | 1,417 |

The geometric mean of the five reference-to-combined ratios is 1.03×. Individual medians range from 25% faster to 20% slower for the combined player. Timings drifted substantially even in a single arm. The same three-ply Italian search took 10.9 to 19.8 seconds in the uncapped reference runs despite finishing twice inside seven seconds earlier. Quarterly 100 took 2.88 seconds in the timed candidate and 8.56 seconds here. Treat ordinary-turn overhead as unresolved. Repeat with a stable host, interleaved repeats of the same build to measure noise, and device pacing before deployment.

## Execution rules

- Each call to think starts with a fresh ladder inside the clock. Keep the brain, action history, player, model and public information. Discard the previous deadline, work, vetoes, choices, assumptions and forecast. A retained turn gets a new decision budget.
- A primary action, a resolved prompt option and the independent confirmation each cost one resolution. The choice total includes automatic policy answers. The policy counter identifies that subset. Only direct promotion choices branch in this pilot. Comparisons with earlier work counts that bundled other answers would be misleading.
- The replay must resolve the chosen legal path to a deterministic terminal victory without prompts. A score alone, a partial root, a bound, a draw, an unresolved shot, a sampled win or a policy answer cannot qualify. If the replay runs out of time or work, it cannot certify the result.
- [Native checks](../../tools/test_dupre_combined.gd) passed 473 assertions. They exercise both sides, cutoff boundaries during choice and confirmation, actual consecutive promotions by different pawns, cancellation, replacement and a fresh search after expiry. The separate [promotion suite](../../tools/test_dupre_promotions.gd) exercises deferred cancellation and unrelated requests.

## Reproduction

Run from the project root with Godot 4.5.2. The recorded host was an Intel Mac. The [runner](../../tools/run_dupre_promotions.py) takes packed development fixtures only. Fourteen boards, two arms, two fixed repeats and three clock repeats produced 140 initial decisions and 60 follow-ups. Order rotates. Keep the output directory fresh. The grader checks commitments before it replays the answers. The separate cost checks run without a deadline.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_promotions.py --combined --godot "$GODOT" --out "$out/run"
python3 -B tools/grade_dupre_combined.py --godot "$GODOT" --out "$out/run" --report "$out/report"
"$GODOT" --headless --path . --log-file "$out/controls.log" --script res://tools/test_dupre_combined.gd -- "$out/run/panel.json"
"$GODOT" --headless --path . --log-file "$out/promotion.log" --script res://tools/test_dupre_promotions.gd -- "$out/run/panel.json"
python3 -B tools/test_dupre_combined.py
```

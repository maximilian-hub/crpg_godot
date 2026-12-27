# Dupré • Faster full-width search

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#deeper-search) · [Protocol](../../tools/dupre_native/deeper/order/protocol.json) · [Work](../../tools/dupre_native/deeper/order/work.json) · [Tests](../../tools/test_dupre_deeper_order.py) · 23 December 2026

**3d.3f.3 · Offline search experiment**

## Why try these two changes?

In the [first timed study](deeper-timed.md), every supported middlegame timed out before completing seven plies. A good reply to one move often answers several similar moves. The earlier [sibling experiment](../../tools/DUPRE_SIBLING_ORDER.md) suggested that trying that reply first could save the cost of generating or sorting dozens of alternatives. A second opportunity is to spend less time establishing how much worse a losing alternative is.

1. **[Sibling refutations](../../tools/dupre_native/deeper/order/siblings.patch)** remember one reply per actor at each parent. A forced pass can leave the same player on turn. Dupré checks the exact piece, side, command and full route against the current position using the native move generator. He tries the legal move under the current window. A normal alpha-beta cutoff can now avoid constructing the remaining move list. On failure he ranks the rest as before, removing only the one occurrence already searched. Duplicate grants and alternate Skitter paths survive. The hint expires at the end of that parent.
2. **[Principal variation search](../../tools/dupre_native/deeper/order/pv.patch)** adds a narrow window for later moves when at least two plies remain. Integer scores let one point separate beating the current result from failing to beat it. An improvement inside the original window must be searched again before it can replace the incumbent. The dedicated diagnostic that opens all root windows keeps them open. This experiment adds the method to the sibling build.

Both changes preserve the original order at the root, response assumptions, legal routes, verification rules and evaluator. Neither imports a move from another game. No quiet move is removed by a judgment call.

## Completed work

These comparisons finished without clocks. All 193 starts at five and 51 at seven kept their status, exact first-action improvements, chosen move and score at every completed depth. Seven in each group were the expected refusals. The seven-ply study allowed up to 45 million resolutions per position. No accepted start exhausted that allowance. Known short wins still stop early.

| Resolution count on the 22 supported starts | Existing search | Sibling first | Both |
|---|---:|---:|---:|
| Five plies | 2,545,291 | 2,027,249 | 1,785,172 |
| Seven plies | 109,804,673 | 88,919,878 | 80,938,230 |
| Seven, six supported middlegames only | 46,236,943 | 40,955,444 | 37,279,093 |
| Mortar 119 at seven | 38,849,711 | 19,194,579 | 14,836,239 |
| Wraith 42 at seven | 2,961,249 | 9,503,318 | 8,476,792 |

Total work fell 26.3% at seven with both changes. Mortar alone accounted for most of that saving. Nine boards took fewer resolutions, twelve took more and one was unchanged. The combined build made 46,906 narrow probes. Its 740 retries cost 9,303,794 resolutions including descendant work, counted once. These costs are included above. A cheaper node can still make a larger search faster, so work alone cannot select a player.

Godot replayed 887 distinct forecasts covering 2,845 primary actions. Eight final forecasts changed at seven because the order resolved interior ties differently. For example, after Ba6 the original predicted Qxa6. Both new methods predicted Qb8 and Bc8. All versions forecast the same loss on action six. The [earlier full-window check](slime-planning.md) had Qxa6 and Qb8 tied. This change in the displayed line earns no new planning credit.

## Seven-second play

The [timing runner](../../tools/time_dupre_deeper_order.py) held the seven-ply ceiling, job deadline, ordered ticket, public snapshot and no-book policy constant. The control worker matched the earlier seven-ply build byte for byte. Three fresh processes per arm rotated first, second and third. The board order ran forward, reverse and interleaved. No other search or build ran alongside the timed batches. All results below are headless on the same Intel Mac. The tests use a real board and both CPU controllers.

| Measure | Existing search | Sibling first | Both |
|---|---:|---:|---:|
| Seven plies on supported starts in three batches | 36/66 | 39/66 | 45/66 |
| Seven plies on supported middlegame starts | 0/18 | 6/18 | 12/18 |
| Middlegames at seven in at least two batches | 0/8 | 2/8 | 4/8 |
| Sum of search times through ply six on the 18 middlegame starts | 27.39 s | 12.60 s | 12.67 s |
| Total wait through board commitment on those starts | 125.31 s | 103.69 s | 99.52 s |
| Total wait on all 22 starts, batch one | 74.60 s | 64.72 s | 63.79 s |
| Batch two | 74.77 s | 65.29 s | 63.61 s |
| Batch three | 74.68 s | 64.65 s | 63.90 s |

Time through six uses the worker's completed-iteration timestamp including public request preparation. It excludes initial controller setup, polling for the reply and committing the action. The other time figures run from Think through the primary commit. **2.16× faster to six** with both changes translates to **20.6% less actual waiting** on those middlegames. Both versions keep working after the sixth ply. On the full panel, including small positions where the earlier player finished quickly, the reduction in waiting was 14.6%.

The sibling version reached seven on Italian and Gambit. Adding principal variation search brought Wraith 43 and Slime 27 to seven too. All four repeated in every batch. Bones 24 and Grant 27 stayed at six. Debate 33 and Giant 22 still lack native support. The six supported middlegames establish a development comparison on this laptop. This does not settle the representative 90% target or the 10× test against the original December opponent.

The Wraith 42 regression matters. The control reached seven in all three runs. Both new builds fell back to six. The king still played the same first move. The combined search's 26 retries accounted for just 56,314 of the 8,476,792 resolutions here. Inspect the cost of trying a reply before computing ordinary tactical priorities.

## Does it still play safely?

All nine [clocked runs](../../tools/dupre_native/deeper/order/clock.json) preserved the eight-action queen and knight escapes in both colors. Including the replies and extra pursuit turns, 531/531 actions committed on time. The two known forced-pass exceptions invoked the emergency CPU once each per run. There were no other emergencies. The original [occasional deadline miss](deeper-timed.md) still matters. There were three partial comparisons in each new arm, all on the **reply** to Wraith 42. The earlier fully searched result confirmed the switch. We count the answer as six completed plies.

The grader compared completed iterations, exact partial switches and fresh replies with the standalone engine. Godot checked 1,062 immediate outcomes across 30 distinct positions after play, with no new immediate loss. It replayed 371 forecasts containing 1,446 actions.

In a separate [interruption sweep](../../tools/dupre_native/deeper/order/interrupts.json) over the same 2,483 small work budgets on 22 intentionally vulnerable boards, the control lost at 530 points. The sibling arm lost at 382, the combined one at 490. They rescued 148 and 40 points respectively with no new failures relative to control. All rescues were in two mirrored rook traps. These selected interruptions do not measure frequency in ordinary games. The extra narrow probes helped total cost but gave back some earlier progress at small budgets.

Both new builds passed 100 clock, 100 work and 100 cancellation cuts each. Sanitized runs checked 35 bounded and 24 fully open searches per build, with 186 tied comparisons each. No memory or undefined behavior error appeared.

## Does it carry over?

The [second sample](../../tools/dupre_native/deeper/order/transfer.json) reused the 327 public positions locked during the [first playtest review](first-preview-review.md). They come from seven correlated games, one with only two eligible turns. Both builds preserved the original five-ply first choices and scores on every board. Every game used less work in total. Godot checked the 225 distinct changed forecasts in 905 actions. These are known development games. There is no independent strength estimate here.

| Five-ply development sample | Total resolutions | Less on | More on | Median ratio to control | Worst ratio |
|---|---:|---:|---:|---:|---:|
| Control | 61,218,217 | — | — | 1 | 1 |
| Sibling first | 38,195,032 | 235 | 89 | 0.855 | 5.20 |
| Both | 35,458,528 | 245 | 79 | 0.835 | 2.52 |

**Keep the combined build as the research control.** The 42.1% work reduction on this sample is encouraging. The larger Wraith 42 tree and the weaker small-budget performance compared with sibling ordering alone justify a further test before choosing a player. Preserve the installed five-ply release.

## Reproduce

Use the [qualified proof](deeper.md#reproduce) and a new directory for each output. Run the three-way timing test on its own. Allow the underlying trial to finish before running verification jobs. The timing report contains fresh measurements.

```sh
python3 -B tools/test_dupre_deeper_order.py
python3 -B tools/run_dupre_deeper_order.py --godot "$GODOT" --proof "$work/proof" --out "$work/compared"
python3 -B tools/time_dupre_deeper_order.py --godot "$GODOT" --proof "$work/proof" --comparison "$work/compared" --out "$work/clock"
python3 -B tools/check_dupre_deeper_order.py --godot "$GODOT" --proof "$work/proof" --comparison "$work/compared" --out "$work/interrupts"
```

For the optional second sample, supply the original locked public export from the opening study. An updated collection will fail the input check. The tool does not discover matches or read comments.

```sh
python3 -B tools/probe_dupre_deeper_transfer.py --godot "$GODOT" --proof "$work/proof" --comparison "$work/compared" --public "$PUBLIC" --out "$work/transfer"
```

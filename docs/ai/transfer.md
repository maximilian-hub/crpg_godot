# Dupré • Can he see the win and still execute it?

[Roadmap](../../AI_ROADMAP.md) · [Original planning comparison](planning-return.md) · [Session report](session-2026-12-22.md) · 23 December 2026

## 3d.3h.2a · Find plans in actual play

We searched the [seven reviewed games](first-preview-review.md) for wins that require a precise number of primary decisions. The search saw a public board, side and distance. It never consulted the recorded continuation, annotations, private random streams or the player under test. Two neighboring positions from one game cannot establish two independent motifs.

| Exact distance sought | Public starts searched | Winning strategy proposed | Both strategies proved |
|---|---:|---:|---:|
| 3 | 327 | 5 | 2 |
| 5 | 325 | 5 | 2 |
| 7 | 323 | 4 | 1 |

The [first screen](../../tools/dupre_engine/transfer/public.json) limited longer searches to smaller boards. Before collecting any player answers we [extended it](../../tools/dupre_engine/transfer/additional.json) to every remaining position. A failed search yields no conclusion. See [initial results](../../tools/dupre_engine/transfer/public-selection.json) and [extended results](../../tools/dupre_engine/transfer/additional-selection.json).

All five proved starts were Black decisions. Cannon against Necromancer supplied three consecutive Black turns. Quarterly Initiative against itself supplied two. The positions are training examples drawn from familiar games. The length of a proof and the depth of a player's actual prediction are separate facts.

## 3d.3h.2b · Compose new positions

We generated 48 candidates for each of [nine army configurations](../../tools/dupre_engine/transfer/generated.json), alternating the attacking color. Each had a Classic king defending near the edge. The first certifiable pair of strategies within 50,000 commands entered the sample at each distance. Ten candidates exceeded that replay limit, including all nine seven-action Arakne candidates. This left [26 constructed tests](../../tools/dupre_engine/transfer/generated-positions.json), nine at three, nine at five and eight at seven. Army labels describe starting material. The actual tactic can use different pieces. The generator makes no claim that these positions occur frequently or arise from the starting army.

## Two independent bounds

For a win in exactly five, the attacker must have a way to win by five against every defense. The defender separately needs a way to survive through four against every attack. The [offline proof method](planning-return.md#3d3h1c--prove-both-sides-of-the-loss) applies the same logic to three and seven. Choices count for the player who makes them, including an opponent's response during a move. They cost no extra primary decision. Neither search heuristics nor a variation from an evaluator can replace the independent referee.

| Verified trees | Strategies | Primary actions replayed | Prompt alternatives | Endpoints |
|---|---:|---:|---:|---:|
| Public, initial | 4 | 568 | 59 | 309 |
| Public, extended | 6 | 637,493 | 46,241 | 314,316 |
| [Composed](../../tools/dupre_engine/transfer/generated-selection.json) | 52 | 239,900 | 6,316 | 116,933 |

The largest verification exceeded the test runner's previous ten-minute limit. The restart checked the hash of the entire original input, retained the completed search batches and replayed every branch in Godot with a longer allowance. There is no change to Dupré's clock.

## 3d.3h.2c · Separate prediction from adaptation

Under the [frozen player test](../../tools/dupre_engine/transfer/protocol.json), the signed lab worker at Maximum gets seven seconds per decision. Seal three rotations of every first move before generating opposition. Play the regular continuation with fresh decisions from both sides. Separately, try another first defense with a verified guarantee against an earlier loss. Give Dupré only the resulting board. A different defense that never returns control or ends the game cannot provide an adaptation trial here.

We verify the selected primary and the state after the actual prompt choices separately. To count a plan, require a timely completed forecast at the proved distance, the correct winner, three alternating actors at the start, a forced setup and timely execution at that distance in both trials. Record a new prediction only if a separate search one completed ply shorter lacks it. A better forecast is different from proof that the shallower choice failed. Keep the original [M4 v2](../../tools/dupre_m4_protocol.json) result intact.

## What the player did

**Pass on the supplemental planning test.** For each column count a position only when at least two of three rotations met the condition. Every row in the success column needs the setup, prediction and both continuations in the same runs. Repetitions of one position do not become independent successes.

| Source and distance | Tested | Forced setup | Correct forecast | Executed | Also succeeded after a different defense | New forecast over preceding completed depth |
|---|---:|---:|---:|---:|---:|---:|
| Public, 3 | 2 | 2 | 2 | 2 | 2 | 1 |
| Public, 5 | 2 | 2 | 2 | 2 | 2 | 0 |
| Public, 7 | 1 | 1 | 1 | 1 | 0 | 0 |
| Constructed, 3 | 9 | 9 | 9 | 9 | 9 | 8 |
| Constructed, 5 | 9 | 8 | 8 | 8 | 6 | 0 |
| Constructed, 7 | 8 | 8 | 8 | 8 | 7 | 0 |
| **Total** | **31** | **30** | **30** | **30** | **26** | **9** |

Of the nine cases adding evidence, **seven changed the first move**. In those seven, the referee proved the shorter search's choice let the opponent survive the tested horizon. All nine new predictions were three-action wins. The independent dataset does not yet demonstrate a benefit from each extra ply at long distances. In many positions Dupré recognized the win before his final completed iteration. In the public seven-action case the sixth iteration plus a terminal check was the first to show the win. No second defense met the resistance condition.

- **Quarterly mirror, dev.323.** At two plies Dupré planned a queen promotion on b1, followed by its capture. At three he chose Qe1, expected Qe8 and finished on f1. After the separate Qb7 defense he still finished on f1.
- **Arakne against Classic, skitter.0.** At two plies White chose Rd3. At three he used both steps of Skitter from f6 through f5 to g4. The forecast expected the pawn to advance and White to finish on h4. After the alternative Kg5 he followed and won on g5 instead. This is a distinct, mixed-king tactic.
- **Classic, queen.5.** Black used the king to take the e6 pawn. He anticipated Kg7 and a queen capture there. In the alternative trial White chose Kf8 and Black's queen finished on f8.
- **Cannon against Necromancer, dev.296.** The original forecast called for Re2, Kg1 and a queen move to e1. In fresh play the queen went to e3 instead. Dupré still won in seven decisions. The forecast and actual game can diverge after the first move. We report the predicted result, distance and distinct follow-ups separately.

The [recorded trials](../../tools/dupre_engine/transfer/trials.json) contain 93 initial decisions, 360 ordinary follow-up moves and 216 after different defenses. The worker committed 668 of 669 on time. Median wait was 24.5 ms on this predominantly tactical sample. The grader repeated 357 distinct searches, including 148 shorter comparisons. Godot replayed 623 distinct forecasts, 1,728 primary actions, 28 short certificates with 285 replies, and 94 further strategy checks. Of 93 original attempts, 89 had a forced setup, correct prediction and successful ordinary play. Seventy-seven also succeeded against the alternative.

## 3d.3h.2e · Account for every miss

The [diagnostic review](../../tools/dupre_engine/transfer/resistance-results.json) required another 115 successful proofs.

- **Four setups lacked a second delaying defense.** All 66 other settled replies tested on dev.296 lost earlier. The same held for five in rook.28, five in charge.0 and three in raise.5. These are conditional on the policy used to settle that first opposing move. Give no adaptation credit.
- **One deadline substitute.** On dev.297 Dupré twice forecast the five-action win from Qe3. In the third rotation the CPU committed its reserve Ra7 at 7.087 seconds, without a forecast. A separate strategy proved that White could now survive through the original horizon. Keep the miss in the sample. The recorded timestamps cannot distinguish an OS stall from a late worker or delayed polling.
- **Quarterly Initiative, grant.0.** The pure rules generated 29 first actions and 35 combinations once the two grants were expanded. Only one forced victory by five. Black had to give rook movement to the knight on c3. The policy selected bishop movement on that target. All 34 other combinations let White survive, including moving the knight to d5 as Dupré chose. At seven plies the player still missed the win. This is an omitted choice. Address the choice and its delivery together.

## Reproduction

Use the [planning setup](planning-return.md#reproduce) to reconstruct the archived `finish` engine and the strategy finder. The two public discovery commands need the local, hash-locked [original review](first-preview-review.md) public export, supplied as `$PUBLIC`. Keep its intermediate positions local. The selected questions and verified evidence are already archived. Reproducing the timed player trial needs the matching signed lab package and fresh output folders. Run each timing stage without other heavy jobs.

```sh
python3 -B tools/find_dupre_plans.py --public "$PUBLIC" --godot "$GODOT" --finder "$work/finder" --out "$work/public"
python3 -B tools/extend_dupre_plans.py --public "$PUBLIC" --godot "$GODOT" --finder "$work/finder" --out "$work/larger"
python3 -B tools/compose_dupre_plans.py --godot "$GODOT" --finder "$work/finder" --out "$work/generated"
python3 -B tools/time_dupre_transfer.py --godot "$GODOT" --engine "$work/engine" --out "$work/play"
python3 -B tools/dupre_transfer_defense.py --godot "$GODOT" --engine "$work/engine" --out "$work/play" --finder "$work/finder"
python3 -B tools/check_dupre_transfer.py --godot "$GODOT" --engine "$work/engine" --out "$work/play" --grade "$work/score"
python3 -B tools/test_dupre_transfer.py
```

The [resistance diagnosis](../../tools/review_dupre_transfer.py) checks the original sealed replies. Fresh timing can change which cases need investigation. Recompute the primary scorecard for each new measurement and retain the historical one.

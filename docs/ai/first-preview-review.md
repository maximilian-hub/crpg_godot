# Dupré • First human games and the opening experiment

[Roadmap](../../AI_ROADMAP.md) · [Active work](current.md) · [Play the preview](desktop-preview.md) · 21 December 2026

**Adopt the promotion repair in the opt-in Mac preview. Park the opening preference.** The two problems looked similar during play. Most of the early rook moves came from large groups of equally scored moves. The late king walks in the second game included emergency moves after the search rejected a legal continuation.

## Evidence from seven games

The [review](../../tools/dupre_native/opening/review.json) covers only the seven original exports in `saved_matches/experimental_12_21/`, ordered by creation time. Six finished and one stopped at frame 4. The human played White throughout. Black won games 1, 6 and 7. Games 1, 2 and 5 included emergency moves. None were Classic mirrors. This is useful development evidence, with no estimate of Elo or win rate.

Godot replayed all 657 actions and choices, matching each subsequent settled position. The [review tool](../../tools/review_dupre_preview.py) feeds the engine public pre-move positions with Dupré's public random streams. It omits the actual move, future frames, private randomness, player notes and file identities. We saved independent choices for every Black turn before reading the 16 notes. This includes unflagged play. We then checked the recorded routes, promotion and work. The separate follow-up below uses the annotations to select questions.

| Original Black player | Turns | What the replay established |
|---|---:|---|
| Worker, five plies | 309 | Same primary command and work |
| Worker, one ply | 3 | Verified immediate victories |
| Worker, four plies | 1 | Cannon game, frame 86. The clock interrupted ply five. The same 5,090,181 commands reproduced the completed prefix and played move. |
| Emergency, zero plies | 14 | All were unsupported searches. None exhausted the clock. |

### A lost advantage

The [old engine](native-search.md) deliberately aborted an entire search if a visited descendant combined promotion with queued Raise Dead. An opposing pawn merely threatening such a capture could disable Dupré several moves in a row. The reserve command favors a visible immediate win, then a legal move without defensive search. This explains three emergencies in game 1, ten in game 2 and one in game 5. It leaves open whether ordinary endgame judgment also contributed to the losses.

In game 2, frames 78 and 80, the reserve walked the king from d8 to c8 to b8. At frame 80 the repaired player independently chose **Rc7×g7**, removing the passed pawn. Reopening all 82 first moves placed three at +290 on Black's scale, including that capture, a summon on g5 and Rh8–e8. Rh8–g8 scored +280 and the played Kc8–b8 scored +170. A pawn is worth 10 on this scale. These are five-ply scores with policy assumptions for reactions. They establish neither a forced win nor the outcome of replaying the game from frame 78.

### What changed in the preview

The [native repair](../../tools/dupre_native/opening/promotion.patch) carries both eligible callers and the death square through promotion. The replacement piece appears first. Preserve the original event order, give the defender selection priority, then recompute targets after the first answer. A caller can lose its last legal square. Existing unsupported mechanics still invalidate the search.

- The [rules and worker checks](../../tools/dupre_native/opening/worker.json) cover 26 authored captures in both directions against knights, bishops, rooks and queens. All four promotions and all available reactions matched Godot over 1,258 transitions, 8,702 events and 290 rejected choices. Six live-model captures also executed the promotion and correct sequence of owners.
- The repair completed five plies on **14/14** formerly rejected roots in the headless worker. Two runs reproduced the same decisions. The slowest took 0.861 seconds in the first and 1.021 seconds in the second. Twelve resulting commands changed. The other two now have supporting search. The 313 previously supported roots retained identical deterministic results at the same work limits, including scores, iterations, routes and bounds. The full replay uses a 10 million command ceiling and no wall clock. Only the recovered positions received the separate seven-second execution test.
- Both 16-action mirrors and all four runs of the worker comparison matched the original decisions. The 30 lifecycle tests passed twice. Address/undefined behavior and thread sanitizer stress runs each passed 100 replacements. The newly signed Intel Mac preview passed 15 **headless** sandbox observations and 12 reset checks. The earlier [rendered measurements](desktop-preview.md#desktop-checks--21-december-2026) belong to the earlier build. The normal game, time limit and opening policy are unchanged.

## Why the same opening keeps appearing

The preview has no book. With the same public position and completed depth it uses deterministic move ordering. In all seven games Black opened ...Nc6. Black then played ...Rb8 four times. Those four rook moves tied for first with **19, 18, 12 and 14 total leaders**. The Cannon exception ...e6 was the sole best move. We verified exact scores for every legal first move through frame 16 in each game, 50 decisions and 49 distinct public roots. Of those 49, 35 had multiple leaders. An alpha-beta upper bound alone cannot establish a tie.

The first game's **...Nxc2** at frame 12 was the sole leader. The forecast included Qxc2 and a counterattack. The actual follow-up placed a reaction pawn on d3, attacking the queen, and another pawn on b4, attacking the c3 knight. The initial forecast had a different active summon. Keep this as a positive tactical example. A material-only test rejecting the initial offer would penalize the sequence the player enjoyed.

Additional checks after reading the notes found 9 leaders out of 18 for game 1 frame 20 and 2 of 17 for the corner summon at frame 22. The rook shuffle in game 2 frame 58 had 26 of 33. In game 4, ...d6 at frame 10 had five leaders and ...Nxd4 at frame 24 had 16 of 24. The latter forecast already included Qxd4. These are useful questions about the position after the exchange. A missed recapture has yet to be demonstrated.

## One controlled opening test

The [protocol](../../tools/dupre_native/opening/protocol.json) gave a single preference to developing a previously unmoved bishop or knight off its home rank among exact, quiet leaders. Preserve other order, avoid replacing captures, castling, promotions or abilities and leave all search scores untouched. We ran the [comparison](../../tools/probe_dupre_opening.py) on frozen positions. Full-window analysis is an offline diagnostic. Every changed choice is a separate counterfactual on the original board.

| [Opening panel](../../tools/dupre_native/opening/opening.json) | Original | With preference |
|---|---:|---:|
| 63 children, three plies vs five | 52 best, 190 total shortfall | Identical, zero changes |
| Same 63, four plies vs five | 50 best, 200 total shortfall | Identical, zero changes |
| Italian parent, against five fresh opposing plies | Ng5, 10 below best | Bg5, tied best |
| Gambit parent, same comparison | b5, tied best | Unchanged |

The children include 34 Black turns and 29 White turns. No primary improvement means the trial fails its advancement criterion. On the Classic mirror seven White decisions changed. All four Black rook shuffles remained. Both knights and one bishop were already out, and the remaining bishop had no route. Quarterly changed three White choices. On the human openings, the rule changed five rook moves, including all four early ...Rb8 choices. It often just picked the first knight move in order. Those changes have no independent strength score. The deeper comparator also shares the evaluator's blind spots.

**Next experiment** · Evaluate the change in available destinations for knights and bishops after a quiet move. A pawn move that frees a bishop can score even when the bishop cannot move yet. Freeze fresh early positions for both colors before comparing, preserve this opening panel, and require measurable improvement before any timing or rollout claim. Keep endgame conversion, Arakne exchanges, summon placement and later opening variety on the backlog. Use clean positions from the repaired player when testing conversion.

## Reproducing the checks

Start with the coverage and Quarterly builds in the [worker instructions](native-worker.md#reproduce). Preserve their directories. The first command below stages the repair separately. Append `--install` to it to update the ignored local preview after successful verification. The second command rebuilds the archived exchange inputs. The third verifies both mirrors and the exact opening trials. The last command needs only the archived evidence and source files.

```sh
python3 -B tools/run_dupre_native_promotion.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --out "$work/repaired"
python3 -B tools/run_dupre_native_exchange.py --godot "$GODOT" --coverage "$work/coverage" --out "$work/exchange"
python3 -B tools/probe_dupre_opening.py --verified "$work/check" --exchange "$work/exchange" --worker "$work/repaired"
python3 -B tools/test_dupre_opening.py
```

The private reproduction is optional. It requires the exact seven exports identified by hash and a fresh scratch directory. The script rejects other collections. Keep its intermediate positions local.

```sh
python3 -B tools/review_dupre_preview.py --godot "$GODOT" --verified "$work/check" --worker "$work/repaired" --records saved_matches/experimental_12_21 --out "$work/review"
```

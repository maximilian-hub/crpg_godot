# Dupré • Learning to choose between equal moves

[Roadmap](../../AI_ROADMAP.md) · [Solved endings](classic-endings.md) · [Active work](current.md)

## 3d.3m.2 · Use proof as a teacher

When White plays Kc6, an undefended bishop comes under attack. Ke5 takes the king away from that target. The [seven-ply search](classic-endings.md#3d3m1c--check-other-files) saw no difference in value and a preference for the center lost the win. Does the same problem show up in unfamiliar positions?

A small [learning experiment](../../tools/dupre_engine/lessons/plan.json) uses the two completed studies as development material. For each position, compare the quiet moves with each other. A proven win outranks a draw. A proven hold outranks a loss. A move with an uncertain outcome earns a comparison only when even its worst outcome beats the other move's best. Give every position the same total influence, however many comparisons it supplies.

Fit a handful of integer weights for properties such as whether the moving king gets closer to a loose piece or blocks the path to promotion. Use the resulting priority to order quiet moves at seven plies. A higher priority wins a tie only if no later move scores better. Every legal move gets its usual search. The model cannot assert a victory, change a tactical score, tell a king that a square is safe or shorten the search by removing an option.

This also tests a route to learning without millions of self-play games. It uses no personal annotations. Four-piece play is a small, measurable starting point. Any extension to larger armies and special abilities must earn its own evidence.

## What would convince us?

Use the same search at the same depth. Check each legal alternative against the game and count proven outcomes kept, spoiled and left uncertain. Compare the unchanged player and both previous alternatives. Before examining the new outcomes, fix the player, the tests and the selection rules. Use both pieces and pawn arrangements absent from training, plus different starts from earlier families. Keep this evidence distinct from performance on the 614 positions already used for development.

## 3d.3m.2a · Which comparisons can a small model learn?

[Fit](../../tools/dupre_engine/lessons/fit.json) · The development boards produced 6,391 quiet positions after a move. Only 583 of the 614 roots supplied a strict comparison. Together they supplied 11,471. Post-move geometry supplies all 26 features. Check a file reflection for every one. Black uses reversed ranks. Optimized and sanitized extraction agreed.

| Family omitted while fitting | Test roots | Comparisons | Average within a root |
|---|---:|---:|---:|
| Bishop against pawn | 136 | 1,739 | 99.66% |
| Knight against pawn | 147 | 1,545 | 99.56% |
| Pawn against pawn | 154 | 1,497 | 54.64% |
| Rook against bishop | 146 | 6,690 | 87.80% |
| No omission, measured on training | 583 | 11,471 | 96.61% |

A correctly ranked pair earns one, a tie half, an inversion zero. Average each position before averaging across positions. The quantized model favors keeping the king out of immediate danger and avoiding exposed pieces. This explains a limitation of using all quiet pairs. Much of the test can reward detecting obvious losses that even the first few plies would already reject. Leaving out pawn races made the relationships much harder to learn. The real decision test will only reward an actual improvement in what the seven-ply player does.

The [independent test plan](../../tools/dupre_engine/lessons/confirmation.json) separates rook against knight and opposing pawns on distinct files from unseen positions in more familiar families. Keep the fitted weights fixed throughout.

## 3d.3m.2b · Does training success help the player?

[Development results](../../tools/dupre_engine/lessons/practice.json) · Each row reuses the 614 positions for study. The player could acquire the same score by playing a move with a different true outcome.

| Seven-ply player | Preserved | Confirmed mistakes | Uncertain | Transitions |
|---|---:|---:|---:|---:|
| Ordinary, root lookup only | 567 | 26 | 21 | 19,367,428 |
| Also probe after a trade | 557 | 33 | 24 | 15,459,774 |
| Trade plus central king | 579 | 9 | 26 | 18,155,790 |
| Trade plus learned order | 581 | 10 | 23 | 15,952,862 |

The learner recovered 18 misses from the ordinary player and gave away two earlier wins. It also turned eight successes into uncertainties. It spoiled three positions the central-king preference kept. In the original rook example it selected Rb1, which holds. The simpler preference chose Ke5, also a hold. Both missed a win with Kc6. The learned player had found a winning move in all six earlier iterations. This is a reason to test the effect of overriding a consistent earlier answer.

The order changed on 610 positions at seven plies. The first six iterations and the final score matched the player with trade lookup. Godot replayed 2,891 variations and 9,721 commands. All 240 interruption checks passed. One of the 587 controls used two fewer nodes after a legal reorder. Both versions played Kh8–g7 with the same forecast and score. Check the score, move, line and order explicitly for eligible cases and require identical output elsewhere.

**Keep the model offline.** The extra mistakes block adoption. Complete the predeclared generalization test without changing the player or weights.

## 3d.3m.2c · Did it transfer?

[Predeclared test](../../tools/dupre_engine/lessons/confirmation.json) · [Input check](../../tools/dupre_engine/lessons/challenge-inputs.json) · [Decisions and outcomes](../../tools/dupre_engine/lessons/challenge-checked.json)

Godot checked 15,284 options including 404 promotions across 1,536 candidates. The rules excluded 330 immediate victories, 288 cases with no proven mistake and 411 above quota. The b/d and c/g file pairs came up short by one and four. We kept the 507 eligible positions without topping up the missing groups. None were used to fit the weights.

| Seven-ply player | Preserved | Mistakes | Uncertain | Work | Mistakes on 315 from new families | Mistakes on 192 from familiar families |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary, root lookup only | 440 | 40 | 27 | 13,199,314 | 7 | 33 |
| Also probe after a trade | 425 | 45 | 37 | 10,859,422 | 6 | 39 |
| Trade plus central king | 459 | 19 | 29 | 12,393,019 | 3 | 16 |
| Trade plus learned order | 466 | 13 | 28 | 11,140,572 | 2 | 11 |

**A real improvement in this sample with four serious exceptions.** Relative to ordinary search, the learner repaired 31 mistakes and introduced four new ones. Eleven previously kept results became uncertain. No confirmed new mistake occurred on the unfamiliar families. Those were easier for the original search as well. The learned player was still wrong twice against a knight. Godot replayed 2,204 forecast lines and 7,072 commands for the learned order. The order changed on 501 positions. All first six iterations and final values matched the search with trade lookup.

| New mistake | Ordinary | Learned | What slipped |
|---|---|---|---|
| Rook against bishop, 3623170 | c1–b1 | c6–d5 | Win to hold |
| Two a-pawns, 194992 | a2–a3 | d2–c3 | Win to hold |
| Two a-pawns, 67389 | g5–f5 | g5–f4 | Win to loss |
| Two a-pawns, 44377 | e3–d3 | e3–e4 | Hold to loss |

The earlier iterations still had a winning answer at depths two through six in all three spoiled wins. In the spoiled hold they missed the defense every time. Blindly trusting shallow agreement can also be wrong. The recorded status is the theoretical outcome of an action, not a label visible to the player. Keep this preference offline under the original regression rule.

## 3d.3m.3 · What would an exact answer cost?

A win, hold or loss label alone can leave a player wandering among won boards forever. Test whether the verified Classic solutions can support distances and guarantee progress after a trade or promotion. Measure storage as well as compute time. Check the domain, all boundary moves, unresolved positions, symmetry and independent game replays. Start with the two rook families and work through dependencies before trusting pawn races. Keep these results outside the Advanced trial. Exact endgame answers can supply training feedback even if the full solution is too large for a desktop or mobile package.

The [scope and order](../../tools/dupre_engine/four/plan.json) and [review plan](../../tools/dupre_engine/four/checks.json) apply only to one extra regular piece per side. The count of 2,445,656 in [Classic endings](classic-endings.md) applies to the separate two- and three-piece solution.

### 3d.3m.3a · How long can a forced win take?

[First two families](../../tools/dupre_engine/four/rooks.json), with both kings moved and one regular piece per side. Signed distances count primary moves to a win under fastest conversion and longest defense. The [solver](../../tools/dupre_engine/four/retrograde.cpp) checked every position again in both orientations. All 9,530,640 valid positions agreed with both earlier outcome bounds, including the independent rook versus knight comparison.

| Pieces alongside the kings | Positions | Legal transitions | Longest win for the mover | Longest forced loss for the mover |
|---|---:|---:|---:|---:|
| Rook and bishop | 4,765,320 | 80,272,740 | 71 | 70 |
| Rook and knight | 4,765,320 | 73,010,228 | 81 | 82 |

The two raw arrays use 10 MiB together. Compressing each separately with zlib takes 1,762,755 bytes in total. That measures distribution size. An implementation that needs fast random access must also account for memory, decompression and mapping the position. Keep this offline until we know how much it improves actual game decisions.

### 3d.3m.3b · One extra piece per side

[All 15 material pairs](../../tools/dupre_engine/four/distances.json) completed the forward verification. This covers Classic, moved kings, moved pawns where present, no castling or en passant rights, no pending choice or additional effects. A hold means the defending side can avoid defeat indefinitely. The game can keep playing. Symmetry reduces the number of positions to store. These are counts of indexed states, so they do not give the probability of a win in actual play.

| Scope | Indexed states | Maximum distance to a forced finish |
|---|---:|---:|
| Ten pairs without pawns | 47,653,200 | 82 |
| Queen against pawn | 11,436,768 | 58 |
| Rook against pawn | 11,436,768 | 81 |
| Bishop against pawn | 11,436,768 | 57 |
| Knight against pawn | 11,436,768 | 59 |
| Pawn against pawn | 8,532,192 | 69 |
| Total | 101,932,464 | 82 |

The solver checked 1,520,985,034 transitions, including 20,451,104 promotion choices. Of the indexed states, 46,745,623 win for the mover, 14,590,061 lose and 40,596,780 hold. The raw tables total 107 MiB. Compressing each separately takes 21,953,046 bytes. The longest forced finish still occurs with rook against knight. A rook against a pawn can also take 81 moves. This is a useful example of why a distant goal and a guaranteed way to make progress are different questions.

Regenerate with `tools/dupre_classic_four.py` and validate the regenerated files with `tools/check_dupre_four_distances.py`. Retain the [earlier three-piece solution](classic-endings.md), previous graphs and implementation in the recorded build. No generated four-piece table is required to run Advanced.

### 3d.3m.3c · What do the exact answers change?

Godot [checked the moves and resulting positions](../../tools/dupre_engine/four/review.json) on 384 new positions with 5,693 legal options and the 1,121 earlier positions with 12,015 options. The exact results fall within all earlier bounds. Some bounds previously allowed two outcomes. This closes those gaps on the **same** decisions.

| Earlier player on the 507 confirmation boards | Preserved outcome | Mistakes | Best distance or kept a hold | Lost a win | Lost a hold |
|---|---:|---:|---:|---:|---:|
| Ordinary, root lookup only | 465 | 42 | 438 | 18 | 24 |
| Also probe after a trade | 459 | 48 | 440 | 18 | 30 |
| Trade plus central king | 487 | 20 | 471 | 12 | 8 |
| Trade plus learned order | 491 | 16 | 470 | 11 | 5 |

On this panel the learned order repaired 33 mistakes but introduced seven. One of its 16 misses turned a win into a loss. A simple central king beat it by one on distance. The data supports testing tiny models of individual choices and comparing them to simple rules. Keep both experimental orders offline.

For a separate distance check, the game played the longest win and longest losing defense for the mover in each material group. All 30 sequences reached the predicted result on the predicted move. They took 1,485 primary actions and included eight promotions. At each step the check generated all options, 25,082 in total. The table supplied the distances and the game supplied the transitions. This checks legal replay, promotions, captures, symmetry and the finish. It does not independently solve the graph a second time.

Keep the 15 tables offline. Before using them in a player, measure encounters in ordinary play, the cost of loading a single material pair, memory while a game is running and the ability to decline an unsupported request. The playable preview only needs the two- and three-piece solution.

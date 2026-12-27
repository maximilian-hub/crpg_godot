# Playing Dupré Advanced

On the Intel development Mac, double-click [Play Dupre Advanced.command](../../Play%20Dupre%20Advanced.command) in the project folder. Check that the panel says **DUPRÉ LAB · ADVANCED**. Press **P** to play White against Dupré as Black in a Classic mirror. He starts on Auto at **Maximum**, with the book on.

## Set up a match

- **Play Black** by switching both **AI Sides** buttons. Under **Army Brains**, give White **Dupré · Maximum** or **Dupré · Balanced**. The plain **Dupre** entry runs the regular game opponent.
- **Change kings** in Edit. Choose the two armies, press **R** to reset, then **P** to play. Mix Classic, Cannon, Necromancer, Arakne, Quarterly Initiative, Slime, Wraith and Minotaur. If the panel says **Unsupported king**, that pairing will use regular Dupré.
- **Vary the opening** by leaving the die beside **AI Seed** on for new games. Enter a seed to repeat the family draw. The moves you make and the amount of work completed can still change the line. Select **Maximum · no book** or **Balanced · no book** for unaided play.
- **Stop a search** by choosing **Off**. If the game is waiting for you to choose a placement, grant or promotion, complete that choice to continue.

## Try the seven-action puzzle

The [Classic 60424 game](../../tests/fixtures/dupre_advanced/Classic-60424.crpggame) opens one decision before Dupré starts a forced win. It contains the whole game with comments on the last eight positions. Try this in a fresh sandbox or save your current game first.

1. Open **Record / Replay → Open Game** and select `tests/fixtures/dupre_advanced/Classic-60424.crpggame`.
2. White to move. Choose **Fork Here**, close the panel and press **P** to try your own solution against Advanced. The original game stays in the file.
3. Open the file again. Use **Next Turn** for the annotated solution, **Play** for the finish or **Watch from Start** for the full game.

Advanced played White against Openings. The fork uses your current controllers and starts with fresh memory. Keep puzzle attempts separate from any strength test.

## Try the eleven-action puzzle

Open [Classic-60424-Attack.crpggame](../../tests/fixtures/dupre_advanced/Classic-60424-Attack.crpggame) with **Record / Replay → Open Game**. White has a forced win within eleven actions. Choose **Fork Here**, close the panel and press **P** to play White. **Next Turn** walks through one solution.

This position came from a different game with the same seed. The original game ended at the move cap. The illustrated line comes from a separate experimental search. For a defensive challenge, step forward once before forking, then switch the AI sides to play Black. The installed player will think for himself and can deviate from the solution.

## Try the Necromancer study

Open [Necromancer-113.crpggame](../../tests/fixtures/dupre_advanced/Necromancer-113.crpggame). White can win in three actions. Both kings can raise a pawn after a capture. Who places first matters.

Choose **Fork Here**, close the panel and press **P** to play White. Wait for Black to finish choosing before placing your pawn. For the annotated solution, open the study again and use **Next Turn**. The line comes from a separate analysis of a missed opportunity. The installed player can choose a different response.

## The tempting rook

Open [Necromancer-49.crpggame](../../tests/fixtures/dupre_advanced/Necromancer-49.crpggame). This second Necromancer position comes from a game Advanced **won**. Can you win in three actions as White even if Black finds the best defense? Use **Fork Here** before reading the next note. Fork after White’s first move to try Black’s four king moves.

## Two pawns with extra moves

Open [Quarterly-68.crpggame](../../tests/fixtures/dupre_advanced/Quarterly-68.crpggame). This is the actual finish of a game Advanced lost. Play Black and look for a forced win in seven actions, or play White from the second frame and try to break the attack. There’s a second puzzle on **turn 44**. Choose the grant that guarantees victory on Black’s next move.

## Can you afford to take the queen?

Open [Quarterly-65.crpggame](../../tests/fixtures/dupre_advanced/Quarterly-65.crpggame). This is an alternative to the losing move from the game above. As White, try to stay alive for ten actions with just one hit point. Can you do it without moving the king first?

For the shorter puzzle, use **Next Turn** six times until Black promotes on b1, or choose the note **A new queen**. Choose **Fork Here**, close the panel and press **P**. It’s turn 44. Check the black pawn on f2 before deciding what to capture. The recorded line shows one possible defense. You can keep playing from the final position.

## Try the Cannon pursuit

Open [Cannon-94.crpggame](../../tests/fixtures/dupre_advanced/Cannon-94.crpggame). Black has nine actions, counting both players, to catch White’s king. Watch the hit points.

To try the attack, choose **Fork Here**, close the panel, switch the AI sides so you play Black, and press **P**. To defend as White, start with the default sides and choose **Next Turn** once before forking. The original game took a different path. You can return to the file at any time for the illustrated solution.

To see **Dupré try a puzzle**, fork it and give the side to move to **Dupré · Maximum** or **Dupré · Balanced**. Leave the other side under your control. Close the panel and press **P**. He will think from that position. The notes stay in the original file, so you can open it again and compare. Some of these are positions he missed in play. The [test results](advanced.md#3d3n4h--resume-a-study-and-play) contain spoilers.

## Which pace?

Try **Maximum** for your first serious game. It aims to finish seven plies before deciding whether to search deeper. **Balanced** starts estimating the cost after five and can save time on crowded boards. Both use the same evaluation, cap ordinary search at nine plies and allow seven seconds per primary decision. Both can finish earlier. A hard deadline can interrupt an iteration at either pace. Choose by how long you want to wait. We haven’t established a strength gap between these settings in human games.

One ply counts a primary action. With alternating turns, nine plies are five decisions for Dupré and four for the other side. Some abilities let the same side act again. Choosing where to place a piece during a reaction is part of that action. Dupré searches the primary actor’s promotions and movement grants. For most reactions, including Split and Raise Dead, he predicts a placement using rules of thumb. You may find a better answer.

## Reading the panel

| Display | What happened |
|---|---|
| Maximum or Balanced and a depth | The depth counts completed search iterations. A proved finish can stop the search early. An unfinished deeper comparison can change the move when both candidates were fully scored at that level. |
| Book and a family name | Search checked and accepted an opening suggestion. Dupré can refuse a suggestion or leave its line. |
| Solved ending | The current Classic position is covered by the two- or three-piece solution. Dupré knows how to play that turn. Play out the finish. The panel keeps the outcome hidden. |
| Replies checked | Dupré verified a winning continuation against those replies. |
| Emergency move | The controller used its reserve move. Flag this turn for review, especially if the Mac was just asleep. |
| Regular Dupré | The regular opponent took the turn. |

## Leave notes while you play

When a move stands out, open **Record / Replay** and choose **Add Comment** on that turn. Describe what happened. **Keep & Continue** keeps the note with that position as you play. Add as many notes as you like on other turns. While viewing a replay the button says **Keep & Return**. Use **Save Report** once at the end, before resetting. It keeps the entire game and the comments together. **Save Game** leaves out the comments.

The most useful note says what you were hoping to do next and what surprised you about Dupré's response. A candidate move or a line you feared can help, even if you're unsure it works. Unflagged turns and losses are useful too. The recording identifies the build and which player actually moved. It also records any extra check for equally scored options and the move that was leading before that check.

## How to test strength

For the first comparison, play two **fresh Classic mirrors**. Start in Edit with **Maximum**, **Auto**, the book on and seven seconds. Pick any **AI Seed** from 0 to 2147483647, press Enter and check that the die is off. Press **P** and play White. At the end, use **Save Report** before switching back to Edit.

Press **R** for the second game. Keep the same seed. Enable White and disable Black under **AI Sides**. Set White to **Dupré · Maximum** under **Army Brains**, then press **P** and play Black. Save this report under a different name. If you need to stop early, keep the partial recording too.

Two games help us check how the opponent feels and identify positions for study. Measuring the chance of beating you takes a much larger sample. The older [Openings preview](openings.md) is still available for comparison.

[Explore the games](advanced-matches.html) · [What was measured](advanced.md) · [Roadmap](../../AI_ROADMAP.md) · [Installation and verification](../../tools/dupre_engine/README.md)

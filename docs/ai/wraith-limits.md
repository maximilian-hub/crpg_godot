# Dupré • What survives an interrupted Wraith search?

[Roadmap](../../AI_ROADMAP.md) · [Next trial](current.md#wraith) · [Full decisions](wraith-play.md) · [Deterministic results](../../tools/dupre_native/wraith/limits/checks.json) · [Tests](../../tools/test_dupre_wraith_limits.py) · 22 December 2026

**The standalone player kept its depth and score claims honest. Six positions still had short stretches where it would play a losing move.** All six have a one-HP king under pursuit. Keep them as emergency controls. The installed preview, worker and live opponents are unchanged.

## Which moves lose?

The [Godot grader](../../tools/dupre_native/wraith/limits/oracle.gd) examined 1,522 plans from the 124 positions in the [previous comparison](wraith-play.md). Each moving pawn's promotion choices count separately. Godot used legal moves and the actual owner of each reaction. A position passed if the mover could avoid defeat against every opposing choice through two primary actions. The two knight traps used four actions. An automatic pass can give the same player another primary. A draw counts as survival.

The grader made 121,302 resolutions. It found 64 losing plans on 12 boards. Each board also had a safe move. This is a short survival test, independent of Dupré's evaluation. A safe plan may still require a specific later choice. We checked the handoff of the primary and any declared promotion in the returned data. Actual CPU execution is the next trial.

The [runner](../../tools/run_dupre_wraith_limits.py) checked every work limit from zero through one resolution after the relevant completed iteration on those 12 boards, twice in opposite order. That includes the earlier [350 limits](wraith-play.md#when-the-search-stops-early) and brings the comparison to 1,242 distinct board and limit pairs. One unit pays for one primary or one answer, including earlier iterations and win checks.

| Position | Work limits that return a losing move | First safe decision after that interval |
|---|---:|---|
| Rook bait, either color | 0–10 | 11, unscored fallback |
| Knight bait, Black | 0–85 | 86, partial comparison |
| Knight bait, White | 0–156 | 157, partial comparison |
| Slime under pursuit, either color | 10–32 | 33, unscored fallback |
| Wraith 42 and its shifted timer, two Skitter and two ambush positions | None tested | Safe from zero |

The Slime case shows why checking just the fallback and the completed answer can miss a regression. With Black to play on e4, **Kd5** survives. The fallback finds it. After ten resolutions the first complete iteration prefers **f4–f2**. The pawn now attacks the white king, which earns a small evaluation bonus, but Black's king is still within reach of the Wraith on f4. After 33 resolutions Dupré has seen a winning reply and rejects the pawn move. At 34 he completes depth two. The other color behaves the same way.

## What a returned decision means

- **No time or work.** All 124 boards returned a legal, unscored fallback at depth zero. The moves were identical for zero work, an expired clock and both together. The fallback happened to pick all 34 immediate wins, with zero claims of verification. The four bait positions lost.
- **Incomplete search.** A scored result must match a full iteration of the unrestricted run. An interrupted comparison can switch moves only with two exact scores at the same new depth, a strictly better alternative and no refutation. It carries no score or extra depth. The 1,819 fixed requests reproduced in reverse order and under address and undefined-behavior sanitizers. They include intentionally losing limits. They overlap the separate safety sweep.
- **Winning moves.** A [diagnostic clock](../../tools/dupre_native/wraith/limits/tick.patch) advances one tick per read. It forced 5,111 interruptions on 46 positions, including all 34 direct wins. Expiry before replay retains the completed score. Expiry immediately after the replay yields `rejected`, meaning the verification failed to finish in budget. Only the following tick allows `won`. These ticks have no wall-time meaning.
- **Choices.** The first promotion decision commits after the primary and four answers. Earlier stops attach no speculative promotion. The [CPU default](../../tools/dupre_native/worker/cpu.gd) is queen for an unplanned promotion. The two Split tests spend ten policy answers on five primaries before finishing depth one. Assumptions count options considered, so an interruption can leave one considered but uncharged option. The policy work count includes only resolved answers. Both mixed mortar orders needed four answers for their first primary.
- **Unsupported play.** Both Minotaur boards refused even at entry exhaustion. In two new [forced-pass positions](../../tools/dupre_wraith_limits.py) only one command is legal on each side. After the two pawn moves Godot passes the stunned Wraith's turn and a mortar triggers Split. The native engine cannot settle a reaction at that point. At two work units it can still return its first completed iteration. On the third resolution it discovers the unsupported branch and discards the entire result. The worker's separate emergency path still needs testing.

## Did the dangerous intervals matter on a real clock?

We ran a [pilot](../../tools/dupre_native/wraith/limits/pilot.json), a [repeat during another build](../../tools/dupre_native/wraith/limits/deadlines.json) and a [clean rebuild](../../tools/dupre_native/wraith/limits/repeat.json) on the Intel Mac. Each pass ran forward and backward. The unchanged standalone driver started its steady clock before decoding each request. These short budgets deliberately force early returns. They exclude the game loop, worker queue and controller handoff. They do not measure human playing strength or seven-second performance.

| Budget | Decisions | Interrupted by deadline | Losing move chosen | Immediate wins chosen | Verified |
|---|---:|---:|---:|---:|---:|
| 1 ms | 744 | 409 | 0 | 204 | 203 |
| 5 ms | 744 | 200 | 0 | 204 | 204 |
| 25 ms | 744 | 82 | 0 | 204 | 204 |
| 100 ms | 744 | 49 | 0 | 204 | 204 |
| 1 ms on the six risky positions | 1,800 | 1,193 | 1 | 0 | 0 |

One White knight-trap search in the second pass returned a losing decision. Its 153 resolutions left it four short of the first safe comparison. A deterministic replay at that work limit returns the same losing capture. The observed miss occurred during another build. We cannot attribute it to a specific cause from these runs. Only one of the 816 immediate winning decisions lacked verification, and it still chose the winning move.

This is repeated testing of the same boards. The single miss in 4,776 trials is evidence that the failure is reachable. It cannot estimate the chance of a mistake in a campaign. The next worker trial must also test the [CPU's separate emergency selection](../../tools/dupre_native/worker/ticket.gd). That selection can bypass the native player entirely if setup consumes the budget.

## An earlier escape can cost another defense

The mirrored knight positions expose an ordering problem. When the capture on b3 turned out to lose, White still considered both straight pawn pushes before trying the king. Black considered a king move immediately after taking on b6. The board scan visits pieces in different orders.

The first [ordering experiment](../../tools/dupre_native/wraith/limits/escape.patch) only changes the order of root moves after a completed iteration. When a Wraith is next to the one-HP king it hunts and the previous choice used another piece, recheck that choice first. Then try the king's moves, leaving lethal contact moves at their earlier low priority. Keep the evaluator, legal moves, scoring windows, fallbacks and win filter unchanged.

This change looked promising on the originals. It recovered the knight defense sooner. It also reduced the unsafe Slime interval from 23 work limits to two on **each** side. For ten additional variations, we reflected the four traps and both Slime boards across the files, and swapped the knight for a bishop or rook in both colors.

**Reject the early version.** On the reflected Slime boards the first available fallback itself loses. Moving the previous pawn push to the front delays the refutation of the other pawn push. The engine keeps returning a losing move from 23 through 37 resolutions in both colors where the baseline already escapes. Across 2,493 comparisons it saved 110 previously lost cases but introduced 30 avoidable losses. These are work limits on related positions. The count cannot be read as a game record. The [original results](../../tools/dupre_native/wraith/limits/order.json) preserve both sides of that trade.

### Start only after two completed plies

**Carry the [narrower order](../../tools/dupre_native/wraith/limits/pair.patch) into a paired worker comparison.** The engine can switch to a better incomplete-iteration result only after finishing depth two. Before then, a refutation can send it back to the emergency ordering. Restricting the experiment to the stage where both alternatives can earn an exact score preserved the existing behavior through the second iteration, including the original Slime weakness.

| Defense | First safe work limit, control | First safe work limit, candidate |
|---|---:|---:|
| Knight bait, White | 157 | 139 |
| Reflected knight bait, White | 149 | 131 |
| Bishop bait, White | 176 | 160 |
| Rook bait, White | 236 | 220 |

The [comparison](../../tools/dupre_native/wraith/limits/pair.json) turned 68 losing decisions into saves across these four positions, including the 153-resolution interruption. None of 2,483 matched limits across the 22 at-risk positions turned a save into a loss. The two trial totals differ by ten because the earlier order took five extra resolutions to finish depth two on each original Slime board. Each comparison runs through one resolution beyond the slower completion.

All 134 boards kept their completed scores and chosen lines at each iteration. Only four search transcripts changed in the narrower trial. The runner checked all 120 full-window root values on those four and replayed their searches under sanitizers. All four gains were for White. The scan order already put the relevant king higher for Black. This uses examples related to the original miss. It does not establish a gain on unseen middlegames or a faster decision on a clock.

## Consecutive turns and search cost

In the two constructed Raise Dead positions a stunned Wraith king repeatedly passes. Godot replayed five primary actions by one side, with a forced pass after each of the first four. The engine correctly maximized for the same side each time. With no opposing move to narrow the upper bound, the search recorded **zero alpha-beta cutoffs** on both boards.

| Position | Three plies | Four plies | Five plies |
|---|---:|---:|---:|
| pass_raise.white | 15,426 | 360,389 | 8,449,245 |
| pass_raise.black | 16,109 | 384,059 | 9,367,716 |

Counts include earlier iterations. The suffix names the Wraith's color. The other side is playing. These are extreme controls. Keep them separate from representative middlegames. Before trying a different search, measure how often these sequences occur, count repeated states at equal remaining depth and test whether a sound bound on the earliest possible win removes branches. Never alternate the score sign simply to get more cutoffs.

## Reproduce

From the project root on the Intel Mac, use Godot 4.5.2, Apple Clang and cJSON as in the [previous trial](wraith-play.md). The fast checks validate the archived data and rebuild the source fingerprints. The longer commands use a fresh temporary directory and public boards. Keep their order. The last command reuses the independent grades from the first ordering comparison.

```sh
python3 -B tools/test_dupre_wraith_limits.py
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_limits.py --godot "$GODOT" --out "$work/limits"
python3 -B tools/probe_dupre_wraith_order.py --godot "$GODOT" --build "$work/limits"
python3 -B tools/probe_dupre_wraith_pair.py --build "$work/limits"
```

The runs compare deterministic records against the archives and write fresh clock observations to `deadlines.json` in the temporary build. The [candidate staging function](../../tools/probe_dupre_wraith_pair.py) applies the narrower patch directly to the [unchanged standalone build](../../tools/dupre_wraith_play.py). The two order patches are alternatives. The diagnostic clock belongs only in the test executable.

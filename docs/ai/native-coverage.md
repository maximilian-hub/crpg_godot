# Dupré • Coverage and the end of a forecast

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md) · [Checks](../../tools/dupre_native/coverage/checks.json) · [First batch](../../tools/dupre_native/coverage/timing.json) · [Repeat](../../tools/dupre_native/coverage/repeat.json)

**21 December 2026 · Offline development only.** The five-ply player can now handle 14 of the 27 packed positions. Thirteen already fit the earlier engine. Arakne adds the fourteenth. The original [eight middlegames](planning-supplement.md) now have three working cases. The other five count as misses. Keep the game on its existing player. No live search, rules, RNG or campaign settings changed.

## What fits within seven seconds

The earlier 12-board [depth study](native-depth.md) included only Italian from this middlegame panel. These are new runs at three, four and five primary decisions with the final win check enabled. At each depth we ran two deterministic 840-command trials, three clock trials and one uncapped trial per board. We repeated the batch. The clock includes CPU setup through returning a playable thought. Replay, forced follow-ups and grading are separate. Hardware was the same Intel Mac with Godot 4.5.2 in headless mode, with the book off.

| Position | At three | At four | At five | Five-ply resolutions | Median milliseconds per batch at five |
|---|---|---|---|---:|---:|
| Italian | Bg5 | Bg5 | Ng5 | 78,480 | 152 / 148 |
| Gambit | Qa5 | Bb4 | b5 | 110,571 | 295 / 184 |
| bones24 | Qa5 | b5 | Qa5 | 146,999 | 335 / 364 |
| mortar119 | summon d4 | summon d4 | summon d4 | 758,160 | 1,060 / 1,101 |
| cannon34 | d5–e4 | Qd6 | Qd6 | 194,367 | 323 / 396 |
| cannon158 | Ba6 | Ba6 | Ba6 | 192,801 | 254 / 233 |

- At each depth 78 of 84 timed decisions completed the requested iteration. The other six were the same verified one-move win on the original race. No clock fallback or overrun. The longest individual wait was 1.138 seconds. The three supported middlegames went 18/18 at five. The eight-board panel stands at **3/8**. It is too small to establish the 90% target.
- The 840-command cap stopped at two plies on all six rows above. It missed the unique four-action defense in cannon158. The clock with that cap removed recovered the defense at all three depths. All other first-move objectives held. No new tactical solves or regressions from three to five on this set.
- This measures coverage, speed and narrow safety checks. It gives no human win rate, mobile timing, 10× claim or demonstrated general improvement from five plies.

## The most useful finding

**A line can earn points for a move Dupré would abandon when his next turn arrives.** We replayed the original forecasts, tried every legal immediate answer at the end, then gave the mover a fresh search of the same depth from just before the last capture. [Fresh decisions](../../tools/dupre_native/coverage/frontier.json) used public boards without prior search results. Separate full-window searches scored every alternative. The scores use the pilot's units, with 10 for a pawn. They measure a limited continuation, never a game result.

| Original forecast | Immediate answer beyond the forecast | Score before → after that reply | Fresh decision | Fresh score of forecast → chosen |
|---|---|---:|---|---:|
| Gambit, 3 · Qa5 Bxf6 Qxc3 | bxc3 takes the queen | +10 → −90 | Nd7xf6 | −60 → +10 |
| Gambit, 5 · b5 Bxf6 Nxf6 Bd3 Qxd4 | exd4 takes the queen | +10 → −80 | Qa5 | −60 → +20 |
| Italian, 3 · Bg5 Bxf2 Kxf2 | Nxe4 | +20 → 0 | Kxf2 again | +20 → +20 |
| Italian, 5 · Ng5 Be6 Nxe6 fxe6 Bxe6 | Bxf2 | +20 → 0 | Bxe6 again | +30 → +30 |

The first two show why extra speed alone can disappoint. The final win check catches a lethal king attack. It gives no warning when a surviving king can watch a queen disappear. The move that began the plan may still be good. These probes establish an available punishment and a changed continuation. Only a separate test of all first moves can address the original choice.

**Italian.** We reopened all 34 first moves with full windows and independently searched every settled child from the defender's side. The four-ply replies reproduced the five-ply root scores exactly. Giving the defender one more ply separated Ng5 and Bg5, previously tied at +20. The line Ng5 Bg4 Nf3 Bxf3 gxf3 Bxf2 scored −20. Bg5, h3 and Kf1 shared the highest score of −10. This one-pawn difference is a question for a better evaluator. The last capture in these longer forecasts could also be temporary.

**Gambit.** The same check covered all 29 first moves. At five, b5 tied with Nb6, h6 and Ng4. At one additional reply, b5 remained among 15 tied leaders. The original three-ply Qa5 and four-ply Bb4 fell behind. We checked all 126 continuation lines in Godot plus the four published forecasts. These are separate searches after each root, using the same evaluator. They do not count as timed six-ply completions.

## What the tactical checks establish

[Godot's independent proof](../../tools/dupre_native/depth/proof.gd) tests every first action and promotion option. It follows the actor who really moves and the owner of each choice. On a two-action survival test, **all** moves passed on Italian, Gambit, bones24, cannon34 and the corrected promotion board. This test cannot distinguish plans there. On mortar119, 79 of 83 passed, including the chosen Bone Pawn on d4. No shot is airborne at this root. Its name describes the source sequence. The forecast earns no delayed-impact credit.

The mirrored knight and queen promotions force the retained-turn kill in two actions. The queen boards also allow a rook. Both escape boards avoid an immediate loss. The original race takes the win in one. Only Ba6 survives four actions on cannon158. The [earlier proof](native-depth.md) still finds a forced loss within six. Each of the 14 boards met its limited objective at every clock depth in both batches.

**M4 remains open.** We applied the [v2 challenges](../../tools/dupre_m4_protocol.json) to the available motifs after saving each batch. We challenged each distinct unanimous forecast once per depth per batch. A new search answered Qb8 with Bc8 and f3–f2 with promotion to queen. Neither reply was the predicted opposition. Both defenses were already available at three plies. No four- or five-ply novelty credit. On cannon34 the player forecast no friendly mortar shot at any tested depth. The original race is a safety control. Three other boards remain unsupported, so this is a partial diagnostic using the new player.

## What changed for Arakne

The [experiment](../../tools/dupre_native/coverage/arakne.patch) applies to a temporary copy of the five-ply player. We chose Arakne over Leviathan because each unlocks one middlegame, while Arakne lets us exercise path identity and nonlethal damage without redesigning occupancy.

- A Skitter carries an intermediate landing through generation, matching, search and replay. It can return to the origin or reach a square that also permits castling. Both landings produce events. Only the whole action counts as a ply. It cannot capture on the second step.
- Spike Burst deals one damage without moving. Killing a piece can change the caster's slot and prompt an enemy Necromancer. Reacquire the caster before scheduling cooldown. Preserve the ability's reaction context, including the absence of a primary move. The danger check nominates a possible win at two HP and verifies the actual result before awarding one. Raise Dead scoring also considers a ready nearby Arakne.
- In bones24 the Necromancer acts first. **None of the 758 actions at the 27 original roots had a multi-step path.** Examining just imports would have missed the problem. Expanding all 33 first actions produced 1,712 legal replies, including 419 Skitters, 98 returns to origin and four Spike Bursts.

We compared every public route with the live model after perturbing private seeds. The compiled player sees a public snapshot and limits only. On the 14 supported roots, 12 authored boards and 33 actual children, Godot and C++ matched on 2,451 primary commands, 163 additional choices and 16,290 ordered events, including resulting state and legal lists. The controls included both colors, changed cooldowns and zero ordinary attack power to isolate the ability. All 180 malformed paths were rejected. Judgment comparisons covered 90 states, including all 31 pending prompts.

At a limit of 840 commands all 26 admitted searches matched the Godot oracle. Gambit and bones24 also matched through five complete iterations, including every root bound. Release and sanitizer builds agreed on the batch and preserved the prior search suite. All 78 uncapped CPU decisions across depths three through five, plus 12 retained follow-ups, executed correctly. The experiment rejects unsupported searches, including an unsupported visited child. This is evidence for the tested positions. Untested branches and other pairings remain outside any shipping claim.

## Remaining coverage

The [inventory](../../tools/dupre_native/coverage/checks.json) records actor, pieces, grants, statuses, entities, tiles, legal and ability counts, event kinds, prompt owners and changed streams. The first import error is only one obstacle per board. The following work also includes rules that can arise later.

| Missing family | Boards that need it | Main rule work |
|---|---|---|
| Quarterly Initiative | grant27, debate33, charge48, fork14, grant_white, grant_black, quarterly100, wraith42 | Grant costs, movement choices owned by the caller, ordinary and granted paths, ability targets and combinations. Protect the existing delayed mortar on quarterly100. |
| Slime | grant27, slime27 | Engulfed piece identity, timer, Spit Out, forced release and split choices, Slime Pawns and promotions. |
| Wraith | wraith43, fork14, wraith42 | Summon and target tracking, timed movement, marks, bonus turns, damage and contact at intermediate landings. The roots carry seven, zero and two marks respectively. |
| Rhetorician | debate33, queen20 | Direct attack prevention, compelled movement, opponent promotion choices and deferred cooldowns. Track Lunacy and Socratic turns. White already has three Lunacy on debate33. |
| Leviathan | giant22 | Four occupied squares per king, non-anchor attacks, multiple contacts, blocked advances and Tidal Wave. Seven wave targets and one step are already legal here. |
| Minotaur | charge48, win44 | Charge, self-stun and retaliating rage. A mortar is also pending on win44. |

The public snapshot carries archer_volley, lunacy and wraith_curse_mark streams. No stream advanced during any of the 758 immediate commands. Lunacy can draw later. The presence of a stored stream alone does not establish sampling. No new chance policy was tested. Archive notes and sealed recordings were excluded.

**After the horizon experiment**, Quarterly is the best coverage investment. In isolation it would enable three more packed boards, including the delayed-impact M4 test, and leave multiple pairings one family away. Slime would then unlock two more middlegames. Require the same rules, judgment and decision evidence before counting either.

## Reproduce

Run from the project root with Godot 4.5.2, a C++17 compiler, patch, pkg-config and libcjson. The temporary extension uses the existing macOS pilot builder. Add `--refresh` to the first command to repeat the two slow, complete Godot comparisons. The default checks their recorded digests and regenerates the bounded references. Use separate output directories and run timings serially.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_native_coverage.py --godot "$GODOT" --out "$work/check"
python3 -B tools/time_dupre_native_coverage.py --godot "$GODOT" --verified "$work/check" --out "$work/first"
python3 -B tools/time_dupre_native_coverage.py --godot "$GODOT" --verified "$work/check" --out "$work/repeat"
python3 -B tools/probe_dupre_native_frontier.py --godot "$GODOT" --verified "$work/check" --out "$work/frontier"
python3 -B tools/test_dupre_native_coverage.py
```

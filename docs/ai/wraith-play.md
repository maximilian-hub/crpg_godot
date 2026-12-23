# Dupré • Can he see the Wraith coming?

[Roadmap](../../AI_ROADMAP.md) · [Interrupted decisions](wraith-limits.md) · [Win filter](wraith-frontier.md) · [Evidence](../../tools/dupre_native/wraith/play/checks.json) · [Tests](../../tools/test_dupre_wraith_play.py) · 22 December 2026

**At three plies Dupré passed up a free knight to save his king.** The older filter needed four plies to see why. This worked in both colors. Dupré also chose a verified win on all 34 starting positions with an immediately winning command. All four search variants found those 34 wins. The clearest benefit of the new filter came on defense.

Only the [standalone test driver](../../tools/dupre_native/wraith/play/play.patch) can opt into this search. The signed six-king preview, regular Dupré and the live game are unchanged. All depths below are untimed. One ply counts one primary action. Choice answers and automatic passes can affect the outcome without using another ply.

## The fourth action

In the [delayed test](../../tools/dupre_wraith_play.py), Black has a one-HP king on h8 and a pawn on a7. White has left a knight on b6. A White Wraith sits on h7 and will move after White's second action.

- **1…axb6** wins the knight. Black then has only one king move before impact. Every reachable square is still in range.
- **1…Kg8 or 1…Kg7** gives the king time to reach the f-file. Landing on h7 instead loses instantly on contact.
- On the mirrored board White has the same choice between taking on b3 and escaping from h1.

At depth three the new filter asks whether the next player can win immediately. A real resolved victory on action four refutes every pawn move. The extra action earns no additional completed depth. With the older filter or with the check disabled, Dupré takes the knight until depth four. The ordinary evaluator and the time budget did not change.

| Independent Godot test | Legal first moves per color | Safe first moves per color | First safe depth with old filter | With new filter |
|---|---:|---:|---:|---:|
| Rook bait, impact on action two | 3 | 1 | 2 | 2 |
| Knight bait, impact on action four | 6 | 2 | 4 | 3 |

The [Godot checker](../../tools/dupre_native/wraith/play/oracle.gd) played every line through the stated action or an earlier terminal result. It used no pruning, win filter or move ordering. Its 6,412 resolutions agreed with the full-window scores for all 18 first actions at the corresponding depths. At three plies the extra check already identified every losing first move in the knight positions, including distance to defeat. This establishes survival through the tested action. It leaves the long-term outcome open.

## Three original positions

| Board | Five-ply decision | Forecast after that decision | Score for mover | Resolutions |
|---|---|---|---:|---:|
| Wraith 43 | Qa7 takes f7 | f3–g2, c4–e6, g4–e6, f7–e6 | +200 | 280,614 |
| Fork 14 | Qd8 takes c7 | b2–b5, c6–d4, Quarterly targets c4 from e1, c7–c4 | +10 | 189,572 |
| Wraith 42 | Bishop on b4 hits the king on e1 | d7–a7, a8–a7, g4–e6, b4–e1 | −130 | 152,841 |

These scores come from the existing short evaluation of material, king HP and direct attacks. A pawn is worth 10 points. The forecast is one best line under that evaluation and the current assumptions about choices. The [three timer-shifted copies](wraith-reference.md) also finished five plies. Moving the activation forward changed Wraith 43's first action to c4–f7. Only the originals count toward coverage.

### Wraith 42

Black's bishop hits the Quarterly king and leaves the black queen exposed on e6. Godot checked **58 legal replies and 67 settled outcomes**, including every choice. None ended the game in White's favor. Two granted movements duplicated existing pawn routes, leaving 56 distinct commands. We retained both copies and checked their scores and promotion choices before using one representative for execution, as in the [Quarterly tests](native-quarterly.md).

The white g4 pawn has bishop movement and can take the queen immediately. How attractive is that capture to the same engine starting from White's position?

| White search depth | Preferred first command | Best score | Immediate queen capture |
|---|---|---:|---:|
| 1 | g4–e6 | 230 | 230 |
| 2 | g4–e6 | 180 | 180 |
| 3 | d7–a7 | 230 | 190 |
| 4 | d7–a7 | 130 | 110 |
| 5 | e1–f1 | 210 | 170 |

At four plies White independently reproduced the entire reply in Black's forecast. The pawn on d7 used rook movement to capture on a7 before White took the queen. With a fresh fifth ply White preferred **e1–f1, e4–g2, f1–g2, e6–g4, d7–d8=Q**. The goal for this test was immediate king safety. Neither forecast establishes the value of Black's trade. Keep it open for the [planning trial](slime-planning.md).

## Where the work went

The [runner](../../tools/run_dupre_wraith_play.py) staged four versions of the same resolver. Each received identical public positions. Counting resolutions includes primary commands, answer commands, earlier iterations and extra terminal checks. Move generation, sorting and evaluation also take time. A reduction in resolutions alone cannot establish a speedup.

| Configuration | Small positions | Original three | Shifted three | Extra checks on originals |
|---|---:|---:|---:|---:|
| Prior filter and order | 61,601 | 665,213 | 553,578 | 652 |
| New filter, prior order | 61,741 | 668,859 | 553,578 | 1,878 |
| Add summon priority | 61,801 | 623,032 | 512,665 | 1,430 |
| Add contact and impact priority | 61,523 | 623,027 | 512,665 | 1,430 |

On the originals the filter alone added 0.5% work. It changed 36 fourth-ply root values on Wraith 43 and one on Wraith 42. The best four-ply move changed on Wraith 43. All four versions agreed on the final five-ply move and score on all three boards. Ordering saved **6.9%** against the new filter alone, or **6.3%** for the combined change against the prior search. Almost all of the saving came from summon priority. The last adjustment earns its place through [first-choice safety](wraith-frontier.md), with only five fewer resolutions here.

The small panel contains 112 constructed Wraith positions from the previous trial, four new defense positions and two mortar controls. We ran the first 112 through depth three and the other six through depth five, stopping early for independently verified direct wins. The three original boards and three timer variants complete the 124-position comparison. The separate White reply makes 125 positions for line replay.

## What the checks cover

- Each version ran alpha-beta with ordinary root bounds and again with a full window for every first command. All **4,570 root entries per version** agreed exactly or had valid upper bounds. The chosen line matched at each depth. Changing order preserved every full-window root value. These two modes share the inner search. Only the four small defenses received independent exhaustive minimax checks.
- Godot replayed all **333 completed iterations** of the final order, including White's fresh reply. It reproduced the end scores across 685 primary actions, 46 forced passes and 30 consecutive actions by the same player. Both overlapping mortar orders retained their distinct five-ply values of 0 and −10.
- The moving pawn's promotion branches inside the search. In each one-move promotion test Dupré searched four answers in each of three iterations. Other prompts use the existing player policy. In each Split test Dupré followed two predicted enemy answers before the mortar finished the king. The engine withheld direct-win verification. Separately Godot confirmed every one of the 30 possible completed Split sequences per color and all four promotion answers per color ended in a win. This does not imply general adversarial search of reactions.
- The earlier guarded driver refused all 122 Wraith requests. The new one preserved the other 24 packed results at 840 units, including the five refusals and both Minotaur cases. The earlier mixed-reaction tests also matched. Address and undefined-behavior sanitizer runs matched the optimized results on all 124 positions, using three plies on the six dense boards.

## When the search stops early

A [follow-up probe](../../tools/probe_dupre_wraith_stops.py) repeated 350 work limits twice, from zero through one resolution after the iteration that found the defense. We graded each selected move against the independent survival results above.

| Position | First safe move returned at | Defending iteration complete at | Earlier decision label |
|---|---:|---:|---|
| Rook bait, either color | 11 | 31 | Unverified fallback |
| Knight bait, Black | 86 | 111 | Partial comparison |
| Knight bait, White | 157 | 169 | Partial comparison |

The limits count resolution calls. On the rook boards, two known losing moves left the only safe fallback. On the knight boards, the engine had finished scoring the previous selection and a better alternative at the same depth. It could switch immediately. All four choices stayed safe through the end of the sweep. They received no premature score or completed-depth credit.

**At zero work all four fallbacks took the bait.** The [results](../../tools/dupre_native/wraith/play/stops.json) show the limit of the earlier first-choice test. Avoiding a loss on the current command can still leave a forced loss on the next opposing action. Measure the frequency and cost of this problem under real deadlines before adding emergency work.

## Reproduce and continue

Run from the project root on the same Intel Mac with Godot 4.5.2, Apple Clang and cJSON. The fast tests check the archive and reconstruct the staged source fingerprints. The full run rebuilds the native drivers, regenerates the public inputs and replays the decisions. The final command sweeps interruption points on that build. No recordings, prospective games or deployed extension are needed.

```sh
python3 -B tools/test_dupre_wraith_play.py
GODOT="$PWD/../Godot 4.5.2.app/Contents/MacOS/Godot"
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_play.py --godot "$GODOT" --out "$work/play"
python3 -B tools/probe_dupre_wraith_stops.py --build "$work/play"
```

The [follow-up](wraith-limits.md) covers wins, choices, expired clocks and a separate ordering experiment. Preserve the current evaluation as a baseline for testing threats beyond the extra action. The seven-second trials, worker checks and any decision about the preview remain ahead.

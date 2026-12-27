# Dupré • How much of seven seconds is useful?

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#deeper-search) · [First decisions](../../tools/dupre_native/deeper/timed/trials.json) · [Resistance](../../tools/dupre_native/deeper/timed/resistance.json) · [Tests](../../tools/test_dupre_deeper_timed.py) · 22 December 2026

**3d.3f.2 · Complete offline**  
**Next · 3d.3f.3 · More completed comparisons per second**

## Decision

**Keep the five-ply desktop release while improving search efficiency.** Seven plies saved the king in all six attempts at the long queen trap. Those positions were small. On the six supported middlegames the seven-ply version used almost the full clock on every attempt and finished at six every time. It also needed an emergency move on Mortar 119. The six-ply version was much quicker and already found the same middlegame moves. More search has a demonstrable use. Spending the entire clock by default has a cost this test does not justify.

## First decisions

We rebuilt the [verified control](deeper.md) and changed the search ceiling in a separate worker. Six and seven used the same new binary. All arms used the same ordered ticket, seven-second budget, 50 ms handoff reserve, no book, no work cap and the existing response policy. Each fresh Godot 4.5.2 headless process on the Intel Mac ran one arm. Order rotated 5/6/7, 6/7/5 and 7/5/6, with the boards forward, reversed and interleaved respectively. The observer timed from Think through the real board's primary commit. Prompt resolution, presentation, later replies and grading have separate costs.

| Cap | Completed requested depth in time | Median | p95 | p99 | Wait for 22 starts in each batch |
|---|---:|---:|---:|---:|---|
| 5 | 63/66 | 86 ms | 539 ms | 1,694 ms | 4.38, 5.64, 4.30 s |
| 6 | 60/66 | 978 ms | 3,779 ms | 6,980 ms | 30.95, 32.28, 25.41 s |
| 7 | 33/66 | 2,992 ms | 6,969 ms | 7,007 ms | 79.10, 77.01, 76.15 s |

Each denominator includes Race three times. It was a verified immediate win in every run, credited one ply. Mortar 119 was the other miss at six, returning the completed fifth ply three times. Seven reached five or more on 62/66 and six or more on 60/66. The three batches finished seven on 10, 11 and 12 starts.

| Cap | Median wait on supported middlegames | Total for all 18 | 5+ plies on original eight | 6+ | 7 |
|---|---:|---:|---:|---:|---:|
| 5 | 0.300 s | 5.61 s | 6/8 | 0/8 | 0/8 |
| 6 | 1.741 s | 33.90 s | 6/8 | 6/8 | 0/8 |
| 7 | 6.965 s | 125.36 s | 6/8 | 6/8 | 0/8 |

The [eight-board pilot](../../tools/dupre_supplement_v1.json) requires at least two successes in three attempts. Debate 33 and Giant 22 still lack native coverage. We corrected an earlier [report](wraith-readiness.md) that mislabeled Queen 20 as a middlegame. Queen 20, Charge 48 and Win 44 are the other unsupported cases in the 27-board inventory. All five remain regular Dupré decisions in the preview. They carry no worker timing credit. These boards are too few and too familiar for the representative depth target.

## Where the extra time went

At seven, 70,627,714 of 109,914,047 reported resolutions on the 66 starts came after the last completed iteration. **64.3%** of that work produced no different selection. At six it was 8,011,807 of 37,670,947. The dropped worker on Mortar contributes no work count. Any wall time lost there stays in the waiting figures. Two of the 531 total decisions exceeded seven seconds, both in the first seven-ply batch.

- **Mortar 119** missed the ticket deadline. The emergency CPU chose b8–b7 and committed at 7,007 ms. The search normally chooses the mortar aimed at d4. The emergency survived the immediate check, though every equal-depth continuation favored the usual decision. Do not count a timed-out forecast as played.
- **Wraith 42, opposing reply** committed at 7,004 ms. All three seven-ply runs on that reply finished six and found a strictly better pair at seven. The previous choice g4–e6 took the queen immediately. The alternative d7–a7 scored 220 against 210 with 38, 51 and 55 of the 58 replies completed. Each incomplete comparison returned a single, unscored action. [Finishing the search separately](../../tools/dupre_native/deeper/timed/partial.json) took 5,841,947 resolutions and confirmed d7–a7, with the queen capture at the end of the forecast. This is a useful interruption behavior. The original trade remains ungraded.

## Did the four different middlegame moves help?

We saved the original decisions before providing the [external challenges](../../tools/dupre_native/deeper/timed/extension.json). The table compares the opponent's score after each **actual** move. Lower is better for the initial player. Each column pair uses the same opponent search from that settled board with no clock. Moving the horizon one step can reverse the preference.

| Position | 5-ply move / 6-ply move | 4 more plies | 5 more | 6 more |
|---|---|---:|---:|---:|
| Slime 27 | c5–b6 / c5–f2 | −260 / −250 | −210 / −220 | −260 / −250 |
| Bones 24 | d8–a5 / b7–b5 | −60 / −60 | −20 / −40 | −60 / −60 |
| Italian | f3–g5 / h2–h3 | −20 / −10 | 20 / 10 | −10 / −10 |
| Gambit | b7–b5 / d8–e8 | −10 / 0 | 10 / 10 | −10 / 0 |
| Mortar 119, worker / emergency | ability e3–d4 / b8–b7 | −140 / −110 | −120 / −90 | −140 / −80 |

For the four middlegames, two pairs tied and two favored the original move at the longest common horizon. The changed choices have no demonstrated tactical advantage. These are heuristic assessments under the current policy. The same two follow-up players also got fresh seven-second decisions on each branch. All 20 moves came from the worker and committed within the budget. No forced win emerged.

## Challenges and replay

- The [eight-action queen pursuit](deeper.md) escaped at seven on 6/6 with both colors combined. Five and six each lost 6/6. All three caps held the shorter traps and the longer knight traps. A fresh decision followed every actual opposing king move. These mirrors are one diagnostic motif outside the original planning test.
- Under the [M4 rules](../../tools/dupre_m4_protocol.json) Cannon 158 held through the required interval, then forecast a longer loss. All nine original forecasts included Qxa6. After the independent Qb8 challenge all nine chose the only immediate defense, Bc8. In the promotion race all nine expected Kg8 and all nine promoted correctly after f2. Both responses were already available [at three plies](slime-planning.md). Cannon 34 still had no friendly mortar shot in its forecast. Quarterly survived through impact and forecast the later loss. Race won immediately. Win 44 remains unavailable. **M4 stays open.**
- The 531 original decisions include 198 packed starts, 45 replies, 252 defender decisions, 18 retained wins and 18 deliberate forced-pass refusals. All 18 refusals used the emergency player as expected. One other decision used it for a deadline. There were 38 additional decisions on external challenges or changed moves. All 38 stayed on the worker within budget.
- At all 34 distinct settled packed starts and responses, Godot checked 1,251 legal opposing replies and 1,320 prompt outcomes with zero immediate losses. Six positions retained the turn and one had already ended. The follow-up examination found zero immediate losses in 1,028 outcomes across 22 distinct positions. Both checks start after the choices actually played. A retained turn supplies no evidence about enemy replies.
- Godot replayed 355 distinct forecasts covering 1,296 actions, 137 more covering 504 actions on fresh continuations and 30 covering 150 actions at equal opposing depth. The clock comparison independently recomputed the work behind every available forecast, including exact pairs. The worker and command-line results agreed on all completed iterations.

## Reproduce

Use the [proof directory](deeper.md#reproduce) from the same Mac and Godot build. Run the two experiments serially without competing heavy jobs. Timings and cutoffs may vary. Keep the original trials and any new measurements separate.

```sh
python3 -B tools/run_dupre_deeper_timed.py --godot "$GODOT" --proof "$work/proof" --out "$work/clock"
python3 -B tools/check_dupre_deeper_play.py --godot "$GODOT" --proof "$work/proof" --trial "$work/clock"
python3 -B tools/test_dupre_deeper_timed.py
```

# Dupré • The six earlier kings under the Wraith worker

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Measurements](../../tools/dupre_native/wraith/roster/trials.json) · [Regression tests](../../tools/test_dupre_wraith_roster.py) · 22 December 2026

**Complete offline · 3d.3e.3c.2b · Earlier kings under the seven-second clock**  
**Next · 3d.3e.3c.3 · Verified wins across consecutive turns**

## Decision

**Keep the shared Wraith worker as the offline candidate. Keep the separate engines as a performance reference.** Both returned the same moves at the same depth. Separating the engines saved 1.9 ms at the median across individual paired moves. The prototype adds 177,640 library bytes and duplicates rule implementations. At this cap there was no additional completed ply, saved deadline or improved answer to justify maintaining two copies.

Preserve the option to generate specialized code from shared rules. Revisit it if a deeper search, a new mechanic or a phone benchmark shows that the saved work changes the answer, time to reach a useful depth or frame pacing. The current test provides no reason to build an engine per king or matchup. The signed preview and live Dupré are unchanged.

## Which moves survived?

All four workers played the same decisions on the 19 earlier positions. These include the five supported [planning positions](slime-planning.md), two openings, both Slime development boards and the earlier tactical controls. The panel covers Classic, Arakne, Quarterly Initiative, Cannon, Necromancer and Slime. The shared and separate workers use the [50-point danger estimate](wraith-timed.md) when Wraith is present. The six-king reference uses the original handoff ticket and worker corresponding to the signed preview. The fourth worker supplies the [ordered-reaction baseline](mixed-reactions.md).

| Measured decisions | Six-king reference | Ordered reactions | Shared Wraith engine | Separate engines |
|---|---:|---:|---:|---:|
| Two batches on 19 boards, with extra planning repetitions | 58 | 58 | 58 | 58 |
| Constructed mixed-reaction positions | — | 34 | 34 | 34 |
| Fresh responses to two unpredicted replies | 4 | 4 | 4 | 4 |
| Eight interleaved rounds on 19 boards | 152 | 152 | 152 | 152 |
| Total | 214 | 248 | 248 | 248 |

All **958 measured decisions** reached the board within seven seconds. In 902 cases the worker completed five plies. In the other 56 it verified an immediate win on the race board at one ply. No emergency player took over. The longest interval to commit was 1.781 seconds on Mortar 119. Repetitions of the same positions measure reliability and speed. They provide no estimate of win rate or coverage beyond those boards.

### Planning and counterplay

All five earlier objectives held. The [runner](../../tools/run_dupre_wraith_roster.py) saved the initial decisions before revealing two legal challenges. For both challenges Godot built a fresh board from the actual first move. No prior forecast was provided to the answering CPU. Each build played each response twice.

| Position | Forecast reply | Challenge | Dupré's fresh answer |
|---|---|---|---|
| Cannon 158 | b6–a6 | Queen b6–b8 | Bishop a6–c8 |
| Promotion | King h8–g8 | Pawn f3–f2 | c7–c8=Q |

Both challenges tied the forecast reply for the opponent's best score in the independent four-ply search. All 16 fresh answers held against immediate loss. The same answers were available with three plies remaining. This preserves the existing adaptation result. It gives no new M4 planning credit. Cannon 158 still forecasts a longer loss. Quarterly 100 survives to impact with Ke2 and still forecasts defeat.

### Simultaneous reactions

The original six-king worker lacks support for these combined prompts. We used the 17 constructed positions only with the other three workers. All three compatible builds agreed on every chosen path, prompt owner, answer and settled board. The five pinned boards required two Split placements followed by Raise Dead. On two overlapping impacts the commands were identical, but reversing the impacts changed the last Raise square from [5,4] to [4,5] and the score from 0 to −10. Both cases retained the correct order.

## Time to play the same decisions

Two full batches ran with reversed build and board order. Their larger gaps between observations left them vulnerable to load changes. For the closer timing comparison, four warmed headless Godot processes took turns on each board. A [test harness](../../tools/dupre_native/wraith/roster/paired.gd) let exactly one search run at once. Waiting for the previous process occurred before creating the board and before starting the clock. The test used Godot 4.5.2 on the Intel Mac, seed 90210, a five-ply cap, seven seconds per decision, no work cap and no opening book.

Time starts immediately before Think and stops at the board's primary-action commit. It includes setup, queueing, the worker, main-thread polling, decoding, validation and submission. Split placements, other subsequent prompts, animations and rendering are outside that interval. The archive includes the time to receive the thought and the time waiting for the worker. These are headless timings. Frame pacing, mobile cost and win rate remain open.

**Timing correction.** In the [superseded pilot](../../tools/dupre_native/wraith/roster/pilot.json), reversing traversal also changed the index used to rotate build order. Some builds ran first three times on a board and others just once. The corrected run retains each board's original index. The worker inputs and completed handoffs verify that each build occupied each slot twice and followed every other build twice **on each board**. The pilot and four warmups are excluded from all counts and timing summaries above and below.

The first two columns of results use the combined commit time for one pass through all 19 boards. Each change is the median of eight paired percentage changes. The speed columns give each board equal weight, using the geometric mean of reference time divided by candidate time after taking each board's median. Values above 1 favor the candidate. The 19-board comparison requires identical decisions. The five planning boards also require the independently checked objectives.

| Candidate vs reference | Change in total time | Faster rounds | Speed on 19/19 boards | Speed on 5/5 planning boards |
|---|---:|---:|---:|---:|
| Shared vs six-king | −3.5% | 5/8 | 0.955× | 0.986× |
| Separate vs shared | −6.9% | 5/8 | 1.070× | 1.011× |
| Separate vs six-king | +1.2% | 3/8 | 1.022× | 0.996× |
| Separate vs ordered reactions | +2.5% | 3/8 | 1.013× | 0.955× |

The separate build was quicker than the shared build on 99 of 152 move pairs, with a median difference of 1.856 ms. It had a lower median on 17 of 19 boards. Mortar 119 alone regularly took over one second. Removing it as a sensitivity check changed the median saving per pass to 13.2%, with six wins in eight passes. The changing size of the effect and the disagreements against the other references make small speed differences hard to generalize. The five planning boards showed little overall gain from separation.

Each pass did exactly 1,922,267 resolutions on the 19 boards. The earlier [standalone cost study](wraith-cost.md#cost-on-the-six-earlier-kings) measured process CPU as well as internal search time. Its 9.4% CPU saving is a separate measurement.

## Reproduction

Use the pinned Intel Mac toolchain, Godot 4.5.2 and fresh output outside the project. Supply the verified [Wraith worker run](wraith-worker.md#reproduce) and [cost trial](wraith-cost.md#reproduce) directories. The runner rebuilds both reference binaries, checks all worker and driver identities, regenerates the five tactical proofs in Godot and checks the two challenges. All build comparisons use identical public snapshots. Two passes without time or work limits through the standalone searches, in opposite orders, verify the results through the five-ply limit. Godot independently replayed and rescored 186 distinct iteration forecasts covering 522 actions. Clock observations remain local to each new run.

```sh
work=$(mktemp -d)
python3 -B tools/run_dupre_wraith_roster.py --godot "$GODOT" --worker "$WORKER_RUN" --cost "$COST_RUN" --out "$work/roster"
PYTHONPATH=tools python3 -B -m unittest test_dupre_wraith_roster
```

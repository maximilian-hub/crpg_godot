# Dupre planning exam — incumbent, 14 December 2026

**The first challenger has a concrete job:** find Cannon's quiet bishop defense at the normal seven-second budget, and explain the follow-up against the opponent's best threat. Today's brain finishes its search in about five seconds on this board and still loses. Keep the Wraith queen rescue and the immediate king kills. These are goals for a challenger, **not** changes to the playing brain.

## Scorecard

Five recorded pre-move positions and one synthetic board were frozen before measuring. “Fixed” is two identical-work trials (48 reply/extension units, clock off); “7 s” is three serial trials with the ordinary 4,096 cap; “finish” removes **both** limits but not the incumbent's shortlist or horizon. Each seven-second cell shows the move chosen in **all three** trials. Replies below are covered across all candidates, not depth. A fallback is not a verification.

| Board | Fixed | 7 s: move, coverage, status | Natural finish: move, wall time | What the rules grader established |
|---|---|---|---|---|
| Cannon 158: quiet defense | Bxe4 | Bxe4, 367 each, verified | Bxe4, 5.46 s | Fails beyond the verified horizon. Ba6 survives all 61 opposing setups for the two opposing turns tested. |
| Cannon 34: delayed offense | Ke7 | Ke7, 246 / 243 / 186, fallback | Mortar f5, 10.92 s | Ke7 opens a new firing lane; the direct shot also applies pressure. Neither proves a hit. |
| Classic race: original synthetic | cxb7 | cxb7, 0, terminal | cxb7, 0.023 s | Wins on the spot, so this fixture **cannot** assess promotion planning. |
| Cannon 44: immediate win | Rxe1 | Rxe1, 0, terminal | Rxe1, 0.16 s | The rook actually kills the opposing king. No reply search needed. |
| Quarterly 100: lethal danger | Kf1 | Kf1, 113 each, verified | Kf1, 0.63 s | Survives against best opposition through the pending mortar impact. Kd1 allows Qxd1 immediately. Not proof of eventual survival. |
| Wraith 42: material exchange | Bxe1 | Qxg4, 122 / 131 / 131, fallback | Qe5, 40.28 s | Fixed work allows a free queen. Both longer-budget moves retain the queen against every immediate reply. |

All six fixed-work pairs matched in native move/path, candidate results, resolution, reply and extension counts. All uncapped runs terminated naturally; no invalid root or unsettled immediate audit. Four boards finished or found terminal wins within seven seconds; two used explicitly unverified fallbacks on all three trials. Six terminal/unvisited roots on Cannon 44 (ten on the original race) are not a timeout: the *selected* candidate is a settled win and no alternative can improve that result. Changing the budget isn't equivalent to searching deeper.

### What would spoil each apparent plan?

- **Cannon 158:** Bxe4 looks fine one move out: none of 62 replies wins immediately. But after Qb8 **all 58** Black defenses allow a kill next turn. Bf1 fails similarly (54 defenses). After **Ba6 Qb8**, **Bc8** is the only holding defense. Ba6 was legal but absent from all six shortlisted roots; even the incumbent's quiescence classifier calls Bc8 quiet. The four-ply grader quantified over legal opponent setups, a Black answer, and the next opponent move. This is bounded survival, not a forced win, and it doesn't imply Ba6 is the only good root.
- **Cannon 34:** after Ke7 all 60 legal opponent responses leave the d2 mortar anchor in range on Black's next turn; its area includes d1/e1, not just the anchor square. Range is not damage: the legal sequence **Ke7, Bxf6, mortar d2, Qd3** gets the queen clear. Against the direct f5 shot the bishop on g5 can leave the zone while capturing the f6 knight. The two candidate moves both preserve king HP, queen and rooks through one reply; no claim that one is a forced improvement over the other. The fallback's purposeful-looking setup does not prove it foresaw the follow-up.
- **Original race:** c6-c7 permits ...f3xg2, killing White. Even c6-c8 is legal because the fixture's pawns have not moved, and promoting still allows that kill. The audit enumerates all 11 roots through four half-moves or first terminal/promotion; “still live” is not a draw.
- **Cannon 44:** terminal after the root. There is no legal reply to invent.
- **Quarterly 100:** the two immediate audits each settle 37 replies. A separate alternating survival test continues to removal of the recorded mortar (`entity_39`, due turn 52), not just to Black's first step. A surviving line is required against **all** opposing choices; unknown results are never marked safe.
- **Wraith 42:** Bxe1 damages, but does not kill, the Quarterly king. The granted pawn move g4xe6 then takes Black's queen. The best immediate material answer still leaves Black at −11 from Black's perspective. Qxg4 removes the attacker; Qe5 also saves the queen. Both allow d7-d8 promotion, but the b8 rook can capture the promoted piece on d8. Don't grade a move solely by its one-reply material floor or assume the slower choice is stronger.

**Supplement, outside the six:** before running a second Classic fixture we froze its construction and criterion separately. White Ka1/Pc6 vs Black Kh8/Pf3, pawns already moved, removes both immediate king kills. Dupre played c7 in both fixed runs, all three seven-second trials (36–39 ms), and uncapped (44 ms). The independent four-ply oracle finds c7 forces White's first promotion by ply three; every legal king move lets Black promote first. This establishes a correct outcome to retain, **not** that the incumbent searched a promotion plan. Do not pool these six extra trials with the original exam or the blind games.

## Rendered desktop cost

Three separate seven-second turns in one 2560×1600 macOS sandbox window; Intel Iris 6100, Godot 4.5.2, Vulkan renderer named `mobile` **on the Mac**, 3 ms policy slice. Same Wraith board, fresh seeded brain (90210); not a reconstruction of its private historical session. Frame intervals include game, rendering, scheduler and OS time. No concurrent game benchmarks; system load and thermals not controlled.

| Trial | Elapsed | Covered replies | Frame p95 | Frame p99 | Longest uninterrupted AI slice |
|---|---:|---:|---:|---:|---:|
| 1 | 7.015 s | 40 | 23.37 ms | 28.62 ms | 27.69 ms |
| 2 | 7.025 s | 40 | 22.71 ms | 27.85 ms | 23.65 ms |
| 3 | 7.031 s | 42 | 18.58 ms | 26.78 ms | 24.28 ms |

All three chose Qxg4 as fallback; no invalid roots. Baseline median run-level p99 **27.85 ms**, median longest slice **24.28 ms**. Neither is a guarantee. The sandbox trace emitted resource-in-use/ObjectDB warnings at process teardown after all three rows; no script error or missing trace. No phone measurement or desktop/mobile behavior change.

## Reproduce and compare

From the project root, with a fresh output directory and permission to open a desktop window:

```sh
python3 -B tools/run_dupre_planning_exam.py --godot "/path/to/Godot" --out /tmp/dupre-planning-m1
```

- [Manifest and frozen gates](dupre_planning_exam.json), [supplement](dupre_planning_race_control.json), [measured native actions and counters](dupre_planning_baseline.json). The runner writes raw decisions, legal roots, candidate results, challenges, window log, source fingerprints and both JSON and Markdown scorecards. Stages can be split: `decisions`, `audit`, `supplement`, `window`, `report`, using the same output directory. Each measured pass starts a new headless Godot process per board; case order rotates. Run future A/B headless and window arms serially in alternating order, on the same machine and renderer.
- Original recordings are ignored by Git. [Frozen excerpts](../tests/fixtures/dupre_replay/planning_sources.json) contain the position, review context and provenance, not entire games (per-case JSON compressed with zlib and base64). If present, local exports must match the manifest; otherwise excerpts replay standalone. Decisions never receive the future move, expected answer or grader's copy of the played branch. The original synthetic [position](../tests/fixtures/dupre_replay/planning_pawn_race.json) comes from the existing endgame soak. For recorded cases the saved CPU RNG and core streams are restored, but history is only reconstructed own actions/settled boards. Synthetic uses fixed seed 90210. Book off throughout. Secondary choices, including reactions, follow the simulation policy, not an exhaustive human-choice tree.
- Desktop passing configuration frozen: pure core, mask queries, paired rescue, breadth schedule, normal candidate target 6 (mandatory roots can exceed it). Real working tree, not pristine HEAD; scorecard includes source fingerprints, Git base and runtime overlays. Raw timings include cooperative waits; active is a wall-time estimate, not a CPU counter. No new in-game instrumentation. Scorecard lists elapsed/active/wait, normal replies, quiescence nodes, core steps, candidate statuses and chosen reply coverage. The incumbent does not emit a completed multi-turn principal variation: its ordinary verification is the shortlisted root and immediate replies, with selective forcing extensions. Offline evidence is **not** a line the brain claimed to see.
- **Decision gate:** demonstrate two distinct planning motifs including a mixed king, each in at least 2/3 seven-second trials, with credible opposition and the actual intended follow-up; compare one ply shallower. Preserve immediate wins, avoid new immediate losses, and never call incomplete evidence verified. Incumbent demonstrated **no certified multi-turn plan** by this definition; it made some independently sound moves. For speed, compare time to the **same audited criterion**, report both solve counts and per-board/common-solved geometric-mean ratios. No ratio for unsolved cases, no 10× claim, no use of a faster wrong answer. Repeated >10% regression in median run-level p99 or longest slice triggers investigation. Reserve two *future*, distinct complete games with at least one non-book Dupre turn; openings may be present. Deduplicate histories/prefix exports and don't inspect or tune against them before the blind gate. No additional recordings needed to start the challenger.

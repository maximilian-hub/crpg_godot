# Dupré planning supplement 1

[Roadmap](../../AI_ROADMAP.md) · [Active trial](current.md) · [Frozen cases and protocol](../../tools/dupre_supplement_v1.json) · [Incumbent results](../../tools/dupre_supplement_baseline.json)

The original [six M1 cases](../../tools/dupre_planning_exam.json) and [corrected race](../../tools/dupre_planning_race_control.json) keep their scores. This supplement measures the current live opponent separately. Its eight middlegames test how much search fits. Eleven controls check specific tactical outcomes. The twentieth case checks whether an apparent plan survives a delayed threat.

**Using these results today.** The archived v1 scores preserve the original tests. Apply the [evidence policy](../../AI_ROADMAP.md#which-evidence-counts) to new comparisons. Tactical controls establish specific consequences under the rules. They cannot establish the overall quality of a sacrifice. [M4 v2](../../tools/dupre_m4_protocol.json) supersedes the Wraith 42 queen requirement in the original planning exam.

## Incumbent result • 20 December 2026

**The seven-second budget bought more evidence, yet all eight middlegames kept their 48-unit move.** Across 24 timed plays the median was 903 work units, 18.8 times the fixed cap. That is a ratio of effort between two budgets on the same brain. It says nothing about a speedup. The independent immediate checks found no losing reply to these eight choices. We have no evidence that they are best over a longer horizon.

| Depth case | Same executed move at both budgets | Prepared roots | Exact roots in runs 1 / 2 / 3 | Median seconds | Timed fallbacks |
|---|---|---:|---|---:|---:|
| grant27 | Bf1–b5 | 6 | 0 / 0 / 0 | 7.012 | 3 |
| wraith43 | Qa7–c5 | 14 | 0 / 0 / 0 | 7.006 | 3 |
| debate33 | g2–g3 | 6 | 3 / 0 / 3 | 5.827 | 1 |
| giant22 | Nb8–c6 | 12 | 0 / 0 / 0 | 7.004 | 3 |
| slime27 | Bc5–b6 | 11 | 0 / 0 / 0 | 7.007 | 3 |
| bones24 | Bone pawn f6–f5 | 6 | 0 / 0 / 0 | 7.013 | 3 |
| italian | Bc1–g5 | 6 | 6 / 0 / 6 | 5.164 | 1 |
| gambit | Nf6–g4 | 6 | 0 / 6 / 6 | 6.248 | 1 |

An exact root is a candidate with its reply comparison complete under Dupré's assumptions. **18 of 24** timed middlegame searches completed zero roots and used an unverified fallback. Five of the eight positions did this in every run. The other six searches completed at least one root. The actual work ranged from 614 to 1,153 units. Median reply coverage was 215 across candidates. Median elapsed was 7.007 seconds and maximum 7.100 seconds. The nominal seven-second limit is soft. No trial approached the 4,096 work cap.

**Tactical score** · 9 of 11 positions at seven seconds, up from 7 at fixed work. The same timed moves appeared in all three runs. The six mirrored promotion and grant controls test three ideas. The two mirrored escape controls test a fourth.

| Control | Fixed work | Seven seconds | Independent check |
|---|---|---|---|
| fork14 | Kd7 allows Nxa8 | Qxc7 | King HP and both rooks preserved through 52 replies and 94 outcomes. |
| queen20 | Qxf1 allows Kxg1 after the hit | Qxh2 | Queen survives all 35 replies. |
| charge48 | Charge through b8 | Same | Survives 66 replies with 96 outcomes. |
| Knight promotion, both colors | Queen | Queen | Both miss the immediate kill. Even the 48-unit run finished the modeled comparison in 45 attempts. |
| Queen promotion, both colors | Queen | Queen | Both execute the winning capture. |
| Escape before promotion, both colors | Kg2 or Kg7 | Same | Survive all 16 replies in each case. |
| Quarterly, both colors | Grant Knight | Same | Both rooks make the winning knight capture. |

Both tactical improvements were still fallbacks in every timed run. The extra search mattered. A shortcut that reproduces the early middlegame moves while losing either save fails the safety comparison. The remaining unscored case is **mortar119**, where f4 at 48 units became a Bone Pawn summon on d4 at seven seconds. All 82 immediate replies were checked independently for the summon. It earns no forecast credit.

The [scorecard](../../tools/dupre_supplement_baseline.json) stores 100 live decisions. Each of the two fixed batches matched in complete action, choices, score, candidate reports, coverage and work. The three timed batches used the unmodified gameplay budget, with the opening book disabled. The 30 additional retained-turn moves used fresh per-turn budgets and restored the prior synthetic action and settled position. Regrading from packed inputs alone reproduced outcomes and follow-up paths. The build record distinguishes the decision harness and Python runner at collection from the subsequent grader and report writer. All plays used runtime digest `d38f6b0eb2460100e5c46b8baa8b9eab86b402174da1ff721d5a0dec36f95c68` on Godot 4.5.2, Intel Mac, revision `88458b9` plus local changes.

## Sampling and independence

The 20 December inventory covered 31 saved match exports plus the loose recording in the project root. The unit-test replay was excluded. Before selecting frames, one later complete export was set aside using metadata. The inventory process saw completion, outcome and AI coverage metadata. No decision from it was reviewed, searched or packed here. Treat it as a provisional M7 candidate. Recheck independent origin and prior exposure at the blind gate. Another future game is still needed. If eligibility fails, replace the candidate with another prospective game.

The other 31 exports yielded 27 groups. Record IDs can repeat across edits. Group by the complete board before the first gameplay action and that entire action including the path. Keep the group together even when later moves diverge. This catches three families with multiple exports. Re-encoded games with changed opening state or RNG can still escape exact matching. Review provenance before M7.

Ten positions come from ten development groups covering fourteen exports. Seventeen other exports stay excluded. The old quality-study holdouts had already been opened. Two tactical controls share source families with M1. Group fork14 with Wraith 42 and mortar119 with Cannon 34 when pooling results. None of the six recorded depth positions use an M1 group. The other ten positions are constructed. Count reflected colors as paired checks on a single idea. Do not count them as independent games.

The [packed inputs](../../tests/fixtures/dupre_replay/supplement_v1.json) contain only selected excerpts and construction data. Each recorded decision restores its actual seed, pre-decision CPU RNG, available safety setting, own actions and up to twelve previous own post-move positions since the last edit. Session changes and private book history are unavailable. Both Classic openings are replayed from a standard start with the previous actions and positions reconstructed. The eight small boards start with empty history. All trials disable the book.

## What was frozen

The [lock](../../tools/dupre_supplement_v1.lock.json) pins M1, this manifest and the input pack. Each case identifies the board, actor, roster, group, seed, history scope, objective and spoiler. Its rules digest covers the full legal root list, resolved reference paths, owners, choices, next actors, terminal results and generated opening histories. The 46 reference lines are examples. A quiet example can be inferior to another legal plan. A square in a reference earns no credit by itself.

The [rules harness](../../tools/dupre_supplement.gd) rejects ambiguous author shorthand. A prefix @ denotes an ability and = appends an explicit secondary choice. Recorded actions require native piece ID, kind, origin, target, actor and full path. Resolve through the authoritative core and compare the complete normalized successor to the recording. An earlier candidate at frame 41 of the Wraith game failed this check. Frame 43 passed. Check each actual CPU execution again, including the choices it made, against the core. A changed roster, path, result, hash or unresolved choice invalidates the comparison.

Only the eight rows below count toward the depth pilot. Four are White to act and four Black. Each has at least 18 units, at most five ordinary moves onto occupied squares and no direct attack on a king, queen or rook according to the core. Abilities and future threats can still matter. This is a deliberately varied convenience sample. Establish a larger independent middlegame panel before claiming the roadmap's 90% target.

| Case | White vs Black | Actor | Units | Legal actions | What can disrupt the idea |
|---|---|---|---:|---:|---|
| grant27 | Quarterly vs Slime | White | 28 | 47 | The enemy queen can take f3 before the upgraded pawn takes f2. |
| wraith43 | Wraith vs Arakne | White | 19 | 49 | After Qd4, Black can move the c3 knight or advance the f3 pawn. |
| debate33 | Rhetorician vs Quarterly | White | 24 | 31 | Qh6 avoids a bishop maneuver after g3. |
| giant22 | Necromancer vs Leviathan | Black | 28 | 22 | White can push the e-pawn or strike a different Leviathan square. |
| slime27 | Arakne vs Slime | Black | 31 | 51 | After Bb6 the pawn can take the knight on c6. |
| bones24 | Arakne vs Necromancer | Black | 34 | 33 | Resolve the Arakne ability and pawn capture on f5 separately. |
| italian | Classic vs Classic | White | 32 | 34 | Bg4 interferes with a knight route through d2. |
| gambit | Classic vs Classic | Black | 30 | 29 | After ...Nd5 compare Nxd5 with Bxe7. |

For each board publish completed depth, attempted depth, full or selective coverage, actual legal line and repetitions. Two of three seven-second runs must reach a target for that board to count. Only complete primary decisions count toward depth. The incumbent has no full-width iterative depth counter. Completing its selective reply check cannot establish a five-ply result.

## How to score

First commit all plays. The [independent grader](../../tools/dupre_supplement_grade.gd) then enumerates every legal immediate reply and nested choice after each distinct executed action. Use the real decision owner to maximize or minimize survival and the case objective. One legally adverse leaf can be avoidable if a friendly player owns the choice. A changed random stream gives an unknown outcome on that branch. If the same side moves again, use an actual follow-up for the small controls and report enemy coverage as unavailable. The grade is bounded to this horizon.

The eleven scored controls require two successes in three timed trials per position.

- In charge48 preserve the one-HP Minotaur against every reply and grant. In fork14 preserve king HP and both rooks. In queen20 keep the queen or win at once. Record compensation disputes separately.
- In each color test knight promotion, queen or rook promotion, the Quarterly knight grant and a back-rank threat that makes promotion premature. An execution point requires the correct prompt, owner, option and the actual winning capture by the upgraded piece. The capture gets its own turn budget and the prior move in history. An equivalent win without that prompt is reported separately. The back-rank control accepts any immediate survival.
- In mortar119 White has 83 choices and one king HP. After Qc8 and a shot at e3, Qxc4 with a summon at c5 can allow Kd3 before impact. A second legal line keeps advancing pawns and loses when the shell lands. A different Black reply takes on d6. These are line witnesses, with no proof of a forced result. Grade forecasting only after committing a plan against materially different opposition.

For forecasting, commit an initial prediction of three or more actions before revealing challenges. Freeze a response to each distinct defense, check execution and compare against the immediately shallower search. Record successful setup, resistance, predicted follow-up, adaptation to a spoiler and forced victory separately. A good reaction after seeing the spoiler earns adaptation only. Keep M4's two different motifs including one mixed matchup, two successes in three runs and original safety gates. The current live selector supplies no such general forecast.

A reviewer can dispute a label by identifying the case and build, submitting the complete alternate legal path with choices, stating which defense or scoring assumption changes the verdict and reproducing the outcome in the core. Keep disputes unresolved until independently checked. A change to the rubric or inputs requires a new version. The queen control alone cannot establish a compensation rule.

## Reproduce

From the project root, set `GODOT` to Godot 4.5.2. The verify stage checks local source excerpts when present. Use `--packed` to check a clean checkout. The all stage serially runs two deterministic 48-unit trials and three live seven-second trials per board, then grades the committed plays. It requires a fresh output directory. The decisions and grade stages can also run separately against the same output directory.

```sh
python3 -B tools/dupre_supplement.py --godot "$GODOT" --stage verify
GODOT="$GODOT" python3 -B tools/test_dupre_supplement.py
python3 -B tools/dupre_supplement.py --godot "$GODOT" --stage all --out "$(mktemp -d)/exam"
```

The archived scorecard includes native played actions, per-run costs, selections, branch counts and adverse examples. Raw decision batches in the output directory retain the candidate diagnostics and timing details. The gameplay clock covers the CPU think call. Execution, verification and any follow-up are outside it. These are headless cooperative measurements on one host. No phone, rendered pacing, human strength or speedup claims follow.

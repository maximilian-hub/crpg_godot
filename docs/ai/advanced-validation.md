# Dupré Advanced • Reproducing the tests

[Results](advanced.md) · [Development engine](../../tools/dupre_engine/README.md) · [Qualification checks](../../tools/qualify_dupre_advanced.py)

| What do you want to verify? | Where to start |
|---|---|
| Play a match or try a puzzle | [Playing Advanced](advanced-play.md) and [resuming a study](#try-the-installed-player-after-fork-here) |
| Check a new human match | [Single report](#reviewing-an-advanced-recording) or [same-seed pair](#check-both-colors) |
| Qualify the installed opponent | [Installed version](#recheck-the-installed-version), [components](#reconstruct-from-the-individual-studies), [clocks](#measure-play) and [actual commands](#verify-what-was-actually-played) |
| Reproduce match results | [Follow-up checks](#follow-up-checks), [Reset](#repeat-the-tests-from-reset) and [results viewer](#check-the-match-report) |
| Test a new attack | [Optional search](#test-the-optional-attack-search), [budget](#compare-move-order-and-try-a-single-tactical-budget), [playing it out](#compare-finishes-against-the-same-defender) and [early verification](#check-a-win-before-deepening) |
| Test a better defense | [Last hit point](#test-a-larger-soft-goal-on-maximum), [refutations](#check-for-a-loss-after-the-predicted-reply), [Quarterly 65](#recheck-the-defense-on-quarterly-65) and [extra time](#check-the-clock-after-a-proved-loss) |

## Recheck the installed version

On the development Mac, run from the project root with `GODOT` set to the tested Godot 4.5.2 executable. The installer verifies the release, its evidence, rules, native worker and controller. Each of the first two commands also starts the actual launcher briefly. The second builds an independent copy from the source archive without replacing a working installation.

```sh
python3 -B tools/install_dupre_advanced.py --godot "$GODOT" --verify-only
python3 -B tools/install_dupre_advanced.py --godot "$GODOT" --rebuild --window
python3 -B tools/install_dupre_openings.py --godot "$GODOT" --verify-only
python3 -B tools/check_dupre_advanced_example.py --godot "$GODOT"
python3 -B -m unittest discover -s tools -p 'test_dupre*.py'
```

As a separate compatibility check, run the ordinary game and AI tests. The desktop sandbox scene ends a few frames after its final hit sound. As in the earlier [Wraith tests](../../tools/run_dupre_wraith_release.py), cap that one test at 10 fps so the sound can finish before shutdown. Keep that setting out of AI timing studies.

```sh
for test in cpu_player_characterization dupre_opening_book_characterization dupre_characterization \
  dupre_choice_characterization dupre_match_characterization dupre_archer_core_characterization \
  dupre_endgame_characterization dupre_endgame_soak dupre_optimization_investigation dupre_special_king_performance
do
  "$GODOT" --headless --path . "tests/headless/$test.tscn"
done
"$GODOT" --headless --path . --max-fps 10 tests/sandbox/board_sandbox_characterization.tscn
"$GODOT" --headless --path . tests/sandbox/mobile_board_sandbox_characterization.tscn
```

The regular opponent's short endgame comparison gives both policies the same limit of 24 work units per move. To reproduce the original time-sensitive version separately, append `-- --endgame-profile=timed` when running `dupre_endgame_soak.tscn`. That keeps the 250 ms deadline as well as the work limit. The existing `-- --endgame-profile=soak` still uses three seeds, 40 plies, 64 units and 600 ms. The timed modes can change results under load. The seven-second game settings are independent of these fixtures.

To restore the tested C++ sources alone, run `python3 -B tools/dupre_advanced_source.py --out "$work/advanced-src"` with a new destination under an existing temporary folder. Normal development uses `tools/dupre_engine/src`. The other previews keep their own sources and launchers.

### Try the installed player after Fork Here

Run `python3 -B tools/check_dupre_study_play.py --godot "$GODOT"` with the launcher installed. This opens only the seven prepared studies. Each trial selects a note, uses **Fork Here**, gives the side to move to the preview, presses Play, waits for one decision and saves a new child recording. Any human reaction goes to the first legal square. The test reopens the saved file and checks the AI label, parent, board, move, responses and final position.

Use `--out "$RUN/fork-play"` to keep the new games and results in a fresh folder. Use `--pilot` for eight smaller checks of the two Necromancer studies and the original Quarterly attack. The 20-decision exercise uses Maximum in forward order, then Balanced in reverse, with Auto and opening advice on. The study notes and illustrated moves stay outside the search request. Compare the first actions only after play. A different command may achieve the same goal.

## Reconstruct from the individual studies

This is for repeating the engineering comparison. The short installation check above needs none of these scratch builds. Preserve the original reports. Keep the full raw timings, submitted commands, analyses and temporary builds outside the project.

| Variable | Verified input |
|---|---|
| `LMASTER` | [Engine baseline](engine.md#reproduce) containing the original boards and standalone engine |
| `FSAVED` | The `finish` source restored with `dupre_engine_snapshot.py` for historical helpers |
| `REFEREE` | The archived [combined](combined-search.md#reproduce) engine directory with the checks executable used in [the earlier comparison](useful-speed.md) |
| `BSCREEN`, `BMARK` | [Screened Openings](openings.md#reproduce-the-review) build and [opening positions](repertoire.md) including `players/grade.out` |
| `ETABLE` | [Classic solution](classic-endings.md#reproduce-the-solution) with `classic.bin` |
| `NODES` | [Search efficiency study](search-efficiency.md#3d3l4b--repeat-the-same-work) including the isolated speed build |
| `FINDER`, `RESIST` | [Proof finder](planning-return.md) on the restored `finish` revision and `python3 -B tools/build_dupre_resistance.py --finder "$FINDER" --out "$RESIST"` on that revision |

The assembly verifies each option against its own study. Keep the source override for historical helpers. Set it to the new source for the new build only. Use a fresh temporary directory.

```sh
set -eu
export PYTHONPATH="$PWD/tools"
export DUPRE_ENGINE_SOURCE="$FSAVED"
RUN="$(mktemp -d)"
TRIAL="$RUN/build"
ASTAGE="$RUN/staging"
python3 -B tools/dupre_advanced.py --book "$BSCREEN" --table "$ETABLE" --out "$TRIAL" --options both retained classic rescue split pursuit memory defense paced confirmed development declined
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B tools/build_dupre_engine.py --out "$TRIAL/engine" --godot "$GODOT"
python3 -B tools/dupre_advanced_package.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --out "$ASTAGE" --balanced 9 --maximum 9
python3 -B tools/dupre_advanced_source.py --archive --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --out "$RUN/source"
APKG="$(dirname "$(find "$ASTAGE/.cache/dupre_advanced" -name build.json -print)")"
```

For a repeat of the released candidate, compare both files under `$RUN/source` to the matching archives in `tools/dupre_engine/advanced`. Run the independent controls before starting the timed tests.

```sh
python3 -B tools/check_dupre_advanced.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --reference "$NODES" --out "$RUN/comparison"
python3 -B tools/check_dupre_advanced_responses.py --godot "$GODOT" --build "$TRIAL" --out "$RUN/responses"
python3 -B tools/check_dupre_advanced_targets.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --out "$RUN/targets"
python3 -B tools/guard_dupre_advanced.py --godot "$GODOT" --baseline "$LMASTER" --book "$BSCREEN" --table "$ETABLE" --direct "$BMARK" --trial "$TRIAL" --out "$RUN/interruptions"
python3 -B tools/check_dupre_advanced_visits.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --out "$RUN/visits"
python3 -B tools/check_dupre_advanced_ties.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --trial "$TRIAL" --visits "$RUN/visits" --out "$RUN/ties"
python3 -B tools/review_dupre_advanced_opposition.py --godot "$GODOT" --book "$BSCREEN" --source "$RUN/visits" --section visits --out "$RUN/opp-visits"
python3 -B tools/check_dupre_advanced_package.py --godot "$GODOT" --package "$APKG" --out "$RUN/damaged"
python3 -B tools/check_dupre_advanced_ownership.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --direct "$BMARK" --out "$RUN/owner"
python3 -B tools/check_dupre_advanced_resume.py --godot "$GODOT" --package "$APKG" --out "$RUN/recovery"
python3 -B tools/time_dupre_advanced_search.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --reference "$NODES" --out "$RUN/speed"
```

### Isolate the final opening change

The 692 public opening questions are [packed](../../tools/dupre_engine/development/combined-positions.json). This audit needs no access to saved games. Rebuild the pre-confirmation reference and recheck the submitted options against the previous [combined answers](../../tools/dupre_engine/development/after-combined.json). Keep the full inputs, deadline cuts, prompt replays and renewed responses. The script checks the earlier binary digest and the answers obtained before the book exception.

```sh
CTRL="$RUN/control"
python3 -B tools/dupre_advanced.py --book "$BSCREEN" --table "$ETABLE" --out "$CTRL" --options both retained classic rescue split pursuit memory defense paced
DUPRE_ENGINE_SOURCE="$CTRL/src" python3 -B tools/build_dupre_engine.py --out "$CTRL/engine" --godot "$GODOT"
python3 -B tools/check_dupre_declined_rook.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --trial "$TRIAL" --prior "$CTRL" --out "$RUN/development" --combined
```

The earlier 38-opening clocks and independent seven-ply controls have separate [evidence](development.md). Reviewing historical timing claims requires retaining the matching observed games. A fresh game can diverge at a time boundary.

## Measure play

Run the timing tests serially, on an awake machine with the laptop lid open. A long gap in a receipt must be investigated. If the OS slept, keep the affected files and repeat the series in a fresh directory. Keep the window available to the rendered tests. The middlegame display study opens six windows in sequence. It reuses the board order from the headless trial at both paces. Restore a quiet machine before taking timings after a compile or offline analysis. Each series verifies its inputs before it reuses an existing completed batch. If the source changes, use a fresh directory and a new build.

```sh
python3 -B tools/time_dupre_advanced_search.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --reference "$NODES" --out "$RUN/speed" --measure
python3 -B tools/dupre_advanced_scene.py --godot "$GODOT" --baseline "$LMASTER" --package "$APKG" --out "$RUN/headless"
python3 -B tools/dupre_advanced_scene.py --godot "$GODOT" --baseline "$LMASTER" --package "$APKG" --out "$RUN/window" --render
python3 -B tools/dupre_advanced_exam.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --out "$RUN/exam"
for series in smoke clock opening middles plans returns games mirrors roster pinned
do
  python3 -B tools/time_dupre_advanced.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --direct "$BMARK" --series "$series" --out "$RUN/play-$series"
done
python3 -B tools/dupre_advanced_display.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --out "$RUN/play-display"
```

## Verify what was actually played

Keep the two releases, final candidate and original referee available. The checks use separate processes for authoritative replay and native search. They retain opponent-owned reactions, decisions that missed the deadline and unfinished games. Compare the actual wall interval against the sum of recorded commitments and review long gaps.

```sh
for series in smoke clock opening middles plans returns games mirrors roster pinned
do
  python3 -B tools/check_dupre_advanced_trials.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --direct "$BMARK" --series "$series" --played "$RUN/play-$series" --out "$RUN/grade-$series"
done
for series in clock opening middles
do
  python3 -B tools/review_dupre_advanced_opposition.py --godot "$GODOT" --book "$BSCREEN" --source "$RUN/grade-$series" --section "$series" --out "$RUN/opp-$series"
done
python3 -B tools/check_dupre_advanced_scene.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --baseline "$LMASTER" --source "$RUN/headless" --out "$RUN/desktop"
python3 -B tools/check_dupre_advanced_scene.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --baseline "$LMASTER" --source "$RUN/window" --out "$RUN/desktop" --render
python3 -B tools/dupre_advanced_display.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --out "$RUN/play-display" --review "$RUN/grade-display" --prior "$RUN/grade-middles/middles-checked.json"
python3 -B tools/check_dupre_advanced_limits.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --headless "$RUN/headless" --window "$RUN/window" --out "$RUN/cuts"
python3 -B tools/dupre_advanced_exam.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --out "$RUN/exam" --review "$RUN/exam-checked"
python3 -B tools/check_dupre_advanced_gain.py --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --direct "$BMARK" --root "$RUN" --referee "$REFEREE" --out "$RUN/gain"
python3 -B tools/review_dupre_advanced_defenses.py --godot "$GODOT" --finder "$FINDER" --trial "$RESIST" --source "$RUN" --out "$RUN/defenses"
```

Review outcomes in the new run directory. Timing samples, including the exact number of positions reached at a deadline, can vary. The qualifier reads **archived** reports under `tools/dupre_engine/advanced`. To recheck the existing receipt after a matching build, run `python3 -B tools/qualify_dupre_advanced.py --godot "$GODOT" --package "$APKG" --out "$RUN/recheck.json"`. This alone cannot qualify a different binary or certify fresh timings. Treat a new candidate as a separate study and preserve the evidence for the version people can still play.

## Follow-up checks

The [wait comparison](../../tools/dupre_engine/advanced/waits.json) needs the clock, middlegame and display reports. Run the separate [regular opponent study](../../tools/dupre_engine/advanced/regular.json) on a quiet machine. The pilot exercises both controllers with the same real clock as the games. Finish the timed games before starting any of the extra analysis commands. Keep the short tests and full games separate. Only the full series contributes to the score. The cutoff reconstruction also requires the original clock, middlegame and display traces. For a new run, keep those raw traces together with their corresponding reports in the run directory.

```sh
python3 -B tools/time_dupre_advanced_regular.py --godot "$GODOT" --package "$APKG" --direct "$BMARK" --out "$RUN/play-oldpilot" --pilot
python3 -B tools/time_dupre_advanced_regular.py --godot "$GODOT" --package "$APKG" --direct "$BMARK" --out "$RUN/play-regular"
python3 -B tools/check_dupre_advanced_regular.py --godot "$GODOT" --package "$APKG" --direct "$BMARK" --build "$TRIAL" --table "$ETABLE" --played "$RUN/play-oldpilot" --out "$RUN/grade-oldpilot" --pilot --finder "$FINDER" --resist "$RESIST"
python3 -B tools/check_dupre_advanced_regular.py --godot "$GODOT" --package "$APKG" --direct "$BMARK" --build "$TRIAL" --table "$ETABLE" --played "$RUN/play-regular" --out "$RUN/grade-regular" --finder "$FINDER" --resist "$RESIST"
python3 -B tools/review_dupre_advanced_paces.py --godot "$GODOT" --book "$BSCREEN" --source "$RUN" --out "$RUN/waits"
python3 -B tools/check_dupre_advanced_cutoffs.py --godot "$GODOT" --build "$TRIAL" --source "$RUN" --out "$RUN/replay-cuts"
python3 -B tools/review_dupre_advanced_preferences.py --godot "$GODOT" --book "$BSCREEN" --build "$TRIAL" --source "$RUN" --out "$RUN/preferences-B" --series roster returns
python3 -B tools/review_dupre_advanced_preferences.py --godot "$GODOT" --book "$BSCREEN" --build "$TRIAL" --source "$RUN" --out "$RUN/preferences-C" --series games mirrors
python3 -B tools/review_dupre_advanced_preferences.py --godot "$GODOT" --book "$BSCREEN" --build "$TRIAL" --source "$RUN" --out "$RUN/preferences-R" --series regular
```

To compare the two desktop previews directly without advice, reuse the validated quiet starts from the regular-player matches. The same 16 moves set up each position in both studies. Keep the 16 [additional games](../../tools/dupre_engine/advanced/quiet.json) separate. Finish the timed play on a quiet machine before running the other three steps.

```sh
for mode in play review defenses preferences
do
  python3 -B -u tools/dupre_advanced_quiet.py "$mode" --godot "$GODOT" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --direct "$BMARK" --root "$RUN" --finder "$FINDER" --resist "$RESIST"
done
```

### Repeat the tests from Reset

The [first-turn check](advanced.md#3d3n5d--start-on-the-same-turn-as-the-sandbox) needs the full original opening, roster, regular, games and mirrors directories. Preserve these. The setup verifies all 192 initial boards, the eight developed positions and the exact order and inputs of every new batch. A pilot can run in its own directory by using that path throughout and passing `--pilot` to the reset runner through `review`. Run the full `play` step by itself. Subsequent replay has no wall deadline on the search.

```sh
python3 -B tools/dupre_sandbox_starts.py --godot "$GODOT" --package "$APKG" --direct "$BMARK" --out "$RUN/fresh"
for mode in setup play review defenses
do
  python3 -B -u tools/dupre_advanced_reset.py "$mode" --godot "$GODOT" --original "$RUN" --out "$RUN/fresh" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --finder "$FINDER" --resist "$RESIST" || break
done
```

Use these independent checks only after all the new batches have been graded.

```sh
python3 -B -u tools/review_dupre_advanced_preferences.py --godot "$GODOT" --book "$BSCREEN" --build "$TRIAL" --source "$RUN/fresh" --out "$RUN/fresh/preferences" --series roster regular games mirrors
python3 -B -u tools/review_dupre_advanced_forecasts.py --godot "$GODOT" --root "$RUN/fresh" --out "$RUN/fresh/forecast" --series regular games mirrors
python3 -B -u tools/review_dupre_advanced_unfinished.py --godot "$GODOT" --finder "$FINDER" --resist "$RESIST" --table "$ETABLE" --root "$RUN/fresh" --out "$RUN/fresh/unfinished" --series regular games mirrors
```

If the primary move and every answer match, the two one-move opening tests can still have different ending boards. Check the White flag immediately after White plays. Immediately after Black replies, check for one fewer turn left on White's cooldown, bounded at zero. Compare other fields exactly. Require identical final positions for longer identical games.

The [first difference check](../../tools/review_dupre_reset_changes.py) needs both graded runs. For positions where both the work limit and the board changed, replay both search engines' original inputs at each observed work limit, using the player assigned to that decision. The program may also be run separately on a single completed panel with `--series games`.

```sh
python3 -B -u tools/review_dupre_reset_changes.py --godot "$GODOT" --root "$RUN" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL"
```

To check [short forced wins](advanced.md#3d3n5e--did-either-player-miss-a-short-win), use the matching archived game grades and their original raw inputs. A new playthrough needs its own grading record. The optional `scan` stage measures the work. The `review` stage checks immediate verdicts and longer wins plus the questions before and after them. Use `complete` to verify every available defense as well. Keep the two schedules separate. Repeating an interrupted check reuses completed blocks with the same referee and questions.

```sh
python3 -B -u tools/review_dupre_advanced_chances.py complete --godot "$GODOT" --root "$RUN" --finder "$FINDER" --resist "$RESIST" --out "$RUN/chances" --series regular quiet games mirrors
python3 -B -u tools/review_dupre_advanced_chances.py complete --godot "$GODOT" --root "$RUN/fresh" --reset --finder "$FINDER" --resist "$RESIST" --out "$RUN/fresh/chances" --series regular games mirrors
```

The [ordering experiment](../../tools/dupre_engine/advanced/ordering.json) uses only the canonical archived observations. It replays those observations on the measured build. It does not substitute new deadline counts from a different machine. The five runs can share a cache, keyed by the binary and the entire request. The last command compares every result at matching work, replays candidate lines and checks the submitted moves from the original studies.

```sh
for arm in exact standard previous contenders effort
do
  python3 -B tools/probe_dupre_advanced_order.py --build "$TRIAL" --out "$RUN/order" --arm "$arm"
done
python3 -B tools/check_dupre_advanced_order.py --godot "$GODOT" --build "$TRIAL" --out "$RUN/order"
```

After grading the games, run the [three-action comparison](../../tools/dupre_engine/advanced/forecasts.json). The rehearsal on the 14 return positions uses self-play and stays out of the duel results.

```sh
python3 -B tools/review_dupre_advanced_forecasts.py --godot "$GODOT" --root "$RUN" --out "$RUN/forecast" --series returns games mirrors regular quiet
```

For the [cap review](../../tools/dupre_engine/advanced/unfinished.json), keep all official results intact. The four-action test uses only the final board of a game still running. The separate return series ends at 20 actions.

```sh
python3 -B tools/review_dupre_advanced_unfinished.py --godot "$GODOT" --finder "$FINDER" --resist "$RESIST" --table "$ETABLE" --root "$RUN" --out "$RUN/unfinished" --series returns games mirrors regular quiet
```

To test [ways out of a closing repetition](../../tools/dupre_engine/advanced/exits.json), use the same graded matches and the diagnostic binary from the frozen build. This independent search has no clock. It reuses a completed analysis only if the executable and entire request match.

```sh
python3 -B tools/review_dupre_advanced_exits.py --godot "$GODOT" --root "$RUN" --build "$TRIAL" --out "$RUN/exits" --series returns games mirrors regular quiet
```

For the [cost of a single confirmation](../../tools/dupre_engine/advanced/exit-probes.json), keep the previous exact comparison folder. The program builds its own command-line diagnostic executable from the archived source. Each rerun checks that the real search and its ordinary tables remain unchanged. The forced ordering uses knowledge from independent full comparisons and cannot play.

```sh
python3 -B tools/probe_dupre_advanced_exits.py --godot "$GODOT" --root "$RUN" --build "$TRIAL" --out "$RUN/exit-probes" --series returns games mirrors regular quiet
```

The [reuse feasibility test](../../tools/dupre_engine/advanced/repeat-reuse.json) builds three temporary command-line drivers. Run the first command after the exit probes. The second command needs a quiet machine and fresh timing destinations. Each driver processes one pair at a time. Read the stored and new work separately.

```sh
python3 -B tools/probe_dupre_advanced_reuse.py --godot "$GODOT" --root "$RUN" --build "$TRIAL" --out "$RUN/reuse-pairs" --series returns mirrors games regular quiet
python3 -B tools/probe_dupre_advanced_reuse.py --godot "$GODOT" --root "$RUN" --build "$TRIAL" --out "$RUN/reuse-pairs" --clock --series returns mirrors games regular quiet
```

The [follow-up study](../../tools/dupre_engine/advanced/exit-consequences.json) needs the previous study's results. Check that the matching `reuse-<series>.json` file is archived before following its proposed alternatives. It requires both preview search programs and the original game histories. This run uses each player's original stopping targets and removes the wall clock.

```sh
python3 -B tools/review_dupre_advanced_consequences.py --godot "$GODOT" --build "$TRIAL" --book "$BSCREEN" --table "$ETABLE" --root "$RUN" --out "$RUN/consequences" --series games mirrors quiet
```

To check [when a defense was still possible](advanced.md#3d3n5b--when-was-it-still-possible-to-hold), finish verifying all four series first. The program checks their archived summaries, defenses and raw inputs. Run `play` on a quiet machine. The independent search happens before play and the outcome check after play.

```sh
for mode in locate play check
do
  python3 -B tools/review_dupre_advanced_saves.py "$mode" --godot "$GODOT" --root "$RUN" --finder "$FINDER" --resist "$RESIST" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" --out "$RUN/saves" || break
done
```

The [Quarterly diagnosis](advanced.md#3d3n5c--why-did-quarterly-lose-with-both-colors) uses the archived quiet match results and the original games. The second command can generate much larger proofs. Keep both independent of any clock trials.

```sh
python3 -B tools/review_dupre_advanced_quarterly.py earlier --godot "$GODOT" --root "$RUN" --build "$TRIAL" --table "$ETABLE" --finder "$FINDER" --resist "$RESIST" --out "$RUN/quarterly"
python3 -B tools/review_dupre_advanced_quarterly.py later --godot "$GODOT" --root "$RUN" --build "$TRIAL" --table "$ETABLE" --finder "$FINDER" --resist "$RESIST" --out "$RUN/quarterly"
```

After archiving the continuation results, verify every actual finish in those branches from both first moves.

```sh
python3 -B tools/review_dupre_advanced_forks.py --godot "$GODOT" --root "$RUN" --finder "$FINDER" --resist "$RESIST" --book "$BSCREEN" --build "$TRIAL" --series games mirrors quiet
```

The [follow-up proof](advanced.md#3d3n6e23--verify-the-attack-and-try-to-hold) uses the main and seed-game forks. Keep its `divisions` directory. The first command saves the attack proofs and a list of responses to check. The second verifies each required defense separately through the game. It can take several hours. Repeat the second command to reuse individually completed checks. A proposed defense earns no credit until the whole set passes.

```sh
python3 -B -u tools/review_dupre_advanced_counterplay.py screen --godot "$GODOT" --root "$RUN" --finder "$FINDER" --resist "$RESIST" --book "$BSCREEN" --build "$TRIAL"
python3 -B -u tools/review_dupre_advanced_counterplay.py review --godot "$GODOT" --root "$RUN" --finder "$FINDER" --resist "$RESIST" --book "$BSCREEN" --build "$TRIAL"
```

The [compact Classic test](advanced.md#3d3n6f--reuse-a-verified-defense) can use [the public positions](../../tools/dupre_engine/classic_proof/boards.json) directly. Only the optional first command needs the raw fork study to confirm the source. Set the engine source to the same historical build as the earlier referee. Use a new scratch folder for a change to the proof procedure. `scan` is optional and never establishes an outcome. Allow time for very large game replays in `review`.

```sh
python3 -B -u tools/dupre_classic_proof.py reproduce --godot "$GODOT" --finder "$FINDER" --resist "$RESIST" --out "$RUN/classic-verify" --root "$RUN" --book "$BSCREEN" --build "$TRIAL"
python3 -B -u tools/dupre_classic_proof.py controls --godot "$GODOT" --finder "$FINDER" --resist "$RESIST" --out "$RUN/classic-verify"
python3 -B -u tools/dupre_classic_proof.py review --godot "$GODOT" --finder "$FINDER" --resist "$RESIST" --out "$RUN/classic-verify"
```

The solver asks the original question first. When the table or certificate is too large, check the children of a one-action game proof separately. In this case the known first attack goes first on both boards. Every earlier result remains available. Keep the four labels separate.

To repeat the change to ordering in the compact proof search, use the same historical engine as above. This experiment expects the verified controls from the compact test.

```sh
python3 -B -u tools/review_dupre_classic_pressure.py --godot "$GODOT" --out "$RUN/pressure"
```

### Test the optional attack search

Use the Advanced source for [this experiment](advanced.md#3d3n7--can-advanced-find-the-long-attack-cheaply). No installation changes. With just the project source, four public positions and synthetic controls, the first two commands build and compare the executables and replay the successful attacks. Use a new scratch directory when changing the code.

```sh
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B -u tools/dupre_forcing.py --godot "$GODOT" --out "$RUN/forcing"
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B -u tools/check_dupre_forcing.py --godot "$GODOT" --out "$RUN/forcing"
```

For the other commands, keep the original arena logs, checked summaries and the corresponding archived receipts. Repeat with the fresh-start logs after grading them. Run the timed pass on a quiet machine. Retain each timed pass in the scratch directory. A repeated invocation checks the stored times.

```sh
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B -u tools/review_dupre_forcing.py --godot "$GODOT" --out "$RUN/forcing" --root "$RUN" --series mirrors games regular quiet
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B -u tools/time_dupre_forcing.py prepare --godot "$GODOT" --out "$RUN/forcing" --root "$RUN"
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B -u tools/time_dupre_forcing.py time --godot "$GODOT" --out "$RUN/forcing"
DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B -u tools/review_dupre_forcing.py --godot "$GODOT" --out "$RUN/forcing" --root "$RUN/fresh" --reset --series regular games mirrors
```

The [two queen moves](advanced.md#3d3n7c--was-the-queen-move-also-winning) require the original Classic game logs and checked attack study. Return to the same historical source as the compact test for these commands. The first command also uses the output of the earlier pressure experiment. Archive the checked loop result before the final review. Give the `play` command an otherwise idle machine.

```sh
python3 -B -u tools/dupre_classic_pawns.py --godot "$GODOT" --finder "$FINDER" --resist "$RESIST" --out "$RUN/pawns"
python3 -B -u tools/review_dupre_forcing_loop.py --godot "$GODOT" --root "$RUN" --out "$RUN/pawns"
for mode in prepare play check
do
  python3 -B -u tools/time_dupre_forcing_loop.py "$mode" --godot "$GODOT" --root "$RUN" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" || break
done
```

### Recheck the Classic puzzle

The [example checker](../../tools/check_dupre_advanced_example.py) compares all 87 played actions to the archived duel and replays the two winning certificates against the actual game boards. It opens the study through Advanced, validates every transition, executes the last seven actions through the animated model and forks from the original puzzle position. The call above uses the installed preview. To test whether a shorter win was possible, add the independent proof finder and a new result folder. Keep the historical source override set as above.

```sh
python3 -B tools/check_dupre_advanced_example.py --godot "$GODOT" --package "$APKG" --finder "$FINDER" --resist "$RESIST" --out "$RUN/example"
```

The [eleven-action study](advanced-play.md#try-the-eleven-action-puzzle) needs the installed preview. Its [checker](../../tools/check_dupre_forcing_example.py) reconstructs a longest branch of the archived strategy and tests both starting forks through the real record panel. Use `--rebuild "$RUN"` with the Advanced source override to compare with the original match position and a fresh native proposal.

```sh
python3 -B tools/check_dupre_forcing_example.py --godot "$GODOT"
```

### Plan both placements after a capture

Use the compiled Advanced rules for this entire [response study](advanced.md#3d3n7d--a-three-action-win-missed-at-depth-seven). The two earlier versions of the defense solver have different source identities. Keep the original finder for historical results. For this test, use the finder from the attack comparison and build a matching resistance program once in a new directory.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/build_dupre_resistance.py --finder "$RUN/forcing/general" --out "$RUN/forcing/resistance"
  python3 -B -u tools/check_dupre_forcing_raise.py --godot "$GODOT" --out "$RUN/forcing" --finder "$RUN/forcing/general" --resist "$RUN/forcing/resistance"
  python3 -B -u tools/check_dupre_conditional.py --godot "$GODOT" --out "$RUN/conditional"
  python3 -B -u tools/review_dupre_conditional.py --godot "$GODOT" --out "$RUN/conditional" --root "$RUN" --series single games quiet mirrors regular
  python3 -B -u tools/review_dupre_conditional.py --godot "$GODOT" --out "$RUN/conditional" --root "$RUN/fresh" --reset --series regular games mirrors
)
```

The [first check](../../tools/check_dupre_forcing_raise.py) verifies the 20 placement pairs in each orientation, including the actual controller's answers. The [second](../../tools/check_dupre_conditional.py) builds the separate worker, compares instrumented and optimized searches and exercises automatic play, manual play and cancellation. The [review](../../tools/review_dupre_conditional.py) uses the resulting checked version, two single-owner controls and the graded public inputs. The controller receives the opponent's placement only when the game requests it. No installer or launcher uses this trial.

Recheck the [playable Necromancer study](advanced-play.md#try-the-necromancer-study) with `python3 -B tools/check_dupre_necromancer_example.py --godot "$GODOT"`. The checker verifies the saved strategy from the public position, compares moves and choices with the recorded controller experiment, plays the three turns in the installed sandbox and forks before and after the first action. Add `--rebuild "$RUN"` for a fresh proposal from the compiled search.

### Check the Cannon and Quarterly deadlines

The [branch solver](../../tools/dupre_branch_proof.py) uses the original public boards, the same Godot referee and the compiled resistance solver from the experiment above. Run the short controls first. Compare the generated `branch-controls.json` with the archive before using the longer checks. Each long verification is saved separately. Only a complete strategy replayed by the game can establish either outcome. The [second Quarterly pass](../../tools/check_dupre_deep_branches.py) requires the same controls and both archived Quarterly forecasts. The nine-ply move affects only the order in which replies are tried.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  for series in controls cannon quarterly
  do
    python3 -B -u tools/check_dupre_branches.py "$series" --godot "$GODOT" --out "$RUN/branches" --root "$RUN" --finder "$RUN/forcing/general" --resist "$RUN/forcing/resistance" || exit
  done
  python3 -B -u tools/check_dupre_deep_branches.py --godot "$GODOT" --out "$RUN/deep" --root "$RUN"
)
python3 -B tools/check_dupre_cannon_example.py --godot "$GODOT"
```

The [Cannon puzzle](advanced-play.md#try-the-cannon-pursuit) uses the complete attack proof from the original optional search, including every opposing first move. For a fresh proposal use `--rebuild "$RUN"` with the Advanced source override. The example can pass without the separate calculation of whether White could hold for eight.

### Recheck an attack after the opponent moves

Use the [experimental worker](../../tools/build_dupre_continuation.py) in its own scratch folder. The first study needs the original four series and their optional attack reports. Run the live test alone for timing. The short version takes `--smoke` and does not write a timing report. For the last study, first verify the reset series and check the corresponding reset attack records. The scratch controller is never installed.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/build_dupre_continuation.py --godot "$GODOT" --out "$RUN/continuation"
  python3 -B -u tools/check_dupre_continuation.py --godot "$GODOT" --out "$RUN/continuation" --root "$RUN" --series mirrors games regular quiet
  python3 -B -u tools/time_dupre_continuation.py --godot "$GODOT" --out "$RUN/continuation" --root "$RUN"
  python3 -B -u tools/check_dupre_continuation.py --godot "$GODOT" --out "$RUN/continuation" --root "$RUN" --series reset-regular reset-games reset-mirrors
)
```

### Play the promotion and the response

The [executable responses trial](../../tools/check_dupre_executable.py) uses the same four panels and the promotion controls from the engine baseline. It checks every newly covered strategy with [the game referee](../../tools/dupre_engine/forcing/routed.gd). It then restarts the player on all later turns. The [controller test](../../tools/time_dupre_executable.py) first reconstructs distinct questions and submits the normal CPU answer without seeing the expected response. For the clocks, supply only opposing choices on a longest line. The four synthetic promotion controls also receive a proposed continuation to verify. Keep them separate from wins discovered during normal play.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/build_dupre_executable.py --godot "$GODOT" --out "$RUN/executable"
  python3 -B -u tools/check_dupre_executable.py --godot "$GODOT" --out "$RUN/executable" --root "$RUN" --master "$LMASTER" --series controls games regular mirrors quiet
  for mode in placements clock
  do
    python3 -B -u tools/time_dupre_executable.py --godot "$GODOT" --out "$RUN/executable" --series controls games regular mirrors quiet --mode "$mode" || exit
  done
)
```

For the reset games repeat the check with `--series reset-games reset-regular reset-mirrors`. Use those series for both controller tests and add `--label reset`. A scratch build can run `--mode smoke --series controls` before the long verification. Keep the clock tests isolated.

### Challenge the forecast

The [forecast check](../../tools/check_dupre_guided.py) requires the graded rows and their game records. Its reference is the move in the submitted forecast. Only the independent referee can use the expected results. It does not need a runtime installation.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/check_dupre_guided.py --godot "$GODOT" --root "$RUN" --out "$RUN/guided" --series games regular quiet mirrors
  python3 -B -u tools/check_dupre_guided.py --godot "$GODOT" --root "$RUN" --out "$RUN/guided" --series reset-games reset-regular reset-mirrors
)
```

### Test grouped continuations and defensive placements

Keep the [packet study](../../tools/check_dupre_packets.py) separate from the installation. It uses the results of both the forecast and response experiments above. Check the native drivers and regenerate each changed continuation. The [defensive test](../../tools/check_dupre_forecast_responses.py) needs the branch solver under `$RUN/branches`. Verify both outputs against the files under `tools/dupre_engine/forcing` before running the real controller. Use `--smoke` in place of `--play` for a short check. Do the clock runs separately on an idle machine.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/build_dupre_packets.py --godot "$GODOT" --out "$RUN/packets"
  python3 -B -u tools/check_dupre_packets.py --godot "$GODOT" --out "$RUN/packets" --root "$RUN" --series games mirrors regular quiet
  python3 -B -u tools/check_dupre_forecast_responses.py --godot "$GODOT" --root "$RUN"
  python3 -B -u tools/check_dupre_packets.py --godot "$GODOT" --out "$RUN/packets" --root "$RUN" --play
  python3 -B -u tools/check_dupre_forecast_responses.py --godot "$GODOT" --root "$RUN" --play
)
```

For the reset games repeat the packet check with `--series reset-games reset-regular reset-mirrors` after the corresponding response checks. The Slime and Necromancer controller examples use the original games.

To [replay the alternative at action 49](../../tools/check_dupre_spoiler_example.py) from the project root, run `python3 -B tools/check_dupre_spoiler_example.py --godot "$GODOT"`. This verifies all 40 replies, plays the annotated line in Advanced and forks it from both sides. Add `--rebuild "$RUN"` with `DUPRE_ENGINE_SOURCE="$TRIAL/src"` to compare against a fresh solution from the original game.

### Test movement grants inside a forecast

Start with the [guided results](../../tools/dupre_engine/forcing/guided.json) for the same groups. The protocol includes the six submissions excluded by the earlier test. An alternative accepted because two moves share the same board diagram receives its own full game replay. The player can use it only within the remaining deadline.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/check_dupre_guided_grants.py --godot "$GODOT" --root "$RUN" --out "$RUN/granted" --series quiet regular games mirrors
  python3 -B -u tools/check_dupre_guided_grants.py --godot "$GODOT" --root "$RUN" --out "$RUN/granted" --series reset-games reset-regular reset-mirrors
  python3 -B tools/check_dupre_quarterly_example.py --godot "$GODOT"
)
```

To repeat the [grant numbering regression](../../tools/check_dupre_grant_transport.py) run `DUPRE_ENGINE_SOURCE="$TRIAL/src" python3 -B tools/check_dupre_grant_transport.py --godot "$GODOT" --root "$RUN" --out "$RUN/granted"`. It recovers the original attack from the regular games and shifts one side's insertion order at a time. Keep the independent game replay in the actual legal order.

The [Quarterly example](../../tools/check_dupre_quarterly_example.py) can run independently with its checked proof. Add `--rebuild "$RUN"` to use the original game, compare its seven predicted moves and run a new search from each of six positions, including all four grants. Both modes replay the finish and fork the study in the installed sandbox.

### Compare move order and try a single tactical budget

The [move order experiment](../../tools/check_dupre_ordered_forecast.py) needs the reviewed grant searches. Verify each `grants-*.json` against the corresponding file under `tools/dupre_engine/forcing`. Repeat this check for `ordered-*.json` before exercising the grants. The [controller check](../../tools/check_dupre_ordered_execution.py) supplies a prior certificate. The [combined trial](../../tools/time_dupre_tactical_trial.py) starts with no certificate. Run only one clock experiment at a time.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/check_dupre_ordered_forecast.py --godot "$GODOT" --root "$RUN" --prior "$RUN/granted" --out "$RUN/ordered" --series quiet regular games mirrors
  python3 -B -u tools/check_dupre_ordered_execution.py --godot "$GODOT" --root "$RUN" --out "$RUN/ordered" --series quiet regular games mirrors
  python3 -B -u tools/build_dupre_tactical_trial.py --godot "$GODOT" --out "$RUN/tactical"
  for mode in verify play grade
  do
    python3 -B -u tools/time_dupre_tactical_trial.py "$mode" --godot "$GODOT" --root "$RUN" --prior "$RUN/granted" --out "$RUN/tactical" || exit
  done
)
```

For the second set use `--series reset-games reset-regular reset-mirrors` in the first two commands, adding `--label reset` on the execution check. Reuse the compiled worker and add `--reset` to the last command in all three modes. The first set includes the five additional attack controls.

### Check the match report

[Open the match report](advanced-matches.html) locally. Keep it beside the project tree so it can load [its data](../../tools/dupre_engine/advanced/matches.js). The [report builder](../../tools/dupre_advanced_results.py) checks the compact records against the graded match results. Give it the measured run as well to verify the per-action records from which they were generated. To rebuild in a new file add `--data "$RUN/rebuilt.js"`. For only the original four panels, add `--historical` and use a separate file.

```sh
python3 -B tools/dupre_advanced_results.py
python3 -B tools/dupre_advanced_results.py --from-run "$RUN"
```

## Reviewing an Advanced recording

Use only explicitly released development files. Keep reserved games separate. In a fresh directory, generate questions before reading comments. The first command checks the version and exports all unique public positions where this preview made a decision. Multiple exports of one recording can be passed together. It rejects conflicting histories. An export from a different preview needs its own release review.

The second command rebuilds the pinned diagnostic program from the small source archive. Supply `--driver "$TRIAL/engine/checks"` to reuse a verified build. Both commands use the current release. The program reads the blind questions only, one position per process with no time limit or advice. If interrupted, repeat the analysis command in the same directory. It checks the identity and contents of each completed search before reusing it.

```sh
REVIEW="$(mktemp -d)/recording"
python3 -B tools/review_dupre_advanced_records.py --out "$REVIEW" "$REPORT"
python3 -B tools/analyze_dupre_advanced_records.py --godot "$GODOT" --out "$REVIEW"
```

Inspect `first-pass.json` before revealing any notes. It contains the legal line, the prompt choices assumed during its first move and the result of the immediate reply check for each case. The game replays forecasts and verifies short proofs. A lookup has to reproduce the full archived Classic array. The same evaluator can share the original mistake. Compare legal alternatives, credible responses and longer outcomes before drawing conclusions.

Then supply the same original files for the comparison.

```sh
python3 -B tools/review_dupre_advanced_records.py --out "$REVIEW" --reveal "$REPORT"
python3 -B tools/analyze_dupre_advanced_records.py --out "$REVIEW" --index
python3 -B tools/analyze_dupre_advanced_records.py --godot "$GODOT" --out "$REVIEW" --replay "$REPORT"
```

`differences.json` links every actual decision to its question. A different route, a different choice by the actor and a different response from the opponent are separate findings. These identify positions for investigation. Book approval, repetition history and different depths can each explain a disagreement. `played.json` retains the submitted choices. Flags locate frames. The [evidence policy](../../AI_ROADMAP.md#which-evidence-counts) applies to every source.

`replay.json` checks the complete game against the current rules. It uses the original private streams only during replay after reveal. It includes actions by both sides, board edits, standalone passes, every prompt owner and the settled position following each turn. Inspect any turn whose `risk.safe` is zero. The opposing side can finish immediately or the player has already lost. A defeat may have been inevitable. Check alternative moves from *before* that turn. Reactions during an opponent’s move can also be decisive. Track edits and switches of controller separately when testing human performance.

### Check both colors

To check a [pair of reports](advanced-play.md#how-to-test-strength), use `"$WHITE" "$BLACK"` together in place of `"$REPORT"` in **each** of the three commands above that takes reports, including the replay. Keep the files unmodified and use a fresh review folder. After the replay run

```sh
python3 -B tools/review_dupre_advanced_pair.py --out "$REVIEW" "$WHITE" "$BLACK"
```

Read `color-swap.json`. Compare actual assignments, seed, start, settings, terminal result and any late or emergency moves. The report keeps extra games, duplicates and partial attempts visible. Identifying the player behind the controls still needs the contributor. Do not infer human skill from this check.

To exercise this whole review with **scripted** moves in a scratch folder, use

```sh
python3 -B tools/check_dupre_advanced_pair.py --godot "$GODOT"
```

The test plays four games. Add `--driver "$TRIAL/engine/checks"` to reuse a verified build and `--out "$RUN/controller-pair"` to preserve the generated examples in a new directory. Keep them out of the game collection.

## Compare finishes against the same defender

After building the combined trial, use the original regular, main, developed and Classic match folders, their confirmed attacks and their guided forecasts. The [conversion check](../../tools/check_dupre_conversions.py) validates each original position and both controllers. It needs the paired Openings worker from the original games. Run the play stage with the machine free.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  for mode in smoke play grade
  do
    python3 -B -u tools/check_dupre_conversions.py "$mode" --godot "$GODOT" \
      --root "$RUN" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" \
      --package "$APKG" --lab "$RUN/tactical" || exit
  done
)
```

Inspect `conversion/conversion-checked.json` inside the tactical build. Compare the two players on each fork before counting gains or regressions. A later proof can promise a win beyond the end of the test. Keep those promises separate from a missed deadline.

## Test a larger soft goal on Maximum

The [last hit point comparison](../../tools/check_dupre_last_point.py) needs all four original match panels. The pilot checks the two Quarterly positions. Run `play` without other loads, then grade the ordinary searches and changed successor boards. Use the earlier engine source for historical checks as in the original match tests.

```sh
(
  export DUPRE_ENGINE_SOURCE="$FSAVED"
  for mode in smoke play grade
  do
    python3 -B -u tools/check_dupre_last_point.py "$mode" --godot "$GODOT" \
      --root "$RUN" --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" \
      --package "$APKG" --finder "$FINDER" --resist "$RESIST" || exit
  done
)
```

Add `--reset` to the last two commands after grading the reset games. The results are under `last-point/original` and `last-point/reset`. Each attempt uses the regular Advanced worker. A copy of the controller has a larger soft target for the trial arm. The game and installed controllers stay unchanged.

## Check for a loss after the predicted reply

The [refutation search](../../tools/check_dupre_refutations.py) uses the original Maximum decisions and a separate command-line build. It needs the original match grades, and the reset grades for the second command. It can run before the last hit point clocks.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/check_dupre_refutations.py --godot "$GODOT" --root "$RUN" --out "$RUN/refutations"
  python3 -B -u tools/check_dupre_refutations.py --godot "$GODOT" --root "$RUN" --out "$RUN/refutations" --reset
)
```

Keep the independent verification cost apart from the work to discover the attack. The game can leave a prompt for either player. Inspect any commitments on the first move before interpreting a forced win from the resulting board.

## Check how Dupré responds to a refutation

The [defense tests](advanced.md#3d3n7q--find-a-different-move-after-a-refutation) require the same release build, original match reports and archived deep proofs. For a new run, first run the deep branch test and the original refutation test above. The first command below reuses the deep solver. Allow several hours to verify all the legal continuations. A repeated run can use the stored receipts under `defenders`. A restricted diagnostic with `--only e2h5` produces no complete report.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/check_dupre_quarterly_defense.py \
    --godot "$GODOT" --root "$RUN" --build "$TRIAL" || exit
  python3 -B -u tools/check_dupre_deflection.py \
    --godot "$GODOT" --root "$RUN" --build "$TRIAL" --out "$RUN/deflect" || exit
  for mode in play grade
  do
    python3 -B -u tools/time_dupre_deflection.py "$mode" \
      --godot "$GODOT" --root "$RUN" --book "$BSCREEN" --build "$TRIAL" \
      --package "$APKG" --table "$ETABLE" --out "$RUN/deflect" || exit
    python3 -B -u tools/check_dupre_defense_games.py "$mode" \
      --godot "$GODOT" --root "$RUN" --book "$BSCREEN" --build "$TRIAL" \
      --package "$APKG" --table "$ETABLE" --out "$RUN/defense-games" || exit
  done
)
```

The paired clock test uses the installed controller and replaces only the native library in a temporary copy. Repeat `time_dupre_deflection.py` with `--reset` for the fresh series. The six defense forks in `check_dupre_defense_games.py` belong only to the original developed games. They use the ordinary Advanced worker for all subsequent defenses.

## Recheck the defense on Quarterly 65

With the Advanced preview installed, the first command verifies the stored branches using Godot, checks the annotated recording and tests resuming at five different points. It needs no saved tournament directory. To reproduce how the independent choice was found, run the second block after the original deep branches, response to a refutation and complete defense comparison. Run it against the same release build.

```sh
python3 -B tools/check_dupre_quarterly_hold_example.py --godot "$GODOT"
```

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B -u tools/check_dupre_quarterly_hold_example.py --godot "$GODOT" \
    --root "$RUN" --build "$TRIAL" --prepare || exit
  python3 -B -u tools/check_dupre_quarterly_hold_example.py --godot "$GODOT" \
    --root "$RUN" --build "$TRIAL" || exit
)
```

The preparation step plays each line, solves the eight shorter questions and replays the proofs. The second command checks the new decision and the stored evidence against the game, then opens the study with the actual sandbox controls.

## Measure the cost of looking for tactics

Use a separate quiet interval for the first command below. Each eligible turn incurs its original work even when the same position occurred earlier. The second command checks all positive results plus a fixed sample using the instrumented executable and replays the proofs in the game. Run both again with `--reset --series regular games mirrors` in place of the original series list.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  for mode in time grade
  do
    python3 -B -u tools/review_dupre_reach.py "$mode" --godot "$GODOT" \
      --root "$RUN" --out "$RUN/reach" --series quiet regular games mirrors || exit
  done
)
```

Keep the complete receipts under `reach`. Final reports contain checksums and every winning case. Compare stage costs inside one search. Whole-game pacing and sustained phone performance require separate checks.

## Check the clock after a proved loss

After the ordinary paired defense test, repeat `time_dupre_deflection.py` with `--after-proof serial`. Use `--after-proof shared` during other rule checks for a stress test. Use each label for both play and grade. These tests use the original games only. In these two exercises the control is the capped defense worker, the trial allows more time after proof and both use the ordinary Advanced controller. The machine’s competing workload is variable.

## Check a finish that needs extra turns

After the 7n paired games, keep the checked conversion report and original trial directory. For the one case with a longer proof, give both players the new allowance and check whether each game repeated its earlier moves.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  for mode in play grade
  do
    python3 -B -u tools/check_dupre_later_finish.py "$mode" --godot "$GODOT" --root "$RUN" \
      --book "$BSCREEN" --table "$ETABLE" --build "$TRIAL" --package "$APKG" \
      --lab "$RUN/tactical2" || exit
  done
)
```

## Check a win before deepening

Keep the 7m build available as the control. The new checks include an expired proof, cancellation at two points and resuming the ordinary search. Only the native diagnostic executable accepts the fault controls. Reserve a quiet interval for the paired play step. Run play and grade again with `--reset` for the new positions. Keep the results separate.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  python3 -B tools/build_dupre_early_attack.py --godot "$GODOT" --out "$RUN/early" || exit
  for mode in controls play grade
  do
    python3 -B -u tools/time_dupre_early_attack.py "$mode" --godot "$GODOT" --root "$RUN" \
      --build "$TRIAL" --table "$ETABLE" --lab "$RUN/tactical2" --out "$RUN/early" || exit
  done
)
```

Grading replays the ordinary moves with the existing verifier. For a new win, it reproduces the completed comparison in the release engine with the recorded work limit. The game then checks the entire winning tree.

## Follow the defense through action 120

After checking the 12 short games in 7q.3, play them again changing just the action limit. Include a new review of the replies at both paces.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  for mode in play grade
  do
    python3 -B -u tools/check_dupre_defense_distance.py "$mode" --godot "$GODOT" \
      --root "$RUN" --build "$TRIAL" --table "$ETABLE" --book "$BSCREEN" --package "$APKG" || exit
  done
)
```

## Play other attacks after the early check

Run after 7b and the 7s controls. Use `select` to inspect the number of forks without starting a game. Add `--reset` to all three calls to run the separate sample. The program checks for duplicate boards and preserves which player originally had the attack.

```sh
(
  export DUPRE_ENGINE_SOURCE="$TRIAL/src"
  for mode in select play grade
  do
    python3 -B -u tools/check_dupre_finish_pairs.py "$mode" --godot "$GODOT" \
      --root "$RUN" --build "$TRIAL" --table "$ETABLE" --book "$BSCREEN" \
      --package "$APKG" --lab "$RUN/early" || exit
  done
)
```

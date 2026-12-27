# Dupré • The Openings preview

[Roadmap](../../AI_ROADMAP.md) · [Session results](session-2026-12-22.md) · [Opening experiments](repertoire.md) · [Earlier eight-king Lab](lab.md)

Use [Advanced](advanced-play.md) for the current desktop trial. Keep this release as the seven-ply comparison, including its original pace settings and screened opening decisions.

## 3d.3i.4 · Desktop pilot

On the Intel development Mac, double-click **[Play Dupre Openings.command](../../Play%20Dupre%20Openings.command)** in the project folder. Look for **DUPRÉ LAB · OPENINGS**. Press **P** for White against Black on Auto in a Classic mirror.

- To play Black, flip the two **AI Sides** switches. Set White's **Army Brains** entry to **Dupré · Maximum** for the longest search. **Dupré · Balanced** can finish expensive decisions earlier. Both use a seven-second budget and search up to seven primary decisions. They have no Elo rating.
- For a comparison without opening advice, select **Maximum · no book** or **Balanced · no book**. Each side has its own setting. The plain **Dupre** entry runs the regular game opponent.
- To change armies, choose the two reset selectors while in Edit and press **R**, then **P**. Mix any of Classic, Cannon, Necromancer, Arakne, Quarterly Initiative, Slime, Wraith and Minotaur. For other pairings the panel identifies regular Dupré.
- Leave the die beside **AI Seed** enabled to vary the opening with a new game. Enter a seed to repeat the family draw. Opponent moves, time and available tactics can still change the line.
- Use **Off** to cancel a search. A pending choice may need your answer. In **Record / Replay**, flag turns as you go, add comments and save one recording at the end. When comparing builds keep the original export. Each move identifies the actual player and its pace.

**Reading the panel.** “Book” and a family name mean the player verified the suggested move and took it early. The record keeps the five or six plies it checked in a separate field. A normal search displays the number of completed plies, even if it happened to agree with the book. The search can refuse a move or leave the family. One player can use up to seven accepted moves from a single family. An **Emergency move** uses a legal reserve if the controller cannot deliver a usable answer. The campaign, regular sandbox and older launchers remain separate.

**What to watch for.** Does the opening adapt to a surprise? Look for a wasted tempo, a premature queen attack, a good sacrifice, or a missed chance to punish one. A turn number and a reason are enough. Record both colors and uneventful games as well as memorable ones. Preserve the games intended for a blind test separately from development examples.

## 3d.3i.4a–b · What passed

[Release](../../tools/dupre_engine/opening-lab/release.json) `a6c96608e78f` combines [planning and grant search](combined-search.md) with the [screened repertoire](repertoire.md). Compared with [Lab](lab.md), the book can vary openings, a new search handles tactical movement grants, and a larger margin leaves time to deliver the chosen move. This build keeps the original quiet ordering. The [two changes to rook play](development.md) remain separate experiments.

| Through primary commit on this Intel Mac | [Headless](../../tools/dupre_engine/opening-lab/headless.json) | [In a window](../../tools/dupre_engine/opening-lab/window.json) |
|---|---:|---:|
| Within seven seconds, normal experimental decisions | 64/64 | 64/64 |
| Median / 95th percentile / maximum | 56 / 838 / 2,051 ms | 97 / 1,156 / 5,443 ms |
| Median / maximum on 32 opening turns | 133 / 2,051 ms | 197 / 5,443 ms |
| Median / maximum for 20 verified shortcuts | 80 / 421 ms | 143 / 532 ms |
| Completed seven plies among 44 full searches | 24 | 24 |
| Observed frame gaps over 50 ms during the 64 decisions | 0 of 1,842 | 3 of 1,420 |
| Two unsupported positions, regular player | 7.011–7.013 s | 7.016–7.021 s |

The tests use selected positions, with short win proofs and deliberate stress cases. They exclude animation. The slowest rendered decision came in the Classic mirror. The longest measured rendered frame gap was 57.5 ms. A game lasting an hour on a phone or a laptop under load can behave differently. The count of 64 excludes manual controls, the two handoffs to regular Dupré and three fault tests. The forced expiry needed an emergency move. With zero work the worker returned its unverified reserve. After an artificial stall the controller kept a completed worker answer.

Both sessions checked 112 actions through the game, including manual play and prompts, 67 worker decisions or fault responses, and 337 forecast lines containing 1,294 commands. They included a win checked against 23 replies. A grant chose rook. All eight mirrored starts, mixed matchups, both human colors, promotions, forced passes, reaction ownership and recorded player labels passed. Eleven [damaged copies](../../tools/dupre_engine/opening-lab/invalid.json) disabled all four experimental menu entries while retaining the regular player.

**Manual controls have their own clock evidence.** A strict equality check flagged two variations. In both Wraith 43 trials White played Qf7 at seven plies headless and six plies in a window. In the held Fork 14 trial Black played Qc7 after six full plies and a better exact comparison in the unfinished seventh on both runs. The [work-limit replays](../../tools/dupre_engine/opening-lab/limits.json) reproduced all six choices at the same depths. Completed searches matched through their common horizon. Godot verified another 13 forecasts and 50 commands. The command count is exact. The extra node visible on some reproductions occurs when the work guard fires at the next command after the last clock check. We make no attribution to focus.

[Source reconstruction and launch checks](../../tools/dupre_engine/opening-lab/verified.json) passed headless and in a window. The tested package matched the reconstruction byte for byte. We still need complete paired games, independent human evidence and sustained device measurements before considering campaign use.

## Install and verify

The launcher selects only the tested directory in `.cache/dupre_openings`. This is a local development preview for the qualifying Intel Mac. The executable, rules, book data, native worker, scripts and other inputs have to match the release. An incompatible package can leave regular Dupré available while disabling the experimental entries. Check the heading before recording a game. The [earlier Lab](lab.md) remains installed for comparison. The no-book setting in Openings keeps the new planner. Use that setting to isolate the book.

From the project root, set `GODOT` to the same Godot 4.5.2 executable. With the [build dependencies](../../tools/dupre_engine/README.md), the installer can restore a missing package from the archived sources. It verifies any existing copy without overwriting it.

```sh
python3 -B tools/install_dupre_openings.py --godot "$GODOT"
python3 -B tools/install_dupre_openings.py --godot "$GODOT" --verify-only --window
PYTHONPATH=tools python3 -B -m unittest test_dupre_openings
```

### Reproduce the review

Use a fresh external directory in `work` and a quiet machine for timing. Rebuild the [baseline](engine.md#reproduce) into `SB`. Restore the combined revision from that baseline, then recreate the screened worker. The commands with `--render` open several Godot windows and check the actual choices, forecasts, controls and recorded player labels. Keep each run's files together. Timings and screenshot hashes can differ. The [qualification tool](../../tools/qualify_dupre_openings.py) reads the archived evidence. Use its `compare_runs` function for fresh results without replacing any archive.

```sh
export PYTHONPATH="$PWD/tools"
work="$(mktemp -d)"
SB="$work/base"
BSCREEN="$work/screen"
BPKG="$work/build"
BBROKEN="$work/invalid"
BSCENE="$work/headless"
BSCHECK="$work/first"
BWINDOW="$work/window"
BWCHECK="$work/second"
python3 -B tools/dupre_engine_baseline.py --godot "$GODOT" --out "$SB"
python3 -B tools/dupre_engine_snapshot.py --baseline "$SB" --revision combined --out "$work/source"
python3 -B tools/build_dupre_book.py --godot "$GODOT" --parent "$work/source" --out "$BSCREEN"
BPACKAGE="$(python3 -B -u tools/dupre_opening_package.py --godot "$GODOT" --book "$BSCREEN" --out "$BPKG" | tail -n 1)"
python3 -B -u tools/check_dupre_opening_package.py --godot "$GODOT" --package "$BPACKAGE" --out "$BBROKEN"
python3 -B -u tools/dupre_opening_scene.py --godot "$GODOT" --baseline "$SB" --package "$BPACKAGE" --out "$BSCENE"
python3 -B -u tools/check_dupre_opening_scene.py --godot "$GODOT" --baseline "$SB" --package "$BPACKAGE" --book "$BSCREEN" --root "$BSCENE" --out "$BSCHECK"
python3 -B -u tools/dupre_opening_scene.py --godot "$GODOT" --baseline "$SB" --package "$BPACKAGE" --out "$BWINDOW" --render
python3 -B -u tools/check_dupre_opening_scene.py --godot "$GODOT" --baseline "$SB" --package "$BPACKAGE" --book "$BSCREEN" --root "$BWINDOW" --out "$BWCHECK" --render
python3 -B -u tools/check_dupre_opening_limits.py --godot "$GODOT" --book "$BSCREEN" --headless "$BSCENE" --window "$BWINDOW" --out "$work/controls"
python3 -B - "$BSCHECK/headless.json" "$BWCHECK/window.json" "$BBROKEN/invalid-checked.json" "$BPACKAGE" "$work/controls/limits.json" <<'PY'
import sys
from pathlib import Path
from dupre_supplement import read
from qualify_dupre_openings import compare_runs
a,b,broken,package,limits = map(Path,sys.argv[1:])
print(compare_runs(read(a),read(b),read(broken),package.name,read(limits)))
PY
```

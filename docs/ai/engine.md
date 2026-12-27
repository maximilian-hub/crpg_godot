# Dupré • A build we can extend

[Roadmap](../../AI_ROADMAP.md) · [Session comparison](session-2026-12-22.md) · [Native player](../../tools/dupre_engine/README.md) · 23 December 2026

## 3d.3f.5 · One editable engine

The previous work explored independent changes by applying patches to an isolated copy of the old prototype. Useful for testing one idea, this became cumbersome for development. The [native player](../../tools/dupre_engine/src) now builds directly. Its twenty source files include the simulation, search, test drivers and the desktop worker. Each king uses the same search. Changes to a king's rules must still match the pure core. Regular Dupré and the installed preview are separate.

The [comparison tool](../../tools/dupre_engine_baseline.py) independently reconstructs the final pacing experiment and checks every source checkpoint. On the original Intel Mac and compiler, the standalone build reproduced the same command-line executable and desktop library byte for byte. All 193 five-ply requests and 51 longer requests per profile reproduced their previous responses, including unsupported inputs. The [build record](../../tools/dupre_engine/baseline.json) pins compiler, library, flags and source hashes. Binary identity is a check on this toolchain. Cross-platform comparisons should use legal actions, scores, results and work.

## 3d.3f.6 · Recover the forced-pass turns

A king with no legal action still advances timers and delayed attacks. If a mortar lands while the game is passing automatically, a player can get a choice before the pass is finished. The old worker could only resume an ordinary turn interrupted at that point. It rejected the whole search. On these positions, the built-in reserve could still play a legal move. The next player also hit the problem.

The [repair](../../tools/dupre_engine/passes/changes.diff) distinguishes four kinds of interruption. A Wraith can pause the turn before the player changes, and a mortar can pause it afterward. Either can happen during the initial action or a forced pass. Each pass has its own acting side. The simulation preserves the queued reactions and checks forced release when resuming. It emits the same completion events as Godot and advances the turn exactly when the core does. No extra search ply for the interruption.

| Check | Result |
|---|---|
| [Rules](../../tools/dupre_engine/passes/rules.json) | 22 positions, 354 transitions, 2,286 events. All 104 Split, 24 Raise Dead and 12 forced release prompts matched. Rejected 184 bad commands and rolled back eight counter overflows. Optimized and address/undefined behavior sanitizer runs matched. |
| Earlier pursuit cases | 30 boards, 4,988 transitions, 35,690 events, including the Wraith continuing to chase the promoted piece. |
| [Search](../../tools/dupre_engine/passes/search.json) | All 186 previously answered requests unchanged at five. Both former refusals answered. All 44 longer answers unchanged at every pace. Godot replayed 14 new forecasts through 56 primary actions. Five positions across three king types remained outside the slice. |
| [Controllers](../../tools/dupre_engine/passes/play.json) | The installed worker needed four emergency moves across both original positions and the following turns. The new worker searched those four decisions at each pace and submitted the same moves and answers. Over the larger check all 66 decisions reached seven plies. No emergencies or late commits. Godot verified 132 distinct lines through 502 primary actions. |

Each profile made 40 subchoices in these 22 decisions. Some used a response policy. This is a reliability improvement, with no win-rate credit. The positions are intentionally small and give no useful speed estimate for ordinary middlegames.

## Reproduce

Use the same Godot 4.5.2 executable and compiler as in the build record for the exact historical comparison. Run from the project root. The [baseline](../../tools/dupre_engine_baseline.py) reconstructs the comparison in a fresh directory. The later engine will include additional kings. Use the [snapshot tool](../../tools/dupre_engine_snapshot.py) and a temporary source directory to test any archived revision in isolation. Leave the working tree intact.

```sh
work="$(mktemp -d)"
python3 -B tools/test_dupre_engine.py
python3 -B tools/dupre_engine_baseline.py --godot "$GODOT" --out "$work/base"
python3 -B tools/dupre_engine_snapshot.py --baseline "$work/base" --revision passes --out "$work/pass-source"
export DUPRE_ENGINE_SOURCE="$work/pass-source"
python3 -B tools/build_dupre_engine.py --out "$work/engine" --drivers checks replay generator --godot "$GODOT"
python3 -B tools/build_dupre_engine.py --out "$work/guard" --drivers replay checks --sanitize
python3 -B tools/dupre_engine_passes.py --godot "$GODOT" --engine "$work/engine" --sanitized "$work/guard" --out "$work/passes"
python3 -B tools/check_dupre_engine_search.py --godot "$GODOT" --baseline "$work/base" --engine "$work/engine" --out "$work/search"
python3 -B tools/check_dupre_pass_play.py --godot "$GODOT" --baseline "$work/base" --engine "$work/engine" --out "$work/play"
unset DUPRE_ENGINE_SOURCE
```

Use the current coverage list with the search check's `--new` argument for a newer build. A changed answer on any previously supported position must be explained and reviewed independently.

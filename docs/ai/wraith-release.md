# Dupré • Seven kings in the desktop preview

[Play guide](desktop-preview.md) · [Roadmap](../../AI_ROADMAP.md) · [Checks](../../tools/dupre_preview/wraith/checks.json) · [Regression tests](../../tools/test_dupre_wraith_release.py) · 22 December 2026

**3d.3e.3d.4 complete · 3d.3e complete for opt-in desktop play**

The [usual launcher](../../Play%20Experimental%20Dupre.command) now opens the locally signed Wraith release on Max’s Intel Mac. It uses the exact [rehearsed package](wraith-package.md), including the shared worker, ordered reactions and verified wins. The release ID starts with `36fed8f51589`. The installed Slime release `13b7a3dfae19` remains available. The ordinary sandbox, live brains, campaign defaults, game rules and saved matches are unchanged.

## What was verified

The [start check](../../tools/dupre_preview/wraith/start.gd) observes the main scene actually opened by the launch command. Each start showed Classic armies, Auto, Black on Dupré Test and the correct gold heading. The test selected both armies in the reset menus, pressed Reset, entered Play and sent 1.e4 through the board input handler. The worker replied 1…Nc6 at five plies each time. White regained control with input unlocked. Both flagged moves, ownership and worker details survived a round trip through the game record codec in memory.

| Launch | Mirror | Reported thinking time | Resolutions |
|---|---|---:|---:|
| First activation, headless | Wraith | 1,184 ms | 290,130 |
| Rollback, headless | Slime | 76 ms | 44,622 |
| Reactivation, headless | Wraith | 418 ms | 290,130 |
| Reactivation, window | Wraith | 594 ms | 290,130 |

These times are the worker's displayed decision measurements before the response finishes playing. The [package trial](wraith-package.md#how-long-did-moves-take) measured through primary commit. All Wraith starts used the same signed worker and rules. Repeating one opening establishes reproducibility. It gives no evidence of a broader playing advantage, opening variety or human win rate.

The ordinary sandbox passed its gameplay assertions. At normal headless speed and at 60 fps Godot reported a lingering `hurt.wav` playback at shutdown. A separate six-king project reproduced it at normal headless speed. The test exits a few frames after a hit. Two runs at 10 fps exited cleanly, giving the 227 ms sound more time to finish. Keep tracking the faster shutdown warning. Only the ordinary sandbox test uses this cap. The rendered preview check used 60 fps.

## Installation and recovery

The [installer](../../tools/install_dupre_wraith.py) checks the archived rehearsal, Godot version, game inputs, signed library, manifest, dependencies and the available six-king release. The first installation copies only the verified package files into the ignored `.cache/dupre_wraith` directory. Repeated activation uses that local copy. A file lock serializes switches. An unknown launcher stops the switch.

The [Wraith command](../../tools/dupre_preview/wraith/launcher.txt) names the qualified scene directly so a missing Slime pointer cannot silently select another player. Rollback atomically restores the [original six-king launcher](../../tools/dupre_preview/slime/launcher.txt) byte for byte. The older release tests use that same file inside their historical copy. The Wraith installer never changes the six-king pointer or worker.

Two additional checks ran in a disposable project. Removing the configuration after validation forced an actual startup failure and automatic restoration. The second check reproduced the state just after launcher replacement, before startup confirmation, then made the whole Wraith cache unavailable. The standalone rollback still launched the correct Slime release. After a power loss or interrupted install, run the [rollback command](desktop-preview.md#return-to-six-kings) if needed. Recovery depends on an intact, compatible six-king installation.

## Reproduce

The fast checks need the source tree and archived evidence only.

```sh
python3 -B tools/test_dupre_wraith_package.py
python3 -B tools/test_dupre_wraith_release.py
```

To rebuild, use the [six-king launcher](desktop-preview.md#return-to-six-kings) and complete both [rehearsal steps](wraith-package.md#reproduce). Set `trial` to the directory containing that run's `checks.json` and `project`. The [release check](../../tools/run_dupre_wraith_release.py) uses the sibling Godot 4.5.2 editor by default and accepts `GODOT`. The following sequence switches the installed experimental launcher and leaves Wraith selected. Close open previews first.

```sh
out="$(mktemp -d)"
python3 -B tools/run_dupre_wraith_release.py --out "$out" --from-trial "$trial" recovery
python3 -B tools/install_dupre_wraith.py --activate --from-trial "$trial"
python3 -B tools/run_dupre_wraith_release.py --out "$out" first
python3 -B tools/install_dupre_wraith.py --rollback
python3 -B tools/run_dupre_wraith_release.py --out "$out" rollback
python3 -B tools/install_dupre_wraith.py --activate
python3 -B tools/run_dupre_wraith_release.py --out "$out" restored
python3 -B tools/run_dupre_wraith_release.py --out "$out" window
python3 -B tools/run_dupre_wraith_release.py --out "$out" sandbox
python3 -B tools/run_dupre_wraith_release.py --out "$out" report
```

Keep the first activation and reactivation distinct. The new report is in `$out/report/result.json`. The installed preview stays capped at five plies during the [next offline experiment](current.md#deeper-search).

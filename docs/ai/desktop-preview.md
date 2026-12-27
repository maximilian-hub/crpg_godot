# Play experimental Dupré

Use [Advanced](advanced-play.md) for the current desktop trial. The seven-ply builds remain available as [Openings](openings.md) and [Lab](lab.md). This guide covers the separate five-ply preview.

**On Max’s Intel Mac**, close any old preview and double-click **[Play Experimental Dupre.command](../../Play%20Experimental%20Dupre.command)** in the Godot project folder. Look for the gold **DUPRÉ TEST · WRAITH** panel in the upper right. This heading identifies the build even when you play other kings. Running the old Slime scene with F6 still opens six kings. The normal sandbox and campaign are unchanged.

1. The board starts in Edit with two Classic Kings, Auto on and Black assigned to **Dupré Test**. For a **Wraith mirror**, set **White on reset** and **Black on reset** to **Wraith King**, then press **R**. The selectors apply on reset.
2. Press **P** to play White. Play naturally. The panel reports the side, completed depth and decision time. The test player uses up to five primary actions, up to seven seconds and no opening book. An earlier verified win can stop at one.
3. To play Black, enter Edit with **P**. Under **AI Sides**, switch Black off and White on. Under **Army Brains**, choose **Dupré Test** for White. Press **P**. The plain **Dupre** option selects the existing player. The side buttons determine who actually plays.
4. **Off** cancels a search. If a move has already begun you may need to finish a choice. In Edit use the arrows for undo and redo, or **R** for a fresh game with the kings selected in the reset menus.
5. Use **Record / Replay** to flag interesting turns and save one game with multiple notes. A useful note says what you expected, what you tried and how the player reacted. A suggested alternative is a lead for independent review. These are development games.

**Supported kings** · Classic, Cannon, Necromancer, Arakne, Quarterly Initiative, Slime and Wraith. Choose any two in either color, including mirrors. All 13 starting pairings involving Wraith passed [opening checks](wraith-readiness.md). A Wraith keeps pursuing a pawn after promotion, including when you take over the promotion and choose a different piece.

**Taking over a choice.** Press **Off**. The gold panel names the side and the pending choice. Follow the highlighted squares for Split, release or Raise Dead, or use the promotion buttons. Once the move finishes, choose **Manual** for AI Think and AI Execute, or use **Auto** to resume. A single move can contain choices from both players.

## Reading the panel

| Message | Who chose the move |
|---|---|
| Test · 5 ply | The experimental search completed five primary decisions. A shorter line can also prove a win. |
| Test · 0 ply · Unverified Fallback | The worker returned a move before completing a depth. |
| Emergency move | The controller chose a legal reserve move. The reason appears below. One remaining unsupported case involves a mortar triggering Split during a forced pass. The tested combinations of Split and Raise Dead now work. |
| Unsupported king · Using regular Dupré | The pairing routes to the existing opponent. Time sliders apply to regular brains. |

If the panel reports a missing or mismatched build or changed rules, the test player is disabled. The [release report](wraith-release.md) covers the installed checks. New recordings are optional.

## Return to six kings

Close the preview and run this from the project folder to restore the [Slime release](slime-release.md).

```sh
python3 -B tools/install_dupre_wraith.py --rollback
```

To switch back to the seven-king build, close the preview and run

```sh
python3 -B tools/install_dupre_wraith.py --activate
```

After either command, double-click the same launcher. The panel should say **SLIME** or **WRAITH**. Both commands check the chosen version before reporting success. If the Wraith cache was removed, rollback still works with the intact six-king installation. See [rebuilding Wraith](wraith-release.md#reproduce) to reinstall it.

## Desktop checks • 21 December 2026

[Evidence](../../tools/dupre_preview/checks.json) · [Worker comparison](native-worker.md) · [Next experiments](current.md)

The fresh project copy ran Godot 4.5.2 on Intel Iris Graphics 6100 at a reported 2560 × 1600 with a 60 fps cap. The scripted test exercised the actual board controller, AI menus, automatic and manual turns, undo, redo, restart, two annotated frames, and a scene exit during active search. Black answered e4 with ...Nc6 in 109 ms. Of twelve committed worker moves, ten reached five plies and two verified a win sooner. Both short specialist games won after a forced pass and a fresh search. The separate Mortar 119 thought finished five in 1.57 seconds and was discarded before execution.

The other two committed moves exercised regular Dupré on Slime and an emergency move on an artificial counter limit. The regular controller used a shortened budget in this routing test. Turning AI off during a promotion or grant presented the pending choice to the human, whose rook and bishop selections were recorded. The 15 observations include the discarded thought. They do not measure playing strength.

In the final rendered run the largest measured interval was 28.6 ms across the sampled play, search and idle sections. The Mortar section peaked at 20.4 ms. These intervals include presentation in the play sections and exclude screenshots, setup and other unsampled transitions. The earlier rendered run peaked at 38 ms and exposed a UI refresh after scene exit, fixed before the clean run. A separate headless run during asset import saw gaps up to 165 ms.

Twelve headless interruptions reached idle with no stale action. The median Off handler took 4.8 ms and the slowest took 148 ms. Node count stayed at 1,826 after resets. Godot-reported memory spanned 404.84–404.99 MB, including the test itself. Keep the outliers for longer play tests. This short exercise cannot establish sustained frame pacing, battery cost or full-game stability.

The worker is locally signed for development and links only system libraries at runtime. A fresh project import on the same Mac worked with and without it. The standard macOS resource pack opened from an empty directory with three original brain options and no worker or preview resources. Godot retains some script names in its UID metadata. This does not test another Mac, a distributed app, Apple Silicon or mobile. Existing aura resource UID warnings used their text paths.

## Rebuild and check

Use the [Wraith release instructions](wraith-release.md#reproduce) for the current preview. The older [six-king installation notes](slime-release.md#installation-and-recovery) cover the earlier switch between five and six kings.

### Historical five-king control

The generated player lives in the ignored local `.cache/dupre_preview` directory, including the cJSON license. Use the [worker reproduction commands](native-worker.md#reproduce) through the Quarterly build to produce the coverage and check directories. From the project root with those same variables, run

```sh
python3 -B tools/run_dupre_native_promotion.py --godot "$GODOT" --coverage "$work/coverage" --verified "$work/check" --out "$work/repaired" --install
python3 -B tools/test_dupre_preview.py
python3 -B tools/test_dupre_preview.py --godot "$GODOT" --coverage "$work/coverage" --out "$work/desktop" --render
```

The command without arguments checks the original rendered evidence. The [new checks](first-preview-review.md#reproducing-the-checks) cover the promotion repair. Omit `--render` from the last command for a headless playthrough. Use fresh output directories. Preserve the public inputs and separate future build fingerprints from game notes.

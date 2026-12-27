# Play Dupré Lab

[Roadmap](../../AI_ROADMAP.md) · [Session results](session-2026-12-22.md) · [Older five-ply preview](desktop-preview.md) · 23 December 2026

Use [Advanced](advanced-play.md) for the current desktop trial or [Openings](openings.md) for the seven-ply planner with optional advice. This earlier player remains available.

## 3d.3g.4 · Eight kings, up to seven plies

On Max's Intel Mac, close any other preview, double-click **[Play Dupre Lab.command](../../Play%20Dupre%20Lab.command)** in the project folder and look for **DUPRÉ LAB · MINOTAUR** at the top right. The heading identifies this build regardless of which kings you choose.

1. Press **P** to play White in a Classic mirror. Black starts on Auto at **Dupré · Maximum**. To change kings, choose both armies in the reset selectors while in Edit, then press **R** and **P**.
2. To play Black, switch Black off and White on in **AI Sides**. In **Army Brains** choose **Dupré · Maximum** or **Dupré · Balanced** for White. The plain **Dupre** menu item gives that side the regular opponent.
3. **Maximum** uses up to seven seconds. **Balanced** estimates the cost of continuing after a complete comparison and often stops sooner. Both can see up to seven primary actions. Both play without a book. These speeds have no difficulty rating.
4. **Off** cancels the current search. It can leave you in control of an outstanding choice. **P** returns to Edit. Use **Record / Replay** to flag any number of turns, then save one recording. The record identifies the actual player, pace, search depth, verification and who answered each prompt.

Choose any pairing of Classic, Cannon, Necromancer, Arakne, Quarterly Initiative, Slime, Wraith and Minotaur, including mirrors. With other kings the panel says **Using regular Dupré**. An **Emergency move** means the controller used a legal reserve when the worker could not deliver in time. Exclude regular, human and emergency turns from native search results. Some secondary choices still follow a policy. A verified short win includes a count of defenses checked. Ordinary forecasts are predictions.

This is an additional development launcher. The [original](../../Play%20Experimental%20Dupre.command) still opens the Wraith build. The normal sandbox and the campaign retain their original opponents.

## What passed on this Mac

The [qualification](../../tools/dupre_engine/desktop/release.json) compares the same installed code [headless](../../tools/dupre_engine/desktop/headless.json) and [in a window](../../tools/dupre_engine/desktop/window.json). Each run covered 108 primary actions. Sixty ordinary worker actions, three deliberate interruptions and two regular decisions used the instrumented turn controls. Another 43 exercised Auto, manual thinking, human play, ownership changes and cancellation. Each run replayed 344 distinct forecasts through 1,290 primary actions with the pure rules. The two runs agreed on all 63 lab controls. Manual Think on Fork 14 completed seven headless and six in a window, choosing the same move.

| Check per run | Headless | Window |
|---|---:|---:|
| Ordinary worker actions on time | 60/60 | 60/60 |
| Median time through submission | 183 ms | 270 ms |
| Slowest ordinary worker action | 1.58 s | 2.72 s |
| Longest observed frame gap during these searches | 27 ms | 33 ms |
| New Minotaur openings at seven plies, Balanced | 25/30 | 25/30 |
| New openings at six or better | 30/30 | 30/30 |
| Median opening time | 396 ms | 554 ms |
| Two regular moves through submission | 7.011–7.015 s | 7.027–7.031 s |

The openings used **Reset** for all 15 new ordered pairings, then played both turns. The [previous controller test](minotaur.md) used staged boards. Keep the counts separate. The mixed suite includes small positions, immediate victories and several forced passes. These times cannot estimate an entire campaign or measure a phone's performance.

Both eight-action Wraith queen rescues survived, including a change of controller. A human could take over the promotion and select a rook without losing the pursuit. The lab handled two Split and two Raise Dead prompts, an interrupted pace change and Charge 48, including Qd6 against 23 defenses. [Eight damaged packages](../../tools/dupre_engine/desktop/invalid.json) disabled the two new options while retaining regular play. Two unsupported kings exposed a small overrun on the regular path. Investigate the time left for submission in that controller separately.

## Verify or rebuild

The [local receipt](../../tools/dupre_engine/desktop/verified.json) records a clean reconstruction from the archived source, a launch check and revalidation of Wraith and Slime. The release begins with `c94fdab494c8`. Keep the scripts and scenes covered by the receipt in sync. A changed ruleset needs a fresh qualification.

Run from the project root on the same Intel Mac with Godot 4.5.2, the original compiler, cJSON and codesign. Set `GODOT` if the executable has moved. The [installer](../../tools/install_dupre_lab.py) rebuilds an absent package, verifies its identity and exercises the launcher headless. It leaves existing releases alone. Keep compiled files in the ignored cache. The commands below check an existing installation, then show the rebuild command for a fresh checkout.

```sh
python3 -B tools/test_dupre_lab.py
python3 -B tools/install_dupre_lab.py --verify-only
python3 -B tools/install_dupre_lab.py
```

For a fresh qualification follow the [engine build](engine.md#reproduce) with the `finish` revision, then use [packaging](../../tools/dupre_lab_package.py), [scene checks](../../tools/dupre_lab_scene.py), [grading](../../tools/check_dupre_lab.py) and [faults](../../tools/check_dupre_lab_package.py) in fresh directories. Keep the archived receipts unchanged. Review both runs before [certification](../../tools/qualify_dupre_lab.py).

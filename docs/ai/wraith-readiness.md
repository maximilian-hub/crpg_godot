# Dupré • Wraith preview readiness

[Roadmap](../../AI_ROADMAP.md) · [Current work](current.md#wraith) · [Evidence](../../tools/dupre_native/wraith/readiness/checks.json) · [Runner](../../tools/run_dupre_wraith_readiness.py) · [Regression tests](../../tools/test_dupre_wraith_readiness.py) · 22 December 2026

**Complete offline · 3d.3e.3d.1 · Readiness and fallback boundaries**  
**Next · 3d.3e.3d.2 · Controller and rendered checks**

## Decision

**Advance the seven-king candidate to rendered testing.** Leave the [signed six-king preview](desktop-preview.md) installed. This trial ran a disposable copy of the preview with Wraith enabled, the [ordered reactions](mixed-reactions.md) request path and the frozen [shared worker](wraith-wins.md). Keep the later search order, the 50-point danger estimate and verified consecutive wins together for the next comparison. Live Dupré, the launch command, the installed worker and gameplay rules are unchanged.

## What a player would notice

| Sandbox sample | Installed preview | Candidate |
|---|---:|---:|
| Packed boards played by the worker | 19/27 | 22/27 |
| Development middlegames reaching five plies | 5/8 | 6/8 |
| Packed boards routed to regular Dupré | 8 | 5 |
| Emergency moves on packed boards | 0 | 0 |
| Ordered reaction controls played by the worker | 0/4 | 4/4 |

Both workers finished five plies on every packed position they handled except Race, a verified immediate win at one ply. All 19 shared decisions preserved the public request, root comparisons, moves, prompt answers and settled states. Checking potential wins cost three extra resolutions on each of two grant boards. The longest candidate worker wait was 1.27 s on Mortar 119.

| Added board | Regular Dupré in the installed preview | Seven-king worker | Time to commit |
|---|---|---|---:|
| Wraith 43 | Queen a7–c5 | Queen a7 takes f7 | 7.011 s → 0.476 s |
| Fork 14 | Queen d8 takes c7 | Queen d8 takes c7 | 7.013 s → 0.519 s |
| Wraith 42 | Queen e6 takes g4 | Bishop b4 hits the king on e1 | 7.021 s → 0.313 s |

All three worker decisions passed the immediate king safety check. Only Wraith 43 belongs to the eight middlegames. **Wraith 42's queen trade remains ungraded.** Godot found 58 legal replies and 67 settled outcomes with zero immediate king losses. The pawn on g4 can still take the queen on e6. The [eight-action queen bait losses](wraith-timed.md) remain open. A fast move and a safe first reply say little about the best long-term plan.

**Fresh starts** covered all 13 ordered pairings involving Wraith, including the mirror. White and Black each played a fresh five-ply decision in all 13, with no emergency play. The median wait was 202 ms and the maximum was 571 ms. Opening variety remains limited. White chose b2–b3 twelve times and a2–a3 as Necromancer against Wraith. Black always played b8–c6. Keep the [opening experiments](minor-mobility.md) separate.

## Exactly when another player took over

- **Unsupported roster.** Rhetorician on Debate 33 and Queen 20, Leviathan on Giant 22 and Minotaur on Charge 48 and Win 44 went straight to regular Dupré. The standalone candidate refused those same five roots at zero and 840 work. Debate 33 and Giant 22 are the remaining [development middlegames](../../tools/dupre_supplement_v1.json). Regular Dupré took 5.700 s and 7.017 s through commit respectively. Queen 20 is a separate tactical case and took 7.019 s.
- **Unsupported continuation.** Two constructed Wraith versus Slime boards contain a mortar. Godot found one legal action on each of the first two turns. After a forced pass the impact requires Split. At zero resolutions the worker had only an unverified move. At one and two it retained one completed ply. At three, 840 and unlimited work it discovered the unsupported transition and discarded the entire search. Only the labeled CPU reserve committed the forced primary. This case says nothing about frequency in ordinary games.
- **Missing or late reply.** In each color we forced expiry before submission and separately expired the ticket after a real reply was ready but before collection. Both used the same emergency move. In the White ambush, Kd2 immediately lost. The zero-work worker happened to choose the winning Ke2 without verifying it. With a cap of 840, it proved the win in six resolutions. All four Black decisions won. Keep the [broader reserve comparisons](wraith-worker.md#which-player-actually-chose-the-move) and measure a bounded safety check separately. These injected deadlines are excluded from normal pacing results.

## Rules, saves and restarts

1. Both mixed-reaction boards and both impact orders switched from a labeled emergency move to a five-ply worker result. Reversing the two mortars changed the last of two White Splits and two Black Raises from a Raise at e3 to one at f4, and changed the score from 0 to −10. The request preserved live order. The [existing save format](mixed-reactions.md) still sorts these entities by ID. Loading such a save can lose the original order.
2. On both promotion boards the Wraith pursued the new knight's ID. That knight then won from b8 to a6 or from b1 to a3. Both five-action victories through forced passes took fresh decisions at depths 4, 3, 3, 2 and 1. Total waits were 0.50 s and 0.62 s. Giving the defender a turn restored a full five-ply search with no verified win in both colors.
3. The initial sandbox run exposed an invalid sprite access after an autonomous king kill and rapid Edit → Reset. The [ordinary sandbox reproduction](../../tools/dupre_native/wraith/readiness/reset.gd) used two human controllers. The [presentation fix](../../scripts/view/chess_king_death_effect.gd) hides stale effects, checks the target when waits resume and releases waiting presentation once. Resets during both the red blink and stone fade left no death effect or old result on the fresh board. The trial above was collected again with the fix.

## Evidence and limits

The [scene driver](../../tools/dupre_native/wraith/readiness/scene.gd) used the sandbox menus and Manual Step on the Intel Mac under headless Godot 4.5.2, seed 90210. Ordinary worker settings were seven seconds, five plies, no opening book and no fixed work limit. Regular fallback kept its 4,096 limit and seven-second soft budget. Timings run from Step through the primary commit. Later prompts, animation and display latency are outside that interval. This is one pass per build, with the candidate first on the packed boards. Keep timings separate from the representative depth target, M4, overall 10× performance and win rate.

The [independent replay](../../tools/dupre_native/wraith/readiness/replay.gd) checked all 114 committed primaries and 38 prompt answers across 54 packed decisions, 34 controls and 26 opening decisions. Each unflagged frame retained preview attribution and selections through the game record codec. Godot checked 282 distinct forecasts covering 792 actions. A standalone search matched 74 distinct candidate requests outside the deadline injections. No prospective games or annotations entered this trial.

## Reproduce

Use the [signed release](desktop-preview.md) with the [promotion refresh](../../tools/dupre_native/wraith/preview.json), the prior [worker run](wraith-worker.md#reproduce) and [verified-win run](wraith-wins.md#reproduce). The [staging helper](../../tools/dupre_wraith_readiness.py) verifies the installed release, then creates a separate temporary candidate and cache. Leave the active release in place.

```sh
work="$(mktemp -d)"
python3 -B tools/run_dupre_wraith_readiness.py --godot "$GODOT" --worker "$WORKER_RUN" --wins "$WINS_RUN" --out "$work/readiness"
python3 -B tools/test_dupre_wraith_readiness.py
```

The fast tests use archived results without a local install. The full run validates frozen decisions and permits different timings and regular Dupré choices. For the next phase retain both builds, check cancellation and pending answers under human control, and measure frame gaps and end-to-end waits in the rendered scene before considering packaging.

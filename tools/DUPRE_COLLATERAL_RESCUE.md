# A nonlethal hit that costs a different piece

The [fallback audit](DUPRE_FALLBACK_EVIDENCE.md) found a reproducible Wraith
decision, not a missing rule: Dupre simulated a Quarterly pawn using granted
bishop movement to take his queen, then still elected to hit a four-HP king.
This experiment changes the choice at timeout, not how far Dupre searches.

**What qualifies.** Consider only an ordinary one-HP king hit leaving at least
three enemy HP. A *different*, directly threatened friendly rook or queen
must already have a shortlisted material rescue that captures its attacker.
The hit must have a settled, completed reply in which that very attacker
lands on the major's square, removes it and costs at least three net material
points. Inspect the tactical answers search actually resolved: a material
recovery to less than that loss, a win/draw, or reducing the enemy king to
one HP cancels that witness. Don't use a partial or cut-short answer list to
establish a loss. Material includes Slime cargo. No additional action
generation, simulations, or depth.

The alternative must actually remove the taker, land with the major intact,
and have no ordinary opponent move targeting that major or the friendly
king in its complete list of legal replies. The replies actually processed
must not remove any original friendly major, damage the king, or settle a
terminal outcome. Require an exact *individual reply*, no heuristic loss
warning, and at least as many forcing replies as on the hit (or a complete
forcing screen). Both roots must already be in the same eligible clear or
uncertain fallback tier. The rescue remains **unverified**: indirect
abilities, later quiet replies and longer combinations may still punish it.
Quiet escapes like Qe5 are deliberately out of scope, as are model-backend
fallback, book play, exact choices and the established king-defense exceptions.

## Predefined target and controls

| Wraith 42 | Reference | With rescue evidence |
|---|---|---|
| Five seconds, trial 1 (off then on) | Bishop hits e1; 90 replies | Qxg4; 89 replies |
| Five seconds, trial 2 (on then off) | Bishop hits e1; 89 replies | Qxg4; 89 replies |
| 90 completed replies, no clock | Bishop hits e1 | Qxg4 |
| One completed reply, no clock | Bishop hits e1 | Bishop hits e1 |

At 90 replies both made **634 core resolutions and 1,256 legal-generation
passes** (~4.98 s off, ~5.01 s on, one observation each). This is a better
fallback at equivalent work, not a speed claim. After Qxg4 all 52 immediate
authoritative replies leave Black's queen and one-HP king intact. After the
bishop hit, White can take the queen on e6. The early cutoff deliberately
keeps the hit: there wasn't positive evidence for the rescue yet.

Rhetorician 20 (Qxh2), Quarterly 46 (Qa5) and Minotaur 42 (Kg8) kept their
five-second choices. In Slime 85, one timed pair differed, with no rescue
override. Replaying the actual work boundary gave **Rf5 in both arms at
71 replies, Rc4 in both at 78**. The timed repeat chose Rc4 in both. Neither
rook offer is a free loss: on the worst immediate material reply Black can
take a rook back. The Minotaur negative control still shows why an available
recapture isn't proof of safety: Qg6 Qxg6 Kxg6 permits a lethal Rg1xg6.

**Release decision: enabled in ordinary pure-core Dupre.** After the target
and controls passed, both reserved frames kept their five-second choices:
g7–g5 on summon45, Ke7 on engulf44. All 72 and 78 immediate reply slots
respectively settled without defeating Dupre. This is non-regression evidence,
not proof those moves are best or a general strength rating.

In two rendered Intel Iris 6100 sandbox launches (off/on/on/off each),
Dupre chose the bishop hit in all four reference decisions and Qxg4 in all
four enabled decisions. Across turns, median 95th-percentile frame interval
was 24.2 ms off / 25.1 ms on; worst uninterrupted AI interval was 48.1 /
43.0 ms. The arms' timings overlap; these eight samples neither establish a
frame-time improvement nor guarantee smoothness. No mobile measurement.

## Reproduce

From the project root, use a fresh output directory and the original exports:

```sh
for stage in target controls slime-edge; do
  python3 -B tools/compare_dupre_collateral.py --godot "$GODOT" --out "$out" --stage "$stage" || break
done
"$GODOT" --headless --path . tests/headless/dupre_major_exchange_characterization.tscn
"$GODOT" --headless --path . tests/headless/dupre_characterization.tscn
python3 -B tools/compare_dupre_collateral.py --godot "$GODOT" --out "$out" --stage holdouts
"$GODOT" --path . tests/sandbox/dupre_frame_trace.tscn -- wraith42 3000 4 timed breadth bounds-off rescue-cycle
```

The Wraith board itself is checked into tests/fixtures/dupre_replay so the
same-work regression in the exchange scene does not require any saved match.
The paired driver retains the recorded RNG and reconstructed history, disables
the book, and audits full native paths. All counterfactuals are conditional on
the search's normal secondary-choice policies.

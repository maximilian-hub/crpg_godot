# Why did the depth challenger give up Wraith's queen?

**The challenger sees the capture and values two repeatable bishop hits.** The counters below establish whether the near-term kill is forced, not whether the attack was a bad practical decision. The player considers the sacrifice reasonable; the Android export has no issue annotation. Treat it as a diagnostic of how the challenger prices pressure, not a must-save-the-queen label. This study concerns the cheap evaluator in the offline challenger, not the richer policy in sandbox Dupre. No weights or rules changed.

## The accounting

Black (Wraith) starts down five material points, with one king HP against Quarterly's four. The cheap evaluator pays 10 per material point, 50 per king HP and a flat 10 for an attacked enemy king (minus 10 for its own king being attacked). A queen is 90. A promotion from pawn to queen adds 80 in material, **not** an additional promotion bonus. Terminal wins/losses replace these terms entirely.

Each row is the endpoint of an independently open-window root line, not two different moves followed by the same cooperating replies. Values are from Black's perspective.

| Horizon and root | Material | King HP | Direct attack term | Total |
|---|---:|---:|---:|---:|
| 3 plies, Qxg4 | −70 | −100 | 0 | **−170** |
| 3 plies, bishop hits e1 | −140 | −50 | +10 | −180 |
| 3 + terminal check, Qxg4 | −40 | −150 | +10 | **−180** |
| 3 + terminal check, bishop hits e1 | −140 | −50 | +10 | **−180** |
| Full 4, Qxg4 | −200 | −100 | +10 | −290 |
| Full 4, bishop hits e1 | −220 | −50 | +10 | **−260** |

- **The sacrifice:** the bishop hits the king on e1, stays on b4, White's bishop-granted g4 pawn takes the e6 queen, and the bishop hits e1 again. Black lost 90 in material and gained 100 for two nonlethal hits. The attack term was already present; claiming that “check” caused this preference would be wrong.
- **The rescue at three plies:** Qxg4 takes the attacking pawn. After White's bishop takes Black's bishop on e4, the ordinary three-ply line hits e1 anyway. It scores ten better than the sacrifice, but White now has an actual kill: the e4 bishop hits Wraith on a8. The selective line instead recaptures on e4 with the queen. It gets the better material balance but no king damage, producing the exact tie. A good root move and a sound predicted continuation are different things.
- **At four plies:** in the rescue line White's rook-granted c2 pawn promotes on c8 and the d7 pawn promotes on d8. In the sacrifice line only the d7 pawn promotes. The material difference at these endpoints is therefore only **20** in favor of the rescue, versus **50** for the extra king HP taken by the sacrifice. The difference is +30 for the sacrifice; exposure cancels. A post-horizon reply to the rescue can take the new c8 queen with the b8 rook. The endpoint score counts promoted material at full value even when it can immediately be taken. That reply is evidence about this line, not a five-ply root value.

## Did Black really have a kill for the queen?

After White takes the queen and Black hits e1 again, the full-four line has White promote on d8. **That promotion loses immediately.** A replay with events confirms that the returning bishop takes Quarterly from 2 HP to 1, then the already summoned Wraith arrives and takes the last HP during the same action. The ordinary evaluator never saw those events because it stopped one move earlier. A screen requiring a single attacker to deal 2 damage could also miss this combined kill.

But White doesn't have to promote. Of the 61 generated White action occurrences in that position, **51 allow a next-action kill; 10 prevent it** (9 distinct full descriptors). Ke2 and Bd2 are examples. Duplicate granted-pawn moves are counted as generated; duplicate matches used for replay must resolve to identical full states. The tempting promotion is not a forced finish. Conversely, in the other four-ply line none of White's 60 action occurrences allowed a next-action win for Black before the d8 promotion. These are local checks, not win probabilities or complete game solutions.

We also checked whether Black had a *different* forcing continuation once the g4 pawn took the queen. All **53/53** Black action occurrences from that point had a White answer surviving through Black's following action. Thus the queen-taking reply refutes a forced Black win within five primary plies of the root, under the recorded RNG and modeled secondary choices. It doesn't refute longer compensation.

## A queen worth giving up

On a small Classic control board the white queen on d3 hits the black king on h7. It returns to d3; Black's f4 knight can take it. White has a rook on h1 and its king on f7 covers the g-file exits. We changed only Black's current HP:

| Initial Black HP | If Black takes the queen | Defenses allowing White to win next | Exact depth-three score of queen hit |
|---|---|---:|---:|
| 2 | Rh1xh7 kills the king | 13/13 | +999,997, tied for best |
| 3 | The same rook hit no longer kills | 0/13 | +30, below the best +60 |

Every Black reply was resolved, including declining the queen; every claimed win was witnessed in the core. At 2 HP there is another equally fast win, so this establishes a **sound**, not a uniquely necessary, sacrifice. At 3 HP it does not establish that White cannot win later. A blanket queen-preservation rule or unconditional first-HP discount would miss the important distinction: can the opponent refuse the payoff?

## Recommendation

Don't pick a new HP-to-material exchange rate from one replay. Test one question offline next: **when an otherwise attractive king attack concedes a major piece, can the opponent take it and still survive the advertised follow-up?** Use settled replies, include autonomous damage, and report an incomplete check as unknown. Compare with keeping the piece; do not call an evadable threat worthless or a temporary loss necessarily permanent. Reuse existing material-loss evidence in production as a comparator. Keep Cannon's quiet defense, both sides of the synthetic control, and a separate saved-game material trade as gates. Measure seven-second decisions, not just whether an uncapped grader can find an escape.

From the game root, with a fresh output directory:

```sh
python3 -B tools/study_dupre_trades.py --godot "/path/to/Godot" --out /tmp/dupre-trades-new
```

The [scorecard](dupre_trade_results.json) contains every ply's ledger, native moves and piece IDs, promotion replacements, the endpoint follow-ups, defenses and control witnesses. Replays use the authoritative core and compare the score at every state with the unchanged challenger. The position checksum and prior six exact root results are pinned; the original state including RNG is checked for mutation. Timings and blind strength were not tested in this diagnosis.

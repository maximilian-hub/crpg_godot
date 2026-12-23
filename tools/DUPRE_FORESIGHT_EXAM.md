# M4 — forecast a plan, then play the follow-up

**Scoring update.** The archived results below use [M4 v1](dupre_m4_protocol_v1.json). New runs use [M4 v2](dupre_m4_protocol.json) with the same positions. The Wraith sacrifice remains unresolved. Check immediate king safety, then report queen retention and material separately. See the [reassessment](../docs/ai/horizon.md#reassessment-under-m4-v2) and [evidence policy](../AI_ROADMAP.md#which-evidence-counts).

**Offline experiment only.** Run from the game root with Python 3 and the desktop Godot executable:

```sh
python3 -B tools/run_dupre_m4.py --godot "/path/to/Godot" --out /tmp/dupre-m4-new
```

Use an empty output directory. The default runs the uncapped Cannon comparison, 21 serial timed decisions, M3 oracle/interrupt regressions and independent grades. The same phases can be run separately with `--stage decisions`, `checks`, and `grade`. The decision phase writes each native primary-action line, bounds, work and per-depth predictions **before** the grader introduces any future action. Follow-ups have their own 7 seconds, not time borrowed from the initial move. The grader checks its credit policy against refuted lines, hindsight-only answers, unchanged shallow plans and fallbacks.

Inputs: six frozen M1 diagnostics plus the separately frozen corrected race. No holdouts. Frozen [protocol](dupre_m4_protocol_v1.json); same cheap score, tactical ordering, authoritative legal primary moves, RNG and secondary-choice policy as M3. Depth means **completed primary plies**, not reactions or partially visited leaves. These are synchronous headless Mac measurements, not sandbox frame timings, human-choice proofs or mobile results. The challenger doesn't use private opening history.

## Seven-second outcomes

| Position | Completed depths in trial order | What happened |
|---|---|---|
| Cannon 158 | 3, 3, 3 | Bxe4 three times. Safe against an immediate kill in 62 replies, but after Qb8 all 58 defenses allow a kill on White's following turn. No quiet-defense credit. |
| Cannon 34 | 2, 2, 3 | Bxe2 twice and dxe4 once. None forecast a useful delayed shot. The separate offered mortar line is a rules control, not Dupre's plan. |
| Corrected race | 4, 4, 4 | c7, ...f2, c8=Q, ...f1=Q. White really does force the first promotion. Depth three already forecast White promoting; seeing Black's later promotion adds no new payoff to the tested plan. |
| Original race / Cannon 44 | 4 in all six | cxb7 and Rxe1 were actual terminal wins. Lines end after one action; the depth label is not evidence of a four-move plan. |
| Quarterly 100 | 4, 4, 4 | Ke2 instead of incumbent Kf1. All 37 immediate replies checked; the separate alternating survival audit also certifies Ke2 through the pending mortar's impact. |
| Wraith 42 | 2, 2, 3 | At two plies Bxe1 permits the granted pawn's g4xe6; even the best material answer leaves Black at −11 versus −5 before moving. At three plies Qxg4 preserves the queen through all 52 immediate replies. M1 production saved her in 3/3. |

No timed root allowed an immediate king kill. That is not the same as safe: Wraith gave up a queen twice and Cannon allowed a kill one opponent turn later. No timed motif met the frozen proof-of-added-foresight criterion. Do not count the corrected race as a failure to play well, or an assisted setup as a successful prediction.

## The important distinction on Cannon 158

- **Depth three, no clock:** 0.948 s, 783 primary transitions. Bxe4, summon a6, Bxf5. The score is −140. Ba6's root result at this depth was only an upper bound, not an exact score.
- **Depth four, no clock:** 22.376 s, 19,441 transitions. Bxe4 is now an exact terminal loss (−1,000,000); Ba6 is exact at −210 and is chosen. The independent four-ply grader confirms Ba6 can hold against all 61 White setups. That's a real change of judgment with depth. Finishing this same traversal in seven seconds would require roughly 3.2× its observed throughput, or correspondingly less work at the same answer.
- **Prediction versus adaptation:** the saved line after Ba6 predicted Qxa6, mortar d6, summon d7. It did **not** predict Qb8. After supplying the legal Qb8 challenge, there are 55 Black answers and only Bc8 survives every immediate reply. The fresh challenger found Bc8 at depths two and three, then at completed depth four discarded it for mortar d6, allowing Qxe8 immediately. This follow-up finished inside its own seven-second clock. It is not a timeout, and Ba6 does not earn full plan credit.

Two independent depth-three reruns reproduced Bxe4 on Cannon and c7/...Kg7/c8=Q on the corrected race. In the separate promotion adaptation controls the challenger still promoted after both ...f2 and ...Kh7. On Cannon 34, when *given* Ke7, Bxf6 and mortar d2 rather than choosing them, the queen could evacuate d1 to d3. Dupre then chose Bxd3. The queen's vulnerability to a bishop is not a mortar hit, and the offered setup was not a timed prediction.

## Decision

At full depth four after Ba6 Qb8, **all 55 independently exact root values are −1,000,000**, including both Bc8 and the immediate-losing mortar. The search sees the loss under its modeled rules, but the terminal score contains no preference for resisting longer. Ordinary first-in-order tie breaking can therefore choose to die immediately. This is not evidence that Bc8 draws; it buys another decision and forces the opponent to find another move.

**No-go for rollout.** Address that demonstrated evaluation defect first in a small offline M6 experiment: keep wins above draws above losses, prefer faster forced wins and longer resistance to forced losses, and verify the oracle and Qb8 control before rerunning this frozen panel. Separately, M5 has a concrete speed target: reach the original Cannon depth-four defense and the Wraith depth-three rescue within seven seconds reliably. Faster search alone cannot break an exact 55-way tie. Do not tune a bonus for Ba6, Bc8, or any specific king.

The [machine-readable results](dupre_m4_results.json) retain full native predictions, per-case grades, work and latency, the separate adaptation/control outcomes and diagnostic root values. M3's oracle and interrupted-search tests passed again, as did the M4 grading guardrails; passing those correctness checks does not imply passing the gameplay exam.

Follow-up: the [terminal-distance experiment](DUPRE_TERMINAL_DISTANCE.md) tests the scoring defect separately and repeats this same exam. The results above remain the original flat-score reference.

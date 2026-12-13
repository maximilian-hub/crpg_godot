# One optional trap check per Dupre decision

**Offline experiment, not a gameplay toggle.** The [per-root experiment](DUPRE_QUIET_CHECKS.md)
found two defenses but spent so long on speculative queen checks that it
sometimes skipped every normally forcing reply. This version keeps the two
saves without that trade on the original five positions. It does not make
Dupre generally safe against threats two enemy turns ahead.

## What changed

1. Only consider a new direct check from an ordinary quiet move against a
   one-HP king. Require no geometrically plausible king step or ordinary
   recapture of the checker (score ≥50 in the earlier study); abstain on a
   multi-square defending king. These tests pick a reply to examine, not a result.
2. Finish the normal forcing-reply screen across all remaining roots first.
   Choose at most **one** qualifying root/reply pair for the entire decision,
   by threat score, then root policy, then stable traversal order. Swap only
   unvisited quiet slots: never move a cached score or change a forcing flag.
3. Use authoritative replies to test it. A loss needs a winning response
   against *every* defense; escaping this one setup earns no score. Limit
   this extra work to 160 resolutions and, for timed decisions, 15% of
   the turn clock from the start of the nominated reply. The normal budget
   still applies. Clocks are checked between operations, not frame guarantees.
   Running out returns **unknown**, not a safe move or a loss. No proof is
   shared across different root positions.

## Five-second results

Serial headless runs, two rotated pairs per position; recorded RNG restored,
opening book and reply cap disabled, neither arm told the recorded reply.
The explicit five seconds preserves comparability with the previous study;
it is **not** the new seven-second gameplay default. Forcing counts below
are ordinary replies actually examined, not moves made inside a proof.

| Dupre / frame | Ordinary → reserve | Forcing replies, each arm | Optional resolutions per run |
|---|---|---:|---:|
| Necro 68 | Kxg4 → **Kg6**, both pairs | 23 | 130, proved Rh4 leaves no defense after Kxg4 |
| Cannon 156 | Kc4 → **Kd6**, both pairs | 18 | 40, proved Bf1 leaves no defense after Kc4 |
| Arakne 130 | a5–b7 in both, verified in both | 129 | 65, escape; all 329 ordinary replies still examined |
| Slime 158 | h4 in both, verified in both | 18 | 42, escape; all 121 ordinary replies still examined |
| Wraith 54 | Rf8 in both, fallback in both | 256 | 0; previous scheduler spent 1,598 and examined zero forcing replies |

The independent survival criterion is *an answer to every opposing setup
through the next enemy turn*, not a game win. Kg6 meets it against 57 setups;
Kd6 against 58. One timed Kg6 was still an explicitly unverified fallback;
detecting the trap on another move didn't prove Kg6 safe to the search.
Arakne and Wraith still miss the recorded threat; Slime was already lost
within this horizon. A verified ordinary search is not a four-ply proof.

At **595 total resolutions maximum** the two saves remained. Arakne
examined 196 ordinary replies instead of 223 at this cap (both fallbacks);
Wraith examined exactly 298 in both. Cannon finished at 456 instead of
using the full 595; in the timed trials both arms finished naturally, with
856 → 456 total resolutions and 4.11–4.14 → 2.15–2.22 seconds. Early
refutation reduced work there. This isn't evidence that individual core
operations are faster. Other boards still pay scanning or verification cost.

## Two additional games and the decision

One five-second pair and one 595-resolution pair each. On **Cannon 158**
the experiment correctly ruled out Be4 (58 defenses checked), but picked
Bf1, also lost to Qb8. Ba6 was a defense in the earlier independent audit.
On **Quarterly 108**, Kh2 answered the recorded Qe2, unlike Kf2, but lost
to Cannon moving to c8. Neither is a third save. Both clocks and work caps
produced the same choices. Across the seven boards the independent replay
confirmed all four distinct claims of forced loss; only two changed moves
survived every enemy setup at the audited horizon.

**Recommendation:** keep the scheduler offline. Next trace the known Ba6
defense on Cannon 158 through the shortlist, reply order, and final score
at seven seconds and natural completion. This separates a missing defense
from a poor replacement after a real refutation. Don't increase proof spend
or general depth on the strength of the first two saves. No mobile or frame
timing claim from these runs.

Follow-up: [the Ba6 trace](DUPRE_CANNON_BA6.md) separates shortlist, leaf
evaluation, and final policy selection at seven seconds and at completion.

## Reproduce

Generate the fixtures and classification files as in [previous defense](DUPRE_PREVIOUS_DEFENSE.md).
Use a fresh result directory and run serially:

```sh
for stage in reserve reserve-transfer reserve-audit; do
  python3 -B tools/compare_dupre_quiet_checks.py --stage "$stage" \
    --godot "$GODOT" --fixtures "$PREVIOUS_DEFENSE_RESULTS" --out "$RESERVE_RESULTS" || break
done
```

Each trial records ordinary visits, forcing coverage before the proof, proof
steps, selected action/status, and the original root/reply descriptors. The
separate audit checks the losing branches against all legal defenses and
replays changed choices against every legal opposing setup. It also exercises
both reserve cutoffs on a known forced loss.

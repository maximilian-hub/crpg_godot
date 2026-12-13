# Can Dupre recognize a forced king loss at the leaf?

**Decision: keep the check offline.** On Necromancer 68 it fixes the uncapped
choice but not the five-second choice. Extra search time and broad checking
are not the first things to change. The opponent's dangerous quiet move is
ordered too late, and proving escapes on other branches is expensive.
The [position-only ordering experiment](DUPRE_QUIET_CHECKS.md) tests that diagnosis.

## Experiment

Replay the [previous-defense](DUPRE_PREVIOUS_DEFENSE.md) pre-move board with
its saved RNG, reconstructed history, ordinary shortlist, book off and reply
cap off. On/off use the same probe subclass and telemetry. After a legal enemy
reply leaves a one-HP Dupre king directly attacked, examine native legal
defenses. To rule one out, require a settled terminal loss, or one legal
opponent reply that actually wins. To show an escape, find a settled win/draw
or a defense for which *all* immediate enemy replies settle without an enemy
win. No credit for an escape: it just resumes the usual evaluation. Only a
complete loss certificate refutes the candidate, separately labeled from an
immediate terminal reply. Geometry is the trigger, never the proof.

Limit to 192 additional authoritative resolutions per triggered leaf. Unknown
on local limit, failed settlement, unexpected turn, or empty nonterminal
action set. A global budget interruption doesn't upgrade a partial result.
All probe resolutions count toward the shared work/clock limit. No root
addition, stand-pat bonus, live changes, rules changes or worker threads.

| Ordinary order on Necro 68 | Check off | Check on | Ordinary replies off / on | Total resolutions off / on |
|---|---|---|---:|---:|
| Five seconds, off then on | Kxg4 | Kxg4 | 89 / 55 | 595 / 1,008 |
| Five seconds, on then off | Kxg4 | Kxg4 | 73 / 53 | 490 / 994 |
| 595 resolutions, no clock | Kxg4 | Kxg4 | 89 / 40 | 595 / 595 |
| Natural completion | Kxg4 (7.15 s) | **Kg6** (9.28 s) | 124 / 116 | 882 / 1,856 |

Timed results are unverified fallbacks; uncapped results are completed under
the usual simulated reaction choices. The 595-work boundary was the earlier
five-second baseline. It counts root, reply, quiescence and probe resolutions,
not equal wall time: a probe resolution costs less than a fully evaluated
reply. These single-machine timings are not a frame-time benchmark.

On both timed runs the check spent 653 resolutions on seven escaped leaves
without reaching the decisive reply. At completion it made 11 probes: ten
escapes and one forced loss. After **Kxg4 Rh4**, all **65** legal defenses have
an actual winning reply; Kg6 instead survives every setup in the earlier
independent four-half-move audit. The ordinary search processes Rh4 as a
quiet move, 47th of 55 replies to Kxg4, 106th reply overall.

## Is ordering genuinely a bottleneck?

In a separate diagnostic, advance *only the recorded Rh4 after Kxg4* to the
first reply slot, keeping its original quiet classification, legal identity,
and evaluation. No extra time or new roots. Two serial five-second pairs,
with arms reversed: ordering alone chose **Kxg4 twice**; ordering plus the
check chose **Kg6 twice**. In the latter, the *capture* was proven bad;
the *retreat* was still an unverified fallback. This is a counterfactual
using a known answer, **not** a playable ordering algorithm.

**Next:** rank quiet replies that create an immediate lethal direct threat
using only information available in the position. Measure how many false
alarms move up with Rh4 and the cost to other roots. Reuse Necro 68 to explain
the mechanism, then test other recordings, including positions where an
apparent check has an easy escape or a king counterattack wins. Test ordering
alone and together with selective checking; don't spend this verifier on
every direct threat or expand the general depth.

## Validation and reproduction

The five already-lost controls were tested on the board after the recorded
setup, not scored by whether a different root would have won. The checker
proved losses on Slime 196 (34 defenses), Slime 158 (7), Quarterly 108 (8),
Quarterly 92 (17), and Leviathan 51 (21). Independent enumeration replays
each named defense and hit, checks full action/path coverage and battle
results. It checks the Necro search certificate too. A one-resolution limit
cannot establish those losses; incomplete certificates are rejected. After
Kg6 Rh4 the ordinary threat gate doesn't fire. All claims are conditional on
the current rules, captured RNG and Dupre's choice policies, not arbitrary
human reaction choices.

From the project root, use the directory containing the previous-defense
`.fixture.json` and `.classify.json` files and a fresh results directory:

```sh
for stage in trials oracle-order controls; do
  python3 -B tools/compare_dupre_king_net.py --stage "$stage" \
    --godot "$GODOT" --fixtures "$PREVIOUS_DEFENSE_RESULTS" --out "$NET_RESULTS" || break
done
```

The ordinary trials do not consult the recorded move to guide search.
It is observed for diagnostics only; only the explicit oracle-order arm
changes reply priority. The results record the chosen action, search status,
time, work counts and path-preserving loss certificates.

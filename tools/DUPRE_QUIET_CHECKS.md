# Can Dupre find the dangerous quiet reply without the recording?

**Yes on Necro 68 and Cannon 156; do not ship this scheduler.** The position
alone was enough to find the critical check in both games. Combining priority
with a bounded loss certificate changed both five-second choices to defenses
that survive every enemy setup in our four-half-move audit. But against Wraith
54 the experiment spent the entire reply screen on escapable checks. A limit
of one proof **per root** is not a limit on work **per decision**.

## What ran

Same shortlist, authoritative core, seed, reconstructed history, book off and
reply cap off as the [bounded-check study](DUPRE_KING_NET.md). Three offline
arms: ordinary order, position-based order only, and that order plus the
bounded verifier **only on the promoted reply**. No score bonus, forced move
or fabricated action. A proof refutes a root; an escape adds no value; an
unfinished proof is unknown. The original quiet/forcing metadata stays intact.

On each settled root with a one-HP king, project quiet one-step relocations
of orthodox non-king pieces and pawn variants into private occupancy. Use
the core's attack geometry (including movement grants) to ask whether the
mover newly threatens lethal direct damage. Don't simulate each candidate to
order it. Prefer fewer geometrically plausible king exits and no ordinary
recapture of the checker; use defended contact, then stable original order
as tie breaks. The exit count is an approximation, not an authoritative
defense list. Skip empty-destination pawn diagonals, promotions, special
king movers, active abilities, already-forcing replies, and roots led by a
class-3-or-higher reply. Discovered checks by other pieces aren't modeled.
Promote at most one original quiet slot per root. All other replies remain.

Development observation: defended contact alone picked Qf3, an escapable
check, ahead of Rh4 on the target. The exit/recapture refinement was developed
on that board, then frozen before testing the other games. This is not an
untuned estimate of general playing strength.

## Target: Necromancer, frame 68

After Kxg4 there were five candidate quiet checks. **Rh4** left no apparent
king step or ordinary recapture and scored strictly highest. It moved from
47th of 55 on this root to the
first reply examined in the entire decision. All **65** legal defenses then
had replayable terminal-loss witnesses. After Kg6 the promoted queen check
was escapable. No loss certificate was transferred between roots.

| Five-second trials (two rotated runs) | Choice | Ordinary replies | Extra proof resolutions |
|---|---|---:|---:|
| Ordinary order | Kxg4 both, fallback | 78 / 85 | 0 |
| Position order alone | Kxg4 both, fallback | 79 / 85 | 0 |
| Order + selective check | **Kg6 both**, verified with policy reactions | 70 / 70 | 204 / 204 |

At **595 total authoritative resolutions** the first two arms again took the
pawn (89 replies each); the combined arm chose Kg6 (62 replies, still a
fallback). Removing the recorded move, setup, expected selection and source
label reproduced its candidates for promotion, proofs, reply counts and choice
at this work boundary. At natural completion the ordinary and ordering-only
arms each made 882 resolutions, 124 replies, Kxg4; the combined arm made
665, 70 replies, Kg6. Early refutation saved ordinary work in this position.
Five-second ranking scans themselves cost ~6–8 ms **summed across the turn**;
this is not a frame-time guarantee or a general speed benchmark.

## Transfer and displacement

One five-second run per arm on each transfer board. Counts below are ordinary
opponent replies evaluated, not the internal moves taken to prove a loss.

| Dupre / frame | Ordinary → order only → combined | Replies in those arms | Actual consequence |
|---|---|---:|---|
| Cannon 156 | Kc4 → Kc4 → **Kd6** | 125 → 125 → 67 | Bf1 rose from global reply 113 to 8. Kd6 has an answer to **all 58** enemy setups. |
| Arakne 130 | a5–b7 in all three | 329 → 329 → 292 | All five promoted checks had escapes. Combined lost ordinary verified status and returned a fallback. Still loses to the recorded setup. |
| Slime 158 | h4 → h4 → g4 | 121 → 121 → 84 | The old choice was refuted. The new move **also loses** to Rh8. This board already had no two-turn defense. A production “verified” label is not a four-ply safety claim. |
| Wraith 54 | Rf8 in all three | 393 → 278 → 16 | All 18 promotions were Qd5 in **different** root states; all had escapes. Combined attempted 16 proofs (15 escapes, one incomplete), spent 1,598 extra resolutions, and examined **0** normally forcing replies vs **256** in the baseline. It missed the recorded pawn setup. The saving rook move was never shortlisted. |

The independent audit replayed all **86** qualifying root/reply pairs: all
86 were actual direct lethal *threats* after settlement. Of 30 promoted
replies only **3** left no defense; **27** were escapable. Of 56 unpromoted
contenders **5** also forced loss (four in Arakne, one in Slime). Thus the
geometry found real checks but the ranking often picked the wrong check to
verify. Counts are pairs on distinct root boards, not independent games.
Every reported loss certificate was separately replayed against all legal
defenses. The Minotaur countercharge fixture is a no-activation control: the
king starts at three HP. Timed arms did differ at the deadline with different
amounts of work; at exactly 595 resolutions both returned Kd7 with identical
reply counts and status. Don't attribute the timed difference to threat recognition.

**Next gate:** keep the gameplay defaults unchanged. Protect ordinary forcing
reply coverage and cap proof spend per decision, not just by root. Use Wraith
54 and Arakne 130 as explicit *must-not-degrade* cases, and retain the two
actual saves at matched work and five seconds. Consider a cheap early exit
when a plausible escape makes proving a loss uneconomic: return **unknown**,
not safe. Repeatedly seeing the same queen move may justify skipping work,
never reusing a proof across different child states. Only consider a live
experiment after repeat timed and independent low-HP controls pass.

Follow-up: the [single-proof reserve](DUPRE_PROOF_RESERVE.md) kept both saves
and restored forcing coverage. It remains offline; the additional games show
why eliminating a losing move doesn't guarantee Dupre finds a defense.

## Reproduce

Use the prior [previous-defense](DUPRE_PREVIOUS_DEFENSE.md) fixtures and
classification outputs, a fresh result directory, and run serially:

```sh
for stage in target controls blind counterattack counter-work audit; do
  python3 -B tools/compare_dupre_quiet_checks.py --stage "$stage" \
    --godot "$GODOT" --fixtures "$PREVIOUS_DEFENSE_RESULTS" --out "$QUIET_RESULTS" || break
done
```

No live AI or game rules changed. These are selected replay positions under
recorded RNG and the simulation's reaction policies, not a win-rate sample.

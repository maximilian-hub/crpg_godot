# Using a discovered king threat to find a replacement

Offline only. The question after [Cannon 158](DUPRE_CANNON_BA6.md) was not
whether Ba6 works if supplied by the recorder. It was whether Dupre could
discover both the move and its quiet follow-up from a threat he had actually
proved, within the normal clock.

## The rule being tested

Start with the [single-proof reserve](DUPRE_PROOF_RESERVE.md), not unrestricted
extra plies. Finish the ordinary search and use **only leftover time/work**.
If the reserve produced no forced loss, do nothing. Otherwise:

1. Re-match the dangerous reply (piece, kind, origin, destination, and entire
   path) on the board after the ordinarily selected move. Can **every** legal
   defense there be shown to lose to an actual terminal reply? Only that
   board-specific evidence authorizes a switch. An unavailable setup,
   a surviving defense, or incomplete enumeration is not a refutation.
2. Consider up to 24 other policy-ranked legal moves, including moves omitted
   by the ordinary shortlist. Recreate the reply separately on each. Prefer
   a move that gives its **own mover** a legal block or capture of the checker;
   also try immediate king hits and other legal captures/blocks. Geometry only
   orders work. It never certifies a legal defense or a win. Failure to find a
   defense in this small set means unknown, not lost.
3. Only replace the choice after two checks: the identified defense survives
   **all** immediate counterattacks after the setup, and the replacement root
   itself allows **no** immediately winning opposing action. These are complete
   enumerations using authoritative simulation with the captured RNG and modeled
   reaction choices. This does **not** cover other two-turn setups. The new
   selection is reported as `alarm_specific_fallback`, never an exact score.
   If the old choice is proved losing but nothing qualifies in time, keep it,
   report `alarm_refuted_fallback`, and retain its loss certificate.

Maximum 320 extra authoritative resolutions, at most 25% of a timed turn,
never an extension of the seven-second deadline. Each extra resolution also
consumes a unit of the remaining configured work cap. Time checks happen
between operations and after cooperative yields; this isn't a frame-time
guarantee. There is no runtime switch, sandbox change, or new gameplay rule.

## Cannon 158

The ordinary reserve discovered Qb8 refuting Bxe4, but picked Bf1. The new
pass proved that all 54 defenses after **Bf1 Qb8** lose. Without being given
Ba6 or the recorded reply, it found **Ba6 Qb8 Bc8**, tested all 69 immediate
answers to Bc8, and separately all 61 immediate replies to Ba6. In the
independent deeper audit Ba6 also survived every one of the 61 setups;
that's an audit result, **not** additional knowledge credited to the AI.

Both rotated seven-second runs: **Bf1 → Ba6**. Reserve alone finished in
4.00–4.12 s (799 resolutions); recovery in 4.79–4.82 s (1,076 resolutions).
Both processed the same 306 ordinary replies. The 277 additional resolutions
bought a better decision, not faster simulation. In an initial target-only
trial, inspecting alternatives in ordinary policy order found Bc8 but spent
all 320 extra steps before finishing immediate safety; it did not switch.
Ordering moves by the defensive opportunity they create was developed on
this position and then frozen. This is not a blind estimate of win rate.

At an equal ceiling of 1,100 total resolutions, recovery finished and saved
the king; the reserve alone finished at 799. At 1,000 it proved Bf1 loses
but exhausted the remaining 201 resolutions before validating an alternative.
It kept Bf1 with an explicitly refuted fallback status. At 595 the original
search consumed everything; recovery did zero work and the ordinary fallback
stood. Matching ceilings is not matching completed work: there is **no
throughput improvement** here. In a separate test of all 14 legal roots, the
new immediate screen agreed with the oracle on all 14, including the four
that lose immediately; a one-resolution partial screen did not certify any
of the ten surviving roots.

## Controls and interpretation

- **Quarterly 108:** both arms pick Kh2. Recovery spends 101 resolutions to
  find an answer to Qe2; that is grounds to stop investigating this alarm,
  **not** to promote the move or call it safe. The independent audit still
  refutes Kh2 with Cannon moving d8–c8. From the earlier all-root audit,
  this position has no two-enemy-turn survival move.
- **Wraith 54:** no single-proof alarm; recovery does no extra resolutions.
  Rf8 is still a fallback, not a repair of Wraith's earlier shortlist miss.
  All 256 normally forcing replies were examined in the timed comparison.
- **Necromancer 68 and Cannon 156:** retained Kg6 and Kd6 respectively.
  Recovery confirmed a defense to the nominated reply but spent 57 and 64
  extra resolutions to do so. Those are unchanged moves, not further saves.
- **Arakne 130:** a5–b7 in both arms; no proved loss in the reserve, so
  recovery did no work. Ordinary verified status is not four-ply safety.

The comparison ran 32 decisions on six selected positions, with seven distinct
position/move pairs independently challenged. Across eight timed trials per
arm, the largest measured uninterrupted headless interval was 98 ms in the
baseline and 46 ms with recovery. These small, noisy samples aren't evidence
of smoother rendering; no rendered or mobile benchmark was run.

**Recommendation:** keep it offline. Freeze the rule and test ordinary turns
with a one-HP king from wins as well as losses, not just handpicked traps.
Count activations, proved refutations, validated replacements, already-good
moves rechecked, failures to finish, and time/work spent. Audit changed moves
against *other* setups. A single effective rescue doesn't yet establish
whether that cost is worthwhile in typical games.

Completed: [frequency on ordinary one-HP turns](DUPRE_ALARM_FREQUENCY.md).

## Reproduce

From the project root, with a fresh output directory:

```sh
python3 -B tools/compare_dupre_alarm.py --godot "$GODOT" --out "$RESULTS"
```

Each timed fixture removes the expected choice, recorded setup and source name.
The baseline is the reserve without recovery; it uses the same board, seed,
reconstructed history, book-off setting and cap. Run serially. Separately,
the audit replays certificates on their exact boards, enumerates all immediate
replies, and challenges each distinct selected root against other setups
until a refutation or complete coverage. Archived human reactions and all
random outcomes are not exhaustively represented.

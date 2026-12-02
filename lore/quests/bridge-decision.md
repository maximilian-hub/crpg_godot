# Starting village: bridge decision

Status: Working

## Purpose

- **Place in the story:** Village-scale storyline after the player has received
  their first king and spent time exploring the community
- **Major theme:** [Living a good life without becoming a piece or treating
  others as pieces](../themes/core.md)
- **Thematic question:** When a community's shared safety and prosperity require
  real sacrifice, how do good people decide who should bear it—and how much
  control can they trade away to escape the danger?
- **Primary location:** [Starting village](../locations/starting-village.md)
- **Institution:** [E4 Land Acquisition](../factions/e4.md)

The conflict should show fundamentally decent people disagreeing under pressure.
The village has coped with the illness of its most capable elder because nothing
serious required his old coordinating role. The bridge crisis is the first
problem large enough to expose that absence.

## Situation

- The storm associated with the player's arrival has left the crevice bridge in
  need of dangerous, difficult repair.
- The remaining elders are frightened by the practical risk and uncertain of
  their ability to coordinate a solution.
- E4's Land Acquisition division previously offered to buy the road and
  associated land or rights to build an interstate.
- The tavernkeeper's father opposed the proposal adamantly while he was active
  in village affairs.
- The bridge crisis makes frightened villagers consider reopening the old offer
  and its sizable cash payment. No E4 or Kingdom representative is actively
  pressuring them in the village.

Selling offers professional infrastructure and security. Refusing preserves
local control but leaves the village responsible for organizing and surviving a
dangerous repair. Neither answer should be harmless.

## Pacing

This storyline must not begin immediately after the professor tutorial.

1. The player receives their first king piece.
2. The game enters a period of free village exploration across multiple parts
   of the day/night cycle.
3. Microquests and environmental encounters let the player meet residents,
   visit the village boundaries, understand the bridge, and experience ordinary
   life before deciding its future.
4. The deliberation becomes available only after enough time or local activity
   has passed.
5. Returning to or passing through the tavern common room naturally places the
   player near the meeting.

The trigger should be progression-gated rather than a punishing real-time
deadline. Exploration order can remain flexible.

## Village deliberation

Residents and elders gather to discuss the bridge and whether to reopen the old
E4 proposal. There is genuine disagreement rather than a unified village
position.

The player encounters the deliberation in passing because every opening branch
keeps them living in or moving through the tavern: the tavernkeeper may be
hosting them freely, charging them, or boarding them through the brute's
patronage. They are not invited as a civic authority and do not need a vote.

The elders ask the tavernkeeper whether her father is well enough to speak that
day. She says he had a bad morning. Under pressure to see whether he is lucid
now, she reluctantly agrees to let the group visit him.

Her father has asked to meet the new traveler his daughter rescued. He has always
loved meeting new people and cherishes the opportunity to meet one last person.
That personal invitation brings the player into the visit regardless of their
opening choice.

## Father's death

The father is dying but lucid. He is happy to see his daughter, friends,
neighbors, and the new traveler. He is more interested in affectionate memories,
farewells, well wishes, and meeting the player than in conducting a practical
bridge meeting.

Someone eventually presses him to say whether the village should sell or repair
the bridge itself. With his final smiling breath, he says approximately:

> Don't sell, you fools. [Village name] can fix it.

The line is intent, not final dialogue.

Only the player hears him clearly. As everyone tries to determine what he said,
the player can:

- Relay his words honestly, inspiring confidence in the village's ability to
  solve the problem and direct its own identity.
- Lie and say he supported selling the land to E4.

The village is already close to an unstable balance, so the stranger's report is
enough to tip the discussion without a credibility subsystem. If the player
lies, the tavernkeeper protests that her father would never have reversed
himself, but she is grieving, not naturally assertive, and unable to overcome
the group's existing fear by herself.

Additional responses such as withholding the words or separating honest
testimony from the player's own policy recommendation remain under consideration.

## Design requirements

- The father's death should primarily be a farewell between people who love one
  another, not a plot briefing delivered from a deathbed.
- His final words can change the village's confidence but should not magically
  repair the bridge or settle every practical disagreement.
- Selling must provide credible safety and material benefits.
- Repair must carry real danger, labor, expense, and risk of failure.
- The player needs a concrete personal incentive to favor the sale or lie about
  the final words, but it should come from a frightened villager rather than
  direct contact with E4 or the Kingdom.
- The village's response should depend on more than unquestioning obedience to
  a dead patriarch.
- Microquests completed before the meeting should be able to alter knowledge,
  relationships, available plans, or confidence.

## Current candidate: the anxious roadwarden

This is a design proposal, not established canon.

The leading advocate for contacting E4 could be an elder responsible for the
road, bridge maintenance, or the village's road fund. Their fear would rest on
expert knowledge: they understand how dangerous the repair really is, and one
of the few people qualified to do the worst of the rope work may be their child,
partner, or close friend. They are not an E4 asset. They are trying to prevent
the village from spending particular human lives for the sake of autonomy and
pride.

Before the deathbed scene, the elder could tell the player that if the village
votes to reopen negotiations, it will need a courier to carry an inquiry to an
E4 office along the player's route. The job would come with a modest travel
stake: enough to settle a tavern tab, buy road supplies, and help pay an early
tournament fee. It remains useful even if the player already has free lodging.

The elder need never ask the player to falsify the father's words. The player
simply knows that a vote to contact E4 creates paid work and advances their own
journey. Lying therefore becomes an independently chosen abuse of a vulnerable
moment, not obedience to a quest giver's explicit command. For a player boarding
under the brute's patronage, the money may also offer a first route out of that
dependence.

## Possible state separation

Keep testimony and policy distinct enough to support nuanced reactions:

| State | Candidate values |
| --- | --- |
| Report of final words | `honest`, `lied_for_sale`, `withheld_or_uncertain` |
| Player's advocated solution | `repair`, `sell`, `alternative`, `none` |
| Village confidence | Low to high, or authored states |
| Village decision | Repair, reopen negotiations, alternative, unresolved |

This is a design recommendation, not a final branch specification.

## Open questions

- Which fearful or anxious elder wants to reopen the offer?
- What can that elder credibly promise the player for helping tip the village
  toward a sale?
- Is the elder asking for advocacy, reassurance, or an outright lie, and when?
- What exact land, road, and governance rights would the village sell?
- What does repairing the bridge require in labor, materials, expertise, and
  Chess Power?
- How can the canyon camp participate, and what would it ask in return?
- Which elders or residents embody the strongest competing positions?
- What does the father want to know about the player during their brief meeting?
- How do earlier microquests change the feasible solutions?
- What village states result from a sale, communal repair, coerced repair,
  failure, or neglect?

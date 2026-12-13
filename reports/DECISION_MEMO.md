# Decision memo: should the first gate move from level 30 to level 40?

**Recommendation: keep the gate at level 30.** The test gives no reason to move it, and some reason not to. The harm is smaller and less certain than the headline number suggests.

## What was tested

New players were split into two groups at install. One kept the first gate at level 30 (44,700 players). The other had it moved to level 40 (45,489 players). The main measure, chosen in advance, was whether a player came back 7 days after installing.

## What happened

| | Gate at 30 | Gate at 40 | Change | 95% interval | p-value |
|---|---|---|---|---|---|
| 7-day retention (main measure) | 19.02% | 18.20% | -0.82 pts | -1.33 to -0.31 | 0.002 |
| 1-day retention | 44.82% | 44.23% | -0.59 pts | -1.24 to +0.06 | 0.074 |
| Average rounds played (one extreme player removed) | 51.3 | 51.3 | 0.0 | -1.3 to +1.3 | |

Taken at face value: moving the gate loses about 820 seven-day players for every 100,000 installs.

## Why the headline should not be taken at face value

Two checks on the experiment itself failed.

1. **The groups are not the same size.** A 50/50 split this uneven (49.6% / 50.4%) would happen by chance less than 1 time in 100.
2. **The groups differ before the gate could matter.** No player can reach a gate in fewer than about 30 rounds, so early play is identical for both groups. Yet 46.4% of the gate-30 group played 20 or more rounds against 45.5% of the gate-40 group (p = 0.006). The gate-40 group simply contains slightly less engaged players.

So part of the gap in retention was there before the change did anything.

## The result after correcting for that

Comparing players with the same amount of early play:

| | Change | 95% interval | p-value |
|---|---|---|---|
| 7-day retention | -0.47 pts | -0.92 to -0.02 | 0.039 |
| 1-day retention | 0.00 pts | -0.51 to +0.51 | 0.99 |

The 1-day difference disappears entirely, as it should: almost no one reaches level 30 on their first day. The 7-day difference shrinks by about 40% but remains, and it sits where it should: among players who played enough to meet a gate.

**Best estimate: moving the gate to level 40 costs about half a percentage point of 7-day retention**, roughly 470 players per 100,000 installs, with a plausible range from 20 to 920.

## Why keep the gate at 30

- No measure shows a benefit from moving it.
- The best estimate is a small loss in 7-day retention.
- A change should have to earn its place. This one has not.

## What this memo cannot tell you

- **Revenue.** The gate is also where players are asked to pay. Purchase data was not available.
- **Why the split was uneven.** That needs the assignment logs. Until it is explained, the result should be treated as likely, not proven.
- **Long-term effects** beyond 14 days.

## Recommended next steps

1. Find the cause of the uneven split before running the next test on this system.
2. If the decision matters commercially, rerun with revenue tracked and an automatic split check from day one.

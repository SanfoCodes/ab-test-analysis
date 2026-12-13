# A/B Test Analysis: Did the Product Change Work?

An end-to-end analysis of a real product experiment with 90,189 users: checking that the experiment is sound, measuring the effect three different ways, and writing a recommendation a product team can act on.

Running experiments is how software companies decide what to ship, and analysing them is a core part of a data scientist's job on a product or growth team. The statistics are the easy part. The harder part is knowing when not to trust a result. In this project **the experiment fails two health checks, and correcting for the problem cuts the headline effect by about 40%**.

> **About the data:** real experiments from business software companies are not public. This project uses a published experiment from a mobile game, Cookie Cats. The method is the same one used for a pricing page, an onboarding flow or a paywall: two groups, a retention measure, and a decision.

## Contents

1. [The business problem](#the-business-problem)
2. [Results at a glance](#results-at-a-glance)
3. [Data](#data)
4. [Approach](#approach)
5. [Results in detail](#results-in-detail)
6. [Recommendation](#recommendation)
7. [Limitations](#limitations)
8. [How to run it](#how-to-run-it)
9. [Repository layout](#repository-layout)
10. [What I would do next](#what-i-would-do-next)

## The business problem

Cookie Cats is a puzzle game. As players progress they meet **gates**: points where they must wait, or pay, before continuing. Gates bring in revenue and pace the game, but a gate in the wrong place can drive players away.

The first gate was at level 30. The product team wanted to know: **would players stay longer if the first gate came later, at level 40?**

They ran an A/B test. New players were randomly given one of two versions:

| Group | Version | Players |
|---|---|---|
| Control | Gate at level 30 (the existing design) | 44,700 |
| Treatment | Gate at level 40 (the change) | 45,489 |

The same question comes up in every subscription or software business: where to put the paywall, when to ask for a credit card, how long the free trial should be. Too early loses users; too late loses revenue.

**The question for this project:** did moving the gate change retention, how sure can we be, and what should the team do?

## Results at a glance

- **Headline: moving the gate to level 40 lowered 7-day retention** from 19.02% to 18.20%, a drop of 0.82 percentage points (95% interval: 0.31 to 1.33), p = 0.002. Three different methods agree.
- **But the experiment fails two health checks.**
  - The groups are not the same size. A 50/50 split this uneven would occur by chance less than 1 time in 100.
  - The groups already differ in early play, before any player could have reached a gate (p = 0.006). The gate-40 group contains slightly less engaged players.
- **Correcting for that, the effect is smaller and less certain:** a drop of 0.47 percentage points (interval: 0.02 to 0.92), p = 0.039. About 40% of the headline gap was there before the change did anything.
- **The 1-day retention difference disappears completely after correction** (0.00 points). That is what should happen, since almost no one reaches level 30 on day one. It is good evidence the correction is doing the right thing.
- **Engagement did not change.** Average rounds played is the same in both groups once one extreme player (49,854 rounds) is removed.
- **Recommendation: keep the gate at level 30.** No measure shows a benefit from moving it, and the best estimate is a small loss. The case is "likely", not "proven", until the uneven split is explained.

The one-page version for a product team is in [`reports/DECISION_MEMO.md`](reports/DECISION_MEMO.md).

## Data

The record of a real experiment on real players: **90,189 people who installed Cookie Cats during the test**, one row each, with their group, whether they came back after 1 day and after 7 days, and how many rounds they played in their first 14 days. The pipeline downloads the file on first run. Details are in [`data/README.md`](data/README.md).

## Approach

### 1. Decide what counts before looking

Set in `src/config.py`, as they would be in a plan written before the test:

| Choice | Value | Why |
|---|---|---|
| Main measure | 7-day retention | The gate is at level 30 or 40. Few players get that far on day one, so 1-day retention can barely be affected. |
| Secondary measure | 1-day retention | Reported, and corrected for testing more than one measure. |
| Significance level | 5% | The accepted chance of a false alarm. |
| Power | 80% | The chance of catching a real effect. |

Choosing the main measure in advance matters. With several measures and the freedom to pick afterwards, something will look significant by chance.

### 2. Check the experiment before trusting it

- **Sample ratio check.** Is the split between groups what was intended? If not, something went wrong in assigning or recording players, and the groups may not be comparable.
- **Data checks.** Duplicates, missing values, impossible values.
- **A check for differences before the change.** Early play (up to about 25 rounds) happens before any player can reach a gate. Both groups have exactly the same game up to that point, so they should look the same. If they do not, the groups were different to begin with.

### 3. Measure the effect, three ways

For the main measure:

- **A z-test for two rates**, with a 95% confidence interval. The standard method.
- **A permutation test.** Shuffle the group labels thousands of times and count how often chance alone produces a gap as large as the real one. No formula, no assumptions.
- **A Bayesian estimate.** Given the data, how likely is it that the changed version is really worse?

If three methods with different assumptions agree, the answer does not depend on the method.

### 4. Correct for testing more than one measure

Holm's correction: with two measures, each is judged more strictly.

### 5. Ask what the test could detect

The smallest effect the experiment could reliably catch (the minimum detectable effect), and how many players would be needed to confirm a small difference.

### 6. Handle the skewed measure separately

Rounds played is extremely skewed: half of players play 17 rounds or fewer, and one played 49,854. A formula that assumes a bell curve is wrong here, so the interval comes from the **bootstrap** (resampling the players), and a **rank test** is run alongside.

### 7. Adjust for the difference between groups

If the groups differ in early play, compare like with like: split players into bands by early play, measure the gap inside each band, and average. This is stratification, a simple relative of the variance-reduction methods (such as CUPED) used on large experimentation platforms. It is valid here because early play cannot be affected by the change being tested.

## Results in detail

### Health check 1: the split

| | Players | Share |
|---|---|---|
| Gate at 30 | 44,700 | 49.56% |
| Gate at 40 | 45,489 | 50.44% |

A chi-square test against an even split gives p = 0.0086. That is below the usual alarm level of 0.01 for this check. A gap of 789 players sounds small, but with 90,000 players an honest coin would rarely produce it.

A failed split check does not say which way the results are biased. It says the assignment or the logging did something unplanned, so the groups may differ in ways unrelated to the gate.

A worst-case test: suppose 789 players went missing from the gate-30 group, and every one of them would not have returned. Gate 30 would still be ahead on 7-day retention, by 0.49 points, but no longer clearly (p = 0.057).

### The headline result

![Retention by group](reports/figures/01_retention_by_group.png)

![Effect intervals](reports/figures/02_effect_intervals.png)

| Measure | Gate at 30 | Gate at 40 | Change | 95% interval | p-value | After Holm correction |
|---|---|---|---|---|---|---|
| 7-day retention (main) | 19.02% | 18.20% | -0.82 pts | -1.33 to -0.31 | 0.0016 | 0.0031 |
| 1-day retention | 44.82% | 44.23% | -0.59 pts | -1.24 to +0.06 | 0.074 | 0.074 |

The 7-day result is significant, and stays so after the correction. The 1-day result is not: its interval includes zero.

### The same answer by three methods

![Permutation test](reports/figures/03_permutation_test.png)

Shuffling the group labels 5,000 times, a gap as large as the real one appeared 8 times (p = 0.0016, the same as the z-test).

![Posterior](reports/figures/04_posterior.png)

| Method | 7-day retention |
|---|---|
| z-test | p = 0.0016 |
| Permutation test | p = 0.0016 |
| Bayesian | 99.9% probability that gate 40 is worse |

On the face of it, a clear result. For 1-day retention the Bayesian figure is 96%, which reads as fairly convincing and shows why one number is not enough: the next section explains that gap away entirely.

### What the test could detect

| | Smallest effect detectable with 80% power | Observed |
|---|---|---|
| 7-day retention | 0.73 pts | 0.82 pts |
| 1-day retention | 0.93 pts | 0.59 pts |

The 7-day effect was just large enough for this test to catch. The observed 1-day gap was below what the test could reliably see; confirming it would need about 111,000 players per group, more than twice what was run.

### Engagement

![Rounds distribution](reports/figures/05_rounds_distribution.png)

| Average rounds played | Gate at 30 | Gate at 40 | Difference | 95% interval (bootstrap) |
|---|---|---|---|---|
| All players | 52.5 | 51.3 | -1.2 | -4.0 to +1.0 |
| Without the one extreme player | 51.3 | 51.3 | 0.0 | -1.3 to +1.3 |

One player with 49,854 rounds, in the gate-30 group, accounts for the entire apparent difference. Without that player the two groups are identical on average. The medians are 17 and 16, and the rank test is borderline (p = 0.050).

A single outlier moving a company metric is a common trap. The interval was already wide enough to include zero, but an average of "52.5 against 51.3" on a dashboard would have been read as a loss.

### Health check 2: the groups differ before the gate

![Gap in early play](reports/figures/06_gap_in_early_play.png)

The chart shows the gap between the groups in how many players get to each number of rounds. In the shaded area no player has met a gate, so both groups are playing an identical game and the line should sit on zero. It does not.

| Share of players who played at least | Gate at 30 | Gate at 40 | Gap | p-value |
|---|---|---|---|---|
| 10 rounds | 62.3% | 61.7% | -0.59 pts | 0.066 |
| 20 rounds | 46.4% | 45.5% | -0.92 pts | 0.006 |
| 25 rounds | 41.2% | 40.3% | -0.91 pts | 0.005 |

The gate-40 group has fewer players who get into the game at all, by nearly a full percentage point, and the gate cannot be the cause. Together with the uneven split, this says the two groups were not equivalent to begin with.

This gap is about the same size as the 7-day retention gap. So the headline result is at least partly a difference between the groups, not an effect of the gate.

The right-hand side of the chart shows the gate's real effect on play. The line climbs steeply between 30 and 40 rounds: players with the gate at 40 keep going while players with the gate at 30 are being stopped. Of players who reached 30 rounds, 83.2% of the gate-40 group went on to 40, against 81.4% of the gate-30 group (p < 0.001). The gate does what gates do.

### The result after adjusting

![Raw and adjusted](reports/figures/07_raw_and_adjusted.png)

Comparing players with the same amount of early play:

| Measure | As measured | Adjusted | Adjusted 95% interval | Adjusted p-value |
|---|---|---|---|---|
| 7-day retention | -0.82 pts | **-0.47 pts** | -0.92 to -0.02 | 0.039 |
| 1-day retention | -0.59 pts | **0.00 pts** | -0.51 to +0.51 | 0.99 |

Two things follow.

**The 1-day gap was never real.** It vanishes exactly. Moving a gate from level 30 to level 40 should not change whether someone returns the next day, and after adjustment it does not. This also works as a check on the adjustment itself: it removes an effect that should not exist.

**The 7-day effect is real but smaller.** About 40% of the headline was the pre-existing difference. What remains, 0.47 points, is concentrated where it should be: among players with 25 or more rounds, who could have met a gate, the gap is 0.94 points. Among players who never got that far it averages about 0.15 points. The evidence is weaker than the headline: p = 0.039, with an interval that almost reaches zero.

| Per 100,000 installs | 7-day players lost by moving the gate | Range |
|---|---|---|
| As measured | 820 | 312 to 1,328 |
| Adjusted | 473 | 24 to 921 |

## Recommendation

**Keep the gate at level 30.**

- No measure shows a benefit from moving it to level 40.
- The best estimate is a loss of about half a percentage point of 7-day retention.
- A change has to earn its place, and this one has not.

Why a gate that stops players earlier would keep more of them: one explanation, offered by the people who published the data, is that a forced break before a player tires of the game leaves them wanting more. The data here cannot test that.

The result should be described to the team as likely, not proven, because the experiment's split is unexplained.

## Limitations

- **The cause of the uneven split is unknown.** It needs the assignment logs. The adjustment handles a difference that can be seen (early play); it cannot handle differences that cannot be seen.
- **The adjustment was chosen after seeing the data.** It is well motivated, but an analysis designed after the fact carries less weight than one planned in advance. A rerun should specify it up front.
- **No revenue.** The gate is also where players are asked to pay. A later gate might lose players and still change revenue in either direction.
- **Rounds are not levels.** "Fewer than 25 rounds" safely means "has not reached level 30", but the exact level each player reached is not in the data.
- **Fourteen days.** Nothing is known about longer-term retention.
- **No breakdown by country, device or how the player was acquired.**
- **A game, not business software.** The method transfers directly; the behaviour may not.

## How to run it

Requires Python 3.10 or later.

```bash
git clone https://github.com/SanfoCodes/ab-test-analysis.git
cd ab-test-analysis
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python run_pipeline.py           # downloads about 3 MB on first run, then takes a few seconds
python -m pytest -q              # 9 tests
```

The pipeline rewrites the figures, tables and `metrics.json` under `reports/`.

## Repository layout

```
ab-test-analysis/
├── run_pipeline.py            Runs the whole analysis
├── src/
│   ├── config.py              Groups, measures, significance level, power: fixed before looking
│   ├── data.py                Download and tidy
│   ├── stats.py               Every statistical method, written out step by step
│   └── plots.py               All figures
├── tests/test_project.py      Each method checked against a hand calculation or a known answer
├── data/README.md             Source, the experiment, column guide
└── reports/
    ├── DECISION_MEMO.md       The one-page recommendation
    ├── metrics.json           Every number quoted in this README
    ├── summary.csv
    ├── by_early_play_retention_7.csv
    ├── by_early_play_retention_1.csv
    ├── share_reaching_each_round.csv
    └── figures/
```

The statistics in `src/stats.py` are written out in plain NumPy and SciPy instead of calling a one-line library function, so that every step can be read and checked. The tests compare each one against a calculation done by hand.

## What I would do next

1. **Investigate the split** with the assignment logs: was it a bug in assignment, or players dropping out before being recorded?
2. **Rerun with a split check that runs daily** and stops the test if it fails.
3. **Track revenue** per player alongside retention.
4. **Plan the adjustment in advance**, using behaviour from before the change as a covariate (CUPED).
5. **Follow players for longer** than 14 days.

## Tech stack

Python, pandas, NumPy, SciPy, Matplotlib, pytest.

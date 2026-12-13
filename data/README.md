# Data

## Source

**Cookie Cats A/B test**, from the mobile puzzle game Cookie Cats by Tactile Entertainment. The data was released for a DataCamp project ("Mobile Games A/B Testing with Cookie Cats") and is also on Kaggle.

- Kaggle copy: https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing

It is the record of a **real experiment on real players**: 90,189 people who installed the game while the test was running.

The file is not stored in this repository. `python run_pipeline.py` downloads it into `data/raw/` on first run (about 3 MB) from a public GitHub copy (the address is in `src/config.py`). If that copy is ever unavailable, download `cookie_cats.csv` from the Kaggle page and place it in `data/raw/`.

The copy matches the published facts about the original: 90,189 rows, 5 columns, 44,700 players in `gate_30` and 45,489 in `gate_40`.

## The experiment

As players progress through the game they meet **gates**: points where they must wait a while, or pay, before continuing. The first gate was at level 30. The test moved it to level 40 for a random half of new players.

- `gate_30` is the **control** (the existing design).
- `gate_40` is the **treatment** (the change).

Players were assigned to a group when they installed the game.

## Columns

| Column in the file | Name in this project | Meaning |
|---|---|---|
| `userid` | `player_id` | Identifies the player. Each appears once. |
| `version` | `group` | `gate_30` or `gate_40` |
| `sum_gamerounds` | `rounds` | Rounds played in the 14 days after installing |
| `retention_1` | `retention_1` | Did the player come back and play 1 day after installing? |
| `retention_7` | `retention_7` | Did the player come back and play 7 days after installing? |

## Things to know about the data

- **Rounds are not levels.** A player can replay a level, so someone needs at least about 30 rounds to reach level 30, and usually more. This matters: a player with fewer than 25 rounds cannot have met either gate.
- **3,994 players (4.4%) never played a round** after installing.
- **One player has 49,854 rounds**, about 17 times the next highest. Almost certainly a bot or a logging error.
- **No revenue.** Gates exist partly to sell in-game purchases, and that side of the decision is not in the data.
- **No dates, device, country or acquisition channel**, so the groups cannot be checked for balance on those, and the result cannot be broken down by them.
- **The planned split is not documented.** A 50/50 split is assumed, as is usual.

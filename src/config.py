"""Settings shared by every step."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATA_FILE = RAW / "cookie_cats.csv"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"

# A public copy of the dataset (see data/README.md for the original).
SOURCE = "https://raw.githubusercontent.com/veeralakrishna/DataCamp-Project-Solutions-Python/master/Mobile%20Games%20A/B%20Testing%20with%20Cookie%20Cats/datasets/cookie_cats.csv"

SEED = 42

CONTROL = "gate_30"      # the existing design: first gate at level 30
TREATMENT = "gate_40"    # the change being tested: first gate moved to level 40

# Decided before looking at results.
PRIMARY_METRIC = "retention_7"          # did the player come back 7 days after installing?
SECONDARY_METRICS = ["retention_1"]     # did the player come back 1 day after installing?
ALPHA = 0.05                            # accepted chance of a false alarm
POWER = 0.80                            # chance of detecting a real effect of the chosen size
SRM_ALPHA = 0.01                        # stricter bar for the split check, as is usual

BOOTSTRAP_SAMPLES = 5000
PERMUTATIONS = 5000
POSTERIOR_DRAWS = 200_000

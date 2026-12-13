"""Download the experiment data and prepare it."""
import urllib.request

import pandas as pd

from . import config


def download():
    """Fetch the file once (about 3 MB). It is not stored in the repository."""
    config.RAW.mkdir(parents=True, exist_ok=True)
    if not config.DATA_FILE.exists():
        print("Downloading the dataset...")
        urllib.request.urlretrieve(config.SOURCE, config.DATA_FILE)


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """One row per player: which group they were in and what they did."""
    df = pd.DataFrame({
        "player_id": raw["userid"],
        "group": raw["version"],
        "rounds": raw["sum_gamerounds"],                 # rounds played in the first 14 days
        "retention_1": raw["retention_1"].astype(int),   # came back 1 day after installing
        "retention_7": raw["retention_7"].astype(int),   # came back 7 days after installing
    })
    assert df["player_id"].is_unique, "a player appears twice"
    assert set(df["group"]) == {config.CONTROL, config.TREATMENT}
    return df


def load() -> pd.DataFrame:
    download()
    return clean(pd.read_csv(config.DATA_FILE))


def groups(df: pd.DataFrame):
    """The control and treatment players, in that order."""
    return df[df["group"] == config.CONTROL], df[df["group"] == config.TREATMENT]

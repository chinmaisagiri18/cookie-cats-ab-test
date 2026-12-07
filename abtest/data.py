"""Load the Cookie Cats A/B test data.

90,189 players who installed the game during the test, randomly assigned to
gate_30 (control: the first gate at level 30) or gate_40 (treatment: level 40).
Columns: userid, version, sum_gamerounds (rounds played in the first 14 days),
retention_1 / retention_7 (came back 1 / 7 days after install).

Original source: the DataCamp project "Mobile Games A/B Testing with Cookie Cats"
(data from Tactile Entertainment), also published on Kaggle as
"Mobile Games A/B Testing - Cookie Cats". The file is not redistributed here;
`python -m abtest.data` fetches a public copy, or place it at data/raw/cookie_cats.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

RAW = Path("data/raw/cookie_cats.csv")
MIRROR = "https://raw.githubusercontent.com/robguilarr/ab_testing_cookie_cats/main/datasets/cookie_cats.csv"
CONTROL, TREATMENT = "gate_30", "gate_40"
EXPECTED_COLUMNS = ["userid", "version", "sum_gamerounds", "retention_1", "retention_7"]
# 14 days x ~700 rounds a day: above this a record is not a plausible human player
MAX_PLAUSIBLE_ROUNDS = 10_000


def download(dest: Path = RAW) -> Path:
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(MIRROR, timeout=120)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def load(path: Path = RAW) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = set(EXPECTED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"missing columns: {sorted(missing)}")
    for c in ("retention_1", "retention_7"):
        if df[c].dtype != bool:
            df[c] = df[c].astype(str).str.lower().map({"true": True, "false": False, "1": True, "0": False})
    df["is_outlier"] = df["sum_gamerounds"] > MAX_PLAUSIBLE_ROUNDS
    return df[EXPECTED_COLUMNS + ["is_outlier"]]


def quality_report(df: pd.DataFrame) -> dict:
    return {
        "players": int(len(df)),
        "duplicate_userids": int(df["userid"].duplicated().sum()),
        "null_cells": int(df[EXPECTED_COLUMNS].isna().sum().sum()),
        "unknown_versions": sorted(set(df["version"]) - {CONTROL, TREATMENT}),
        "negative_rounds": int((df["sum_gamerounds"] < 0).sum()),
        "zero_round_players": int((df["sum_gamerounds"] == 0).sum()),
        "retained_7_not_1": int((df["retention_7"] & ~df["retention_1"]).sum()),
        "implausible_rounds": df.loc[df["is_outlier"], ["userid", "version", "sum_gamerounds"]]
                                .to_dict("records"),
    }


if __name__ == "__main__":
    print(download())

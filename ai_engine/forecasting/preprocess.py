"""
Data cleaning and chronological train/validation/test split for forecasting.
"""
from typing import Tuple
import pandas as pd
import numpy as np


def chronological_split(
    df: pd.DataFrame,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Chronological time-ordered split to prevent lookahead data leakage.
    Train (70%) -> Validation (15%) -> Test (15%)
    """
    df = df.sort_values("date").reset_index(drop=True)
    n = len(df)
    train_end = int(n * train_ratio)
    val_end = int(n * (train_ratio + val_ratio))

    train_df = df.iloc[:train_end].copy()
    val_df = df.iloc[train_end:val_end].copy()
    test_df = df.iloc[val_end:].copy()

    return train_df, val_df, test_df

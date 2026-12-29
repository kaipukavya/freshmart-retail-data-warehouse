"""Shared type and text normalization helpers."""

from __future__ import annotations

import pandas as pd


def clean_text_columns(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    for column in cleaned.select_dtypes(include=["object", "string"]).columns:
        cleaned[column] = cleaned[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )
    return cleaned


def numeric_column(frame: pd.DataFrame, column: str, *, integer: bool = False) -> None:
    converted = pd.to_numeric(frame[column], errors="raise")
    if integer:
        if converted.isna().any() or (converted % 1 != 0).any():
            raise ValueError(f"{column} must contain whole, non-null values.")
        frame[column] = converted.astype("int64")
    else:
        frame[column] = converted

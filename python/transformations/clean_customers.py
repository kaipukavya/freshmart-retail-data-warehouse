import pandas as pd

from python.transformations.common import clean_text_columns


def clean_customers(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_text_columns(frame)
    for column in ("created_at", "updated_at"):
        cleaned[column] = pd.to_datetime(cleaned[column], errors="raise")
    return cleaned
import pandas as pd

from python.transformations.common import clean_text_columns, numeric_column


def clean_stores(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_text_columns(frame)
    numeric_column(cleaned, "store_id", integer=True)
    return cleaned

import pandas as pd

from python.transformations.common import clean_text_columns, numeric_column


def clean_inventory(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_text_columns(frame)
    cleaned["snapshot_date"] = pd.to_datetime(
        cleaned["snapshot_date"], errors="raise"
    ).dt.date
    for column in ("store_id", "product_id", "available_quantity", "reorder_level"):
        numeric_column(cleaned, column, integer=True)
    return cleaned
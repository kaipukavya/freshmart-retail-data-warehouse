import pandas as pd

from python.transformations.common import clean_text_columns, numeric_column


def clean_orders(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_text_columns(frame)
    for column in ("order_id", "customer_id", "store_id"):
        numeric_column(cleaned, column, integer=True)
    cleaned["order_timestamp"] = pd.to_datetime(
        cleaned["order_timestamp"], errors="raise"
    )
    return cleaned
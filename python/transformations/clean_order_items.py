import pandas as pd

from python.transformations.common import clean_text_columns, numeric_column


def clean_order_items(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_text_columns(frame)
    for column in ("order_item_id", "order_id", "product_id", "quantity"):
        numeric_column(cleaned, column, integer=True)
    for column in ("unit_price", "discount_amount"):
        numeric_column(cleaned, column)
    return cleaned
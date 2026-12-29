import pandas as pd

from python.transformations.common import clean_text_columns, numeric_column


def clean_products(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = clean_text_columns(frame)
    numeric_column(cleaned, "product_id", integer=True)
    numeric_column(cleaned, "unit_price")
    numeric_column(cleaned, "active_flag", integer=True)
    return cleaned
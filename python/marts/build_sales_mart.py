"""Read the FreshMart sales mart view for analytics consumers."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_warehouse_engine, verify_connection


def build_sales_mart() -> pd.DataFrame:
    """Return line-grain sales analytics from the pre-created warehouse view."""
    engine = get_warehouse_engine()
    try:
        verify_connection(engine, "retail_data_warehouse")
        with engine.connect() as connection:
            if "fm_mart_sales" not in inspect(connection).get_view_names():
                raise RuntimeError(
                    "fm_mart_sales is missing; run sql/04_data_marts/create_sales_mart.sql."
                )
            frame = pd.read_sql_query(
                text("SELECT * FROM fm_mart_sales ORDER BY order_date, source_order_id"),
                connection,
            )
        print(f"Read fm_mart_sales: {len(frame)} rows")
        return frame
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Unable to read the sales mart ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
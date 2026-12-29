"""Read payment analytics from the FreshMart payment mart view."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_warehouse_engine, verify_connection


def build_payment_mart() -> pd.DataFrame:
    """Return payment-grain analytics without duplicating sales line measures."""
    engine = get_warehouse_engine()
    try:
        verify_connection(engine, "retail_data_warehouse")
        with engine.connect() as connection:
            if "fm_mart_payments" not in inspect(connection).get_view_names():
                raise RuntimeError(
                    "fm_mart_payments is missing; run sql/04_data_marts/create_sales_mart.sql."
                )
            frame = pd.read_sql_query(
                text("SELECT * FROM fm_mart_payments ORDER BY order_date, source_order_id"),
                connection,
            )
        print(f"Read fm_mart_payments: {len(frame)} rows")
        return frame
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Unable to read the payment mart ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()

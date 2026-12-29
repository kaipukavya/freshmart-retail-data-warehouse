"""Read the FreshMart inventory mart view for analytics consumers."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_warehouse_engine, verify_connection


def build_inventory_mart() -> pd.DataFrame:
    """Return snapshot-grain inventory analytics from the warehouse view."""
    engine = get_warehouse_engine()
    try:
        verify_connection(engine, "retail_data_warehouse")
        with engine.connect() as connection:
            if "fm_mart_inventory" not in inspect(connection).get_view_names():
                raise RuntimeError(
                    "fm_mart_inventory is missing; run "
                    "sql/04_data_marts/create_inventory_mart.sql."
                )
            frame = pd.read_sql_query(
                text(
                    "SELECT * FROM fm_mart_inventory "
                    "ORDER BY snapshot_date, source_store_id, source_product_id"
                ),
                connection,
            )
        print(f"Read fm_mart_inventory: {len(frame)} rows")
        return frame
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Unable to read the inventory mart ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
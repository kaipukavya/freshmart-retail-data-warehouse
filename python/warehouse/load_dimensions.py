"""Idempotently upsert FreshMart dimensions into the existing warehouse database."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date

import pandas as pd
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_warehouse_engine, verify_connection
from python.warehouse.common import (
    date_key,
    ensure_warehouse_tables,
    python_value,
    upsert_rows,
)

DIMENSION_COLUMNS = {
    "fm_dim_customer": {
        "customer_key",
        "source_customer_id",
        "customer_name",
        "email",
        "city",
        "state",
        "created_at",
        "updated_at",
    },
    "fm_dim_product": {
        "product_key",
        "source_product_id",
        "product_name",
        "category",
        "brand",
        "unit_price",
        "active_flag",
    },
    "fm_dim_store": {
        "store_key",
        "source_store_id",
        "store_name",
        "city",
        "state",
        "store_type",
    },
    "fm_dim_date": {
        "date_key",
        "full_date",
        "day_number",
        "month_number",
        "month_name",
        "quarter_number",
        "year_number",
        "weekday_number",
        "weekday_name",
        "is_weekend",
    },
}


def _date_row(value: date) -> dict[str, object]:
    return {
        "date_key": date_key(value),
        "full_date": value,
        "day_number": value.day,
        "month_number": value.month,
        "month_name": value.strftime("%B"),
        "quarter_number": (value.month - 1) // 3 + 1,
        "year_number": value.year,
        "weekday_number": value.isoweekday(),
        "weekday_name": value.strftime("%A"),
        "is_weekend": value.weekday() >= 5,
    }


def _dimension_rows(frames: Mapping[str, pd.DataFrame]) -> dict[str, list[dict[str, object]]]:
    rows: dict[str, list[dict[str, object]]] = {
        "fm_dim_customer": [
            {
                "source_customer_id": int(row.customer_id),
                "customer_name": python_value(row.customer_name),
                "email": python_value(row.email),
                "city": python_value(row.city),
                "state": python_value(row.state),
                "created_at": python_value(row.created_at),
                "updated_at": python_value(row.updated_at),
            }
            for row in frames["customers"].itertuples(index=False)
        ],
        "fm_dim_product": [
            {
                "source_product_id": int(row.product_id),
                "product_name": python_value(row.product_name),
                "category": python_value(row.category),
                "brand": python_value(row.brand),
                "unit_price": python_value(row.unit_price),
                "active_flag": bool(row.active_flag),
            }
            for row in frames["products"].itertuples(index=False)
        ],
        "fm_dim_store": [
            {
                "source_store_id": int(row.store_id),
                "store_name": python_value(row.store_name),
                "city": python_value(row.city),
                "state": python_value(row.state),
                "store_type": python_value(row.store_type),
            }
            for row in frames["stores"].itertuples(index=False)
        ],
    }

    date_values: set[date] = set()
    for value in frames["orders"]["order_timestamp"].dropna():
        date_values.add(value.date())
    for value in frames["inventory"]["snapshot_date"].dropna():
        date_values.add(value.date() if hasattr(value, "date") else value)
    rows["fm_dim_date"] = [_date_row(value) for value in sorted(date_values)]
    return rows


def load_dimensions(frames: Mapping[str, pd.DataFrame]) -> dict[str, int]:
    """Upsert customer, product, store, and date dimensions; never replace tables."""
    engine = get_warehouse_engine()
    try:
        verify_connection(engine, "retail_data_warehouse")
        with engine.begin() as connection:
            ensure_warehouse_tables(connection, DIMENSION_COLUMNS)
            rows = _dimension_rows(frames)
            counts = {
                "fm_dim_customer": upsert_rows(
                    connection,
                    "fm_dim_customer",
                    (
                        "source_customer_id",
                        "customer_name",
                        "email",
                        "city",
                        "state",
                        "created_at",
                        "updated_at",
                    ),
                    rows["fm_dim_customer"],
                    ("source_customer_id",),
                ),
                "fm_dim_product": upsert_rows(
                    connection,
                    "fm_dim_product",
                    (
                        "source_product_id",
                        "product_name",
                        "category",
                        "brand",
                        "unit_price",
                        "active_flag",
                    ),
                    rows["fm_dim_product"],
                    ("source_product_id",),
                ),
                "fm_dim_store": upsert_rows(
                    connection,
                    "fm_dim_store",
                    ("source_store_id", "store_name", "city", "state", "store_type"),
                    rows["fm_dim_store"],
                    ("source_store_id",),
                ),
                "fm_dim_date": upsert_rows(
                    connection,
                    "fm_dim_date",
                    (
                        "date_key",
                        "full_date",
                        "day_number",
                        "month_number",
                        "month_name",
                        "quarter_number",
                        "year_number",
                        "weekday_number",
                        "weekday_name",
                        "is_weekend",
                    ),
                    rows["fm_dim_date"],
                    ("date_key",),
                ),
            }
        for table_name, count in counts.items():
            print(f"Upserted {table_name}: {count} source rows")
        return counts
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Dimension load failed; warehouse transaction rolled back ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()


def read_dimension_keys() -> dict[str, dict[int, int]]:
    """Read the FreshMart natural-key-to-surrogate-key mappings."""
    engine = get_warehouse_engine()
    try:
        verify_connection(engine, "retail_data_warehouse")
        with engine.connect() as connection:
            ensure_warehouse_tables(connection, DIMENSION_COLUMNS)
            queries = {
                "customers": (
                    "SELECT source_customer_id, customer_key FROM fm_dim_customer"
                ),
                "products": (
                    "SELECT source_product_id, product_key FROM fm_dim_product"
                ),
                "stores": "SELECT source_store_id, store_key FROM fm_dim_store",
                "dates": "SELECT date_key, date_key FROM fm_dim_date",
            }
            mappings: dict[str, dict[int, int]] = {}
            for dimension, statement in queries.items():
                mappings[dimension] = {
                    int(row[0]): int(row[1])
                    for row in connection.execute(text(statement))
                }
            return mappings
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Unable to read FreshMart dimension keys ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
"""Shared safe helpers for the FreshMart warehouse loads."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection


def ensure_warehouse_tables(
    connection: Connection,
    required_columns: Mapping[str, set[str]],
) -> None:
    inspector = inspect(connection)
    existing = set(inspector.get_table_names())
    missing = sorted(set(required_columns) - existing)
    if missing:
        raise RuntimeError(
            "FreshMart warehouse tables are missing; review and run the matching "
            f"non-destructive DDL scripts first: {missing}."
        )

    for table_name, required in required_columns.items():
        actual = {column["name"] for column in inspector.get_columns(table_name)}
        missing_columns = sorted(required - actual)
        if missing_columns:
            raise RuntimeError(
                f"Warehouse table {table_name} is incompatible; missing columns "
                f"{missing_columns}."
            )


def upsert_rows(
    connection: Connection,
    table_name: str,
    columns: tuple[str, ...],
    rows: Iterable[Mapping[str, object]],
    key_columns: tuple[str, ...],
) -> int:
    materialized = list(rows)
    if not materialized:
        return 0
    quoted_columns = ", ".join(f"`{column}`" for column in columns)
    parameters = ", ".join(f":{column}" for column in columns)
    updates = ", ".join(
        f"`{column}` = VALUES(`{column}`)"
        for column in columns
        if column not in key_columns
    )
    statement = text(
        f"INSERT INTO `{table_name}` ({quoted_columns}) VALUES ({parameters}) "
        f"ON DUPLICATE KEY UPDATE {updates}"
    )
    connection.execute(statement, materialized)
    return len(materialized)


def python_value(value: object) -> object:
    if value is None or pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if isinstance(value, (date, datetime, Decimal)):
        return value
    if hasattr(value, "item"):
        return value.item()
    return value


def date_key(value: date | datetime | pd.Timestamp) -> int:
    return int(value.strftime("%Y%m%d"))


def decimal_value(value: object) -> Decimal:
    if value is None or pd.isna(value):
        raise ValueError("A required numeric warehouse value is missing.")
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("A numeric warehouse value is invalid.") from exc

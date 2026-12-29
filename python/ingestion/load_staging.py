"""Validate and load source DataFrames into the existing staging tables."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Mapping

import pandas as pd
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    Integer,
    Numeric,
    SmallInteger,
    String,
    bindparam,
    inspect,
    text,
)
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_staging_engine, verify_connection

STAGING_TABLES = (
    "stg_customers",
    "stg_products",
    "stg_stores",
    "stg_orders",
    "stg_order_items",
    "stg_payments",
    "stg_inventory",
)


def _validate_frame(
    table_name: str,
    frame: pd.DataFrame,
    column_specs: list[dict],
) -> pd.DataFrame:
    if not isinstance(frame, pd.DataFrame):
        raise TypeError(f"Data for {table_name} must be a pandas DataFrame.")
    if frame.empty:
        raise ValueError(f"Data for {table_name} has no records.")
    if frame.columns.duplicated().any():
        raise ValueError(f"Data for {table_name} contains duplicate column names.")

    expected_columns = [column["name"] for column in column_specs]
    actual_columns = list(frame.columns)
    missing = [name for name in expected_columns if name not in actual_columns]
    unexpected = [name for name in actual_columns if name not in expected_columns]
    if missing or unexpected:
        details = []
        if missing:
            details.append(f"missing columns: {missing}")
        if unexpected:
            details.append(f"unexpected columns: {unexpected}")
        raise ValueError(f"Column mismatch for {table_name} ({'; '.join(details)}).")

    validated = frame.loc[:, expected_columns].copy()
    for column in column_specs:
        name = column["name"]
        column_type = column["type"]
        values = validated[name]
        missing_values = values.isna()
        if not column["nullable"] and missing_values.any():
            raise ValueError(
                f"{table_name}.{name} has {int(missing_values.sum())} missing values "
                "but the staging column is NOT NULL."
            )

        if isinstance(column_type, DateTime):
            parsed = pd.to_datetime(values, errors="coerce")
            invalid = ~missing_values & parsed.isna()
            if invalid.any():
                raise ValueError(
                    f"{table_name}.{name} contains {int(invalid.sum())} invalid datetime values."
                )
            if getattr(parsed.dt, "tz", None) is not None:
                raise ValueError(
                    f"{table_name}.{name} contains timezone-aware values; "
                    "the staging column has no timezone."
                )
            validated[name] = parsed
        elif isinstance(column_type, Date):
            parsed = pd.to_datetime(values, errors="coerce")
            invalid = ~missing_values & parsed.isna()
            if invalid.any():
                raise ValueError(
                    f"{table_name}.{name} contains {int(invalid.sum())} invalid date values."
                )
            validated[name] = parsed.dt.date
        elif isinstance(column_type, Boolean):
            converted = pd.to_numeric(values, errors="coerce")
            invalid = ~missing_values & (
                converted.isna() | ~converted.isin((0, 1))
            )
            if invalid.any():
                raise ValueError(
                    f"{table_name}.{name} contains values that are not boolean-compatible."
                )
            validated[name] = converted
        elif isinstance(column_type, (Integer, SmallInteger, BigInteger, Numeric, Float)):
            converted = pd.to_numeric(values, errors="coerce")
            invalid = ~missing_values & converted.isna()
            if invalid.any():
                raise ValueError(
                    f"{table_name}.{name} contains {int(invalid.sum())} non-numeric values."
                )
            if isinstance(column_type, (Integer, SmallInteger, BigInteger)):
                fractional = ~missing_values & (converted % 1 != 0)
                if fractional.any():
                    raise ValueError(
                        f"{table_name}.{name} contains fractional values for an integer column."
                    )
            if isinstance(column_type, Numeric) and not isinstance(column_type, Float):
                precision = column_type.precision
                scale = column_type.scale
                if precision is not None and scale is not None:
                    for value in converted[~missing_values]:
                        try:
                            decimal_value = Decimal(str(value))
                        except InvalidOperation as exc:
                            raise ValueError(
                                f"{table_name}.{name} contains an invalid decimal value."
                            ) from exc
                        decimal_tuple = decimal_value.as_tuple()
                        decimal_scale = max(-decimal_tuple.exponent, 0)
                        integer_digits = max(
                            len(decimal_tuple.digits) + decimal_tuple.exponent, 0
                        )
                        if decimal_scale > scale or integer_digits > precision - scale:
                            raise ValueError(
                                f"{table_name}.{name} contains a value that exceeds "
                                f"DECIMAL({precision}, {scale})."
                            )
            validated[name] = converted
        elif isinstance(column_type, String):
            non_strings = ~missing_values & ~values.map(lambda value: isinstance(value, str))
            if non_strings.any():
                raise ValueError(f"{table_name}.{name} contains non-text values.")
            if column_type.length is not None:
                too_long = ~missing_values & (values.astype("string").str.len() > column_type.length)
                if too_long.any():
                    raise ValueError(
                        f"{table_name}.{name} contains values longer than "
                        f"the staging limit of {column_type.length} characters."
                    )

    for name in expected_columns:
        validated[name] = validated[name].astype(object).where(
            validated[name].notna(), None
        )
    return validated


def _confirm_transactional_tables(connection, table_names: tuple[str, ...]) -> None:
    statement = text(
        "SELECT TABLE_NAME, ENGINE "
        "FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN :table_names"
    ).bindparams(bindparam("table_names", expanding=True))
    engines = {
        row.TABLE_NAME: row.ENGINE
        for row in connection.execute(statement, {"table_names": list(table_names)})
    }
    non_transactional = [
        name for name in table_names if engines.get(name, "").lower() != "innodb"
    ]
    if non_transactional:
        raise RuntimeError(
            "A rollback-safe refresh requires InnoDB staging tables; "
            f"unsupported or missing table engines: {non_transactional}."
        )


def _read_staging_counts(engine: Engine) -> dict[str, int]:
    counts: dict[str, int] = {}
    with engine.connect() as connection:
        existing = set(inspect(connection).get_table_names())
        missing = [name for name in STAGING_TABLES if name not in existing]
        if missing:
            raise RuntimeError(f"Required staging tables are missing: {missing}.")
        for table_name in STAGING_TABLES:
            count = connection.execute(
                text(f"SELECT COUNT(*) FROM `{table_name}`")
            ).scalar_one()
            counts[table_name] = int(count)
    return counts


def load_staging_data(
    dataframes: Mapping[str, pd.DataFrame],
    *,
    full_refresh: bool = True,
) -> dict[str, int]:
    """Load exactly the seven approved tables and return inserted row counts.

    Full refresh uses transactional DELETE statements, not MySQL TRUNCATE,
    because TRUNCATE implicitly commits and cannot roll back with the inserts.
    """
    supplied_tables = set(dataframes)
    expected_tables = set(STAGING_TABLES)
    if supplied_tables != expected_tables:
        missing = sorted(expected_tables - supplied_tables)
        unexpected = sorted(supplied_tables - expected_tables)
        raise ValueError(
            f"Staging input mismatch; missing tables={missing}, "
            f"unexpected tables={unexpected}."
        )

    engine = get_staging_engine()
    try:
        verify_connection(engine, "retail_staging")
        with engine.begin() as connection:
            inspector = inspect(connection)
            existing = set(inspector.get_table_names())
            missing_tables = [name for name in STAGING_TABLES if name not in existing]
            if missing_tables:
                raise RuntimeError(
                    f"Required staging tables are missing: {missing_tables}."
                )

            prepared = {
                table_name: _validate_frame(
                    table_name,
                    dataframes[table_name],
                    inspector.get_columns(table_name),
                )
                for table_name in STAGING_TABLES
            }
            _confirm_transactional_tables(connection, STAGING_TABLES)

            before_counts = {
                table_name: int(
                    connection.execute(
                        text(f"SELECT COUNT(*) FROM `{table_name}`")
                    ).scalar_one()
                )
                for table_name in STAGING_TABLES
            }

            if full_refresh:
                for table_name in reversed(STAGING_TABLES):
                    connection.execute(text(f"DELETE FROM `{table_name}`"))

            loaded_counts: dict[str, int] = {}
            for table_name in STAGING_TABLES:
                frame = prepared[table_name]
                frame.to_sql(
                    name=table_name,
                    con=connection,
                    if_exists="append",
                    index=False,
                    method="multi",
                    chunksize=500,
                )
                after_count = int(
                    connection.execute(
                        text(f"SELECT COUNT(*) FROM `{table_name}`")
                    ).scalar_one()
                )
                inserted_count = after_count if full_refresh else after_count - before_counts[table_name]
                if inserted_count != len(frame):
                    raise RuntimeError(
                        f"Row-count verification failed for {table_name}: "
                        f"expected {len(frame)}, found {inserted_count} inserted."
                    )
                loaded_counts[table_name] = inserted_count
                print(f"Loaded {table_name}: {inserted_count} rows")

        return loaded_counts
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Staging database load failed; the InnoDB transaction was rolled back "
            f"where supported ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()


def get_staging_counts() -> dict[str, int]:
    """Read and return row counts from all seven staging tables."""
    engine = get_staging_engine()
    try:
        verify_connection(engine, "retail_staging")
        return _read_staging_counts(engine)
    except SQLAlchemyError as exc:
        raise RuntimeError(
            f"Unable to verify staging row counts ({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
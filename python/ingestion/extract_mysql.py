"""Extract the two approved source tables from retail_oltp."""

from __future__ import annotations

import pandas as pd
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from python.config.database import get_source_engine, verify_connection

SOURCE_TABLES = ("orders", "order_items")


def extract_mysql_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read orders and order_items only, returning them in that order."""
    engine = get_source_engine()
    try:
        verify_connection(engine, "retail_oltp")
        extracted: dict[str, pd.DataFrame] = {}
        with engine.connect() as connection:
            inspector = inspect(connection)
            for table_name in SOURCE_TABLES:
                if not inspector.has_table(table_name):
                    raise RuntimeError(
                        f"Required source table retail_oltp.{table_name} does not exist."
                    )

                query = text(f"SELECT * FROM `{table_name}`")
                frame = pd.read_sql_query(query, connection)
                if frame.empty:
                    raise ValueError(
                        f"Required source table retail_oltp.{table_name} contains no records."
                    )
                if frame.columns.duplicated().any():
                    raise ValueError(
                        f"Source table retail_oltp.{table_name} has duplicate columns."
                    )
                extracted[table_name] = frame
                print(f"Extracted {table_name}: {len(frame)} records")

        return extracted["orders"], extracted["order_items"]
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "Failed to read the required tables from retail_oltp "
            f"({type(exc).__name__})."
        ) from exc
    finally:
        engine.dispose()
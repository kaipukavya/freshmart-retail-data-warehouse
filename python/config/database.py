"""Database engine configuration for the FreshMart ingestion pipeline."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, URL
from sqlalchemy.exc import SQLAlchemyError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

_DATABASES = {
    "source": ("SOURCE_DATABASE", "retail_oltp"),
    "staging": ("STAGING_DATABASE", "retail_staging"),
    "warehouse": ("WAREHOUSE_DATABASE", "retail_data_warehouse"),
}


class DatabaseConfigurationError(ValueError):
    """Raised when required, non-secret database settings are invalid."""


def _create_engine(database_role: str) -> Engine:
    if database_role not in _DATABASES:
        raise DatabaseConfigurationError(f"Unsupported database role: {database_role}")

    database_env, expected_database = _DATABASES[database_role]
    database = os.getenv(database_env, expected_database).strip()
    if database != expected_database:
        raise DatabaseConfigurationError(
            f"{database_env} must be {expected_database!r}; refusing to connect elsewhere."
        )

    host = os.getenv("DB_HOST", "").strip()
    username = os.getenv("DB_USER", "").strip()
    password = os.getenv("DB_PASSWORD")
    port_value = os.getenv("DB_PORT", "3306").strip()
    if not host or not username or not password:
        raise DatabaseConfigurationError(
            "DB_HOST, DB_USER, and DB_PASSWORD must be set in the root .env file."
        )

    try:
        port = int(port_value)
    except ValueError as exc:
        raise DatabaseConfigurationError("DB_PORT must be a valid integer.") from exc
    if not 1 <= port <= 65535:
        raise DatabaseConfigurationError("DB_PORT must be between 1 and 65535.")

    url = URL.create(
        "mysql+pymysql",
        username=username,
        password=password,
        host=host,
        port=port,
        database=database,
    )
    return create_engine(url, pool_pre_ping=True)


def get_source_engine() -> Engine:
    """Create an engine restricted to the configured retail_oltp database."""
    return _create_engine("source")


def get_staging_engine() -> Engine:
    """Create an engine restricted to the configured retail_staging database."""
    return _create_engine("staging")


def get_warehouse_engine() -> Engine:
    """Create an engine restricted to the existing retail_data_warehouse database."""
    return _create_engine("warehouse")


def verify_connection(engine: Engine, database_name: str) -> None:
    """Verify connectivity without printing connection settings or credentials."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise ConnectionError(
            f"Unable to connect to {database_name}; check the local MySQL service "
            "and root .env settings."
        ) from exc